# Python workspace for Django

Compose keeps a Python 3.13.18 container running for interactive development.
The whole `python/` directory maps to `/app`. Use [django/](django/README.md)
for application files so `manage.py` lives at `/app/django/manage.py`.

## Start the workspace

Start the [shared network](../network/README.md). From `python/` run
`test -f .env || cp .env.example .env`. Keep `PYTHON_BIND_IP=127.0.0.1`
for local development. `DJANGO_PORT` defaults to 8000.

```sh
docker compose config --quiet
docker compose up -d
docker compose exec python python --version
docker compose exec --user "$(id -u):$(id -g)" -w /app/django python bash
```

The final command opens a shell as your Linux user so generated files stay
editable on the host. Compose does not consume `LOCAL_UID` or `LOCAL_GID`.

## Prepare the project

Inside the container, create the virtual environment once and activate it
each time you enter this shell.

```sh
python -m venv .venv
. .venv/bin/activate
```

**New project** — Run these commands only if the directory has no Django project.

```sh
python -m pip install 'Django>=5.2,<5.3'
python -m django startproject config .
python -m pip freeze > requirements.txt
```

**Existing project** — Use the project's dependency instructions. For a
`requirements.txt` installation, run `python -m pip install -r requirements.txt`.
The repository's [pip.txt](pip.txt) contains package notes and shell commands.

For either path, check the project and apply migrations to your development database.

```sh
python manage.py check
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

## Verify and restart

Visit [Django](http://127.0.0.1:8000/) with the example settings.
A new project shows Django's welcome page. For [Locust](../locust/README.md),
add the Docker hostname to `ALLOWED_HOSTS` in your development settings.

```python
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "python"]
```

Press Ctrl+C to stop the development server and `exit` to leave the shell.
To run it again from the host's `python/` directory with the container up, use

```sh
docker compose exec --user "$(id -u):$(id -g)" -w /app/django python .venv/bin/python manage.py runserver 0.0.0.0:8000
```

If the container is up but the browser cannot connect, check that this command
is still running. The container starts only a waiting process. Run
`docker compose down` on the host to remove it. The mounted project remains.
