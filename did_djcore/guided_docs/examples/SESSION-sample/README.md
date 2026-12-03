# SESSION-sample example

Copy this directory to a writable location. Install `did-djcore[redis]` (session projects can use the base package). From this directory run:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The example `.env` is local development configuration. See ../../START-HERE.md and the matching detailed guide for configuration and authentication.
