# Testing

Run the nine small unittest files from the project directory.

```bash
python -m unittest discover -s tests -v
```

Eight files check public package interfaces. The ninth runs the application with a simulated session and a temporary configuration. No database is contacted by the tests.

For a single package, use `python -m unittest discover -s tests -p "test_data_generation.py" -v`.

To check an existing live schema without writing rows, review config.yaml and run `python main.py --preflight`. This checks metadata and rules. Write permissions, existing row conflicts and actual throughput require a separate test on a disposable target.
