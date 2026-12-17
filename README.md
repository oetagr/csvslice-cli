# csvslice-cli

Slice a CSV file down to the rows and columns you actually need.

```console
$ python -m src.csvslice data.csv --where status=active --columns id,name
id,name
1,alpha
3,gamma
```

`csvslice` reads one CSV file, keeps the rows whose columns equal the values
you name, and writes only the columns you ask for.

## How it works

The pipeline is small and each step is a plain function in `src/csvslice.py`:

1. `parse_predicates` turns every `--where column=value` flag into a pair.
2. `read_table` loads the header and rows with `csv.DictReader`.
3. `validate` rejects predicates or projections naming unknown columns.
4. `matches` keeps a row only when every predicate compares equal.
5. `project` rebuilds the row in header order using the requested columns.
6. `render_csv` or `render_json` serialises the result.

Values are compared as exact strings, so quoting and stray whitespace in the
source file matter.

## Options

| Flag | Meaning |
| --- | --- |
| `data` | Input CSV path (positional, required). |
| `--where COLUMN=VALUE` | Equality predicate. Repeat to AND them together. |
| `--columns A,B` | Projection list. Defaults to the full header. |
| `--format csv\|json` | Output format, `csv` by default. |
| `--limit N` | Stop after N matching rows. |

Exit codes: `0` on success, `2` for a bad predicate, unknown column, invalid
limit, or a missing file. Errors are written to stderr.

## Output format

CSV output always writes a header row, even when nothing matched:

```console
$ python -m src.csvslice data.csv --where status=archived --columns id
id
```

JSON output is an array of objects:

```console
$ python -m src.csvslice data.csv --where status=active --format json
[
  {
    "id": "1",
    "name": "alpha",
    "status": "active"
  }
]
```

## Project layout

- `src/csvslice.py` — parsing, filtering, projection, rendering, CLI.
- `tests/test_csvslice.py` — unit tests for the pure helpers.
- `tests/test_cli.py` — end-to-end tests through `run()`.
- `docs/predicates.md` — notes on how predicates combine.
- `pyproject.toml` — metadata only, no runtime dependencies.

## Development and tests

```console
$ python -m unittest discover -s tests -v
$ python -m py_compile src/csvslice.py
```

Clone https://github.com/oetagr/csvslice-cli if you want the tracked
copy rather than a single downloaded file.

## Limitations

Single file input only, no joins, no numeric comparison operators, and no
streaming for very large inputs. Licensed under MIT; see `LICENSE`.
