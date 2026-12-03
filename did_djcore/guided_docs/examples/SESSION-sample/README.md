# SESSION-sample example

Copy this directory to a writable location outside the source checkout, create
a virtual environment, and install the matching package:

```bash
python -m venv .venv
. .venv/bin/activate                 # Windows: .venv\\Scripts\\activate
python -m pip install did-djcore
```

Install and use a local Redis only when testing shared rate limits or enabling
`CORE_ENABLE_REDIS=true`; production requires private authenticated Redis and
`CORE_REDIS_REQUIRED=true`. From this directory run:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit `/auth/login/`, register and activate a user using the development mail
output, then open the protected `/customer/` page. The example `.env.example`
values are local development configuration only. See `../../START-HERE.md`,
`../../README-SESSION.md`, and `../../CONFIGURATION.md`.
