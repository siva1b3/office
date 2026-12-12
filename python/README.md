# Python workspace for Django

One Python 3.13.18 container runs `tail -f /dev/null`. The host folder
`./django` is mounted at `/app`. Files edited in either location stay in sync.
Django and the development server are started manually.

## Start the workspace

Run these commands from the `python` directory. If `.env` is missing, copy
`.env.example` to `.env`. On Linux, use `id -u` and `id -g` for `LOCAL_UID`
and `LOCAL_GID`. Set `PYTHON_BIND_IP` to the Docker host's private IP for
trusted network access or `127.0.0.1` for local access.

```sh
docker compose up -d
docker compose exec python bash
```

## Create a Django project

For a new project, run these commands inside the container in `/app`.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install 'Django>=5.2,<5.3'
python -m django startproject config .
python -m pip freeze > requirements.txt
python manage.py migrate
```

For an existing project, put its files in `django/` with `manage.py` at the
top level. Create and activate the virtual environment, then install the
project's dependencies with `python -m pip install -r requirements.txt`.

## Run the development server

For network access, add the IP or hostname you use in your browser to
`ALLOWED_HOSTS` in your Django settings, without the port. For example:

```python
ALLOWED_HOSTS = ["172.31.41.52", "127.0.0.1", "localhost"]
```

From the host's `python` directory, run:

```sh
docker compose exec python .venv/bin/python manage.py runserver 0.0.0.0:8000
```

Open `http://<PYTHON_BIND_IP>:<DJANGO_PORT>/` while the server is running.
The Django development server is for trusted development use only. Press
Ctrl+C to stop the server. The Python container stays running.

Use `docker compose down` to stop the container. The bind-mounted code,
virtual environment and local SQLite database remain in `django/`.
