# Django application directory

Put `manage.py`, the Django settings package and application modules here.
The [Python workspace guide](../README.md) covers creating a project,
installing dependencies and starting the server.

| Host path relative to the repository | Container path |
| --- | --- |
| `python/django/` | `/app/django/` |
| `python/django/.venv/` | `/app/django/.venv/` |
| `python/django/manage.py` | `/app/django/manage.py` |

Files written here persist on the host. Git ignores the virtual environment
and SQLite databases. Review generated settings for secrets before committing.
Run Compose commands from the parent directory.
