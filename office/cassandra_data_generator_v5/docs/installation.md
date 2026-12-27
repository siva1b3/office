# Installation

Extract the ZIP into a fresh directory. Run commands from the directory containing main.py. Use Python 3.12 and the pinned requirements. The ZIP contains source code and configuration. It excludes wheels and database binaries.

## Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Linux or container

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

If a container already provides the pinned dependencies, run the tests directly. For an offline machine, provide matching platform and Python wheels and run the following command.

```bash
python -m pip install --no-index --find-links=/wheels -r requirements.txt
```

Check the host, port and selected tables before using `python main.py --preflight`. The preflight command requires an accessible database and existing tables.
