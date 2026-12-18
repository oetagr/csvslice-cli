# Predicate notes

`--where` accepts one `column=value` pair per flag and ANDs the pairs
together, so the result set shrinks with every flag you add.

- Only the first `=` splits the expression; `note=a=b` compares `note` to
  `a=b`.
- An empty value (`note=`) matches cells that are empty in the source file.
- Comparison is exact and case sensitive; `Active` does not match `active`.
- A predicate naming a column that is absent from the header is rejected with
exit code 2 rather than silently matching nothing.
- `--columns` follows the same rule: an unknown name is an error, a duplicate
name is an error, and the output order follows the flag.

A typical scheduled job looks like this:

```console
$ python -m src.csvslice jobs.csv --where state=running --columns name,owner
```
