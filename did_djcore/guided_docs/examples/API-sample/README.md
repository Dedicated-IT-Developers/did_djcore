# API-sample example

Copy this directory to a writable location outside the source checkout, create
a virtual environment, and install the package that matches the docs:

```bash
python -m venv .venv
. .venv/bin/activate                 # Windows: .venv\\Scripts\\activate
python -m pip install "did-djcore[api]"
```

Install and use a local Redis only when testing shared rate limits or enabling
`CORE_ENABLE_REDIS=true`; production requires private authenticated Redis and
`CORE_REDIS_REQUIRED=true`. From this directory run:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Use the browser pages to register/login, then call the protected
`GET /api/profile/` endpoint with the returned bearer token. The example
`.env.example` values are local development configuration only. See
`../../START-HERE.md`, `../../README-API.md`, and `../../CONFIGURATION.md`.
