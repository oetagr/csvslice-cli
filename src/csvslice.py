"""Filter CSV rows with equality predicates and project selected columns."""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Iterable, Sequence

Predicate = tuple[str, str]


class SliceError(Exception):
    """Raised when the request cannot be satisfied by the input table."""


def parse_predicate(text: str) -> Predicate:
    """Split a single ``column=value`` expression into its two halves."""
    column, separator, value = text.partition("=")
    column = column.strip()
    if not separator:
        raise SliceError(f"predicate {text!r} is missing '='")
    if not column:
        raise SliceError(f"predicate {text!r} has an empty column name")
    return column, value


def parse_predicates(values: Iterable[str]) -> list[Predicate]:
    """Convert every ``--where`` argument into a predicate pair."""
    return [parse_predicate(value) for value in values]


def parse_columns(text: str | None) -> list[str] | None:
    """Turn a comma separated column list into an ordered list of names."""
    if text is None:
        return None
    columns = [item.strip() for item in text.split(",") if item.strip()]
    if not columns:
        raise SliceError("--columns needs at least one column name")
    seen: set[str] = set()
    ordered: list[str] = []
    for column in columns:
        if column in seen:
            raise SliceError(f"column {column!r} listed twice")
        seen.add(column)
        ordered.append(column)
    return ordered


def read_table(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read a CSV file into a header list and a list of row mappings."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header = [name for name in (reader.fieldnames or []) if name is not None]
        if not header:
            raise SliceError(f"{path} has no header row")
        rows = [dict(row) for row in reader]
    return header, rows


def validate(
    header: Sequence[str],
    predicates: Sequence[Predicate],
    columns: Sequence[str] | None,
) -> None:
    """Reject predicates and projections that name unknown columns."""
    known = set(header)
    for column, _ in predicates:
        if column not in known:
            raise SliceError(f"unknown predicate column: {column}")
    for column in columns or []:
        if column not in known:
            raise SliceError(f"unknown projection column: {column}")


def matches(row: dict[str, str], predicates: Sequence[Predicate]) -> bool:
    """Return True when every predicate holds for the row."""
    return all(row.get(column) == value for column, value in predicates)


def project(
    row: dict[str, str],
    columns: Sequence[str] | None,
    header: Sequence[str],
) -> dict[str, str]:
    """Reduce a row to the requested columns, keeping header order."""
    chosen = columns if columns is not None else header
    return {column: row.get(column, "") for column in chosen}


def select(
    header: Sequence[str],
    rows: Sequence[dict[str, str]],
    predicates: Sequence[Predicate],
    columns: Sequence[str] | None,
    limit: int | None = None,
) -> list[dict[str, str]]:
    """Filter, project and optionally truncate the table."""
    kept: list[dict[str, str]] = []
    for row in rows:
        if not matches(row, predicates):
            continue
        kept.append(project(row, columns, header))
        if limit is not None and len(kept) >= limit:
            break
    return kept


def render_csv(
    rows: Sequence[dict[str, str]],
    columns: Sequence[str] | None,
    header: Sequence[str],
) -> str:
    """Serialise rows as CSV with a header line, even when empty."""
    chosen = list(columns if columns is not None else header)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=chosen, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


def render_json(rows: Sequence[dict[str, str]]) -> str:
    """Serialise rows as a JSON array of objects."""
    return json.dumps(list(rows), indent=2) + "\n"


def render(
    rows: Sequence[dict[str, str]],
    columns: Sequence[str] | None,
    header: Sequence[str],
    fmt: str,
) -> str:
    """Pick the renderer named by ``--format``."""
    if fmt == "json":
        return render_json(rows)
    return render_csv(rows, columns, header)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser used by the command line entry point."""
    parser = argparse.ArgumentParser(
        prog="csvslice",
        description="Filter CSV rows by equality predicates and project columns.",
    )
    parser.add_argument("data", type=Path, help="path to the input CSV file")
    parser.add_argument(
        "--where",
        action="append",
        default=[],
        metavar="COLUMN=VALUE",
        help="equality predicate; repeat to require all of them",
    )
    parser.add_argument(
        "--columns",
        default=None,
        metavar="A,B",
        help="comma separated projection list",
    )
    parser.add_argument(
        "--format",
        choices=("csv", "json"),
        default="csv",
        help="output format (default: csv)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        metavar="N",
        help="stop after N matching rows",
    )
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    """Execute one command line invocation and return its exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.limit is not None and args.limit < 1:
            raise SliceError("--limit must be at least 1")
        predicates = parse_predicates(args.where)
        columns = parse_columns(args.columns)
        header, rows = read_table(args.data)
        validate(header, predicates, columns)
        result = select(header, rows, predicates, columns, args.limit)
    except SliceError as error:
        print(f"csvslice: {error}", file=sys.stderr)
        return 2
    except FileNotFoundError:
        print(f"csvslice: no such file: {args.data}", file=sys.stderr)
        return 2
    sys.stdout.write(render(result, columns, header, args.format))
    return 0


def main() -> None:
    """Console script wrapper."""
    raise SystemExit(run())


if __name__ == "__main__":
    main()
