# csvslice-cli

Slice a CSV file down to the rows and columns you need.

```console
$ python -m src.csvslice data.csv --where status=active --columns id,name
id,name
1,alpha
```

Tests run with `python -m unittest discover -s tests -v`.
