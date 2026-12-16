import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.csvslice import run

DATA = "id,name,status\n1,alpha,active\n2,beta,paused\n3,gamma,active\n"


class RunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "data.csv"
        self.path.write_text(DATA, encoding="utf-8")

    def invoke(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = run([str(self.path), *args])
        return code, out.getvalue(), err.getvalue()

    def test_filters_and_projects(self):
        code, out, _ = self.invoke("--where", "status=active", "--columns", "id,name")
        self.assertEqual(code, 0)
        self.assertEqual(out, "id,name\n1,alpha\n3,gamma\n")

    def test_json_output(self):
        code, out, _ = self.invoke("--where", "id=2", "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual(
            json.loads(out),
            [{"id": "2", "name": "beta", "status": "paused"}],
        )

    def test_unknown_predicate_column(self):
        code, out, err = self.invoke("--where", "owner=root")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("unknown predicate column", err)

    def test_unknown_projection_column(self):
        code, _, err = self.invoke("--columns", "id,owner")
        self.assertEqual(code, 2)
        self.assertIn("unknown projection column", err)

    def test_limit_must_be_positive(self):
        code, _, err = self.invoke("--limit", "0")
        self.assertEqual(code, 2)
        self.assertIn("--limit", err)

    def test_missing_file(self):
        out, err = io.StringIO(), io.StringIO()
        missing = Path(self.tmp.name) / "absent.csv"
        with redirect_stdout(out), redirect_stderr(err):
            code = run([str(missing)])
        self.assertEqual(code, 2)
        self.assertIn("no such file", err.getvalue())


if __name__ == "__main__":
    unittest.main()
