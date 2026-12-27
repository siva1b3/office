# Offline tests

Run from the root of the extracted project with the dependencies installed.

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p "test_validation.py" -v
```

The eight module tests exercise public interfaces. The ninth file, [test_main.py](test_main.py), runs the CLI with a temporary key-only configuration and a simulated Cassandra session. It checks the prepared statement, number of bound values, one warning per affected table, batch output, final totals and absence of output files.

For changes to optional columns, run [test_validation.py](test_validation.py) and test_main.py. For a new data type, add one valid and one invalid example to [test_data_generation.py](test_data_generation.py). No live database is needed for these tests.
