# Placement Management System (Django)

A Django full-stack Placement Management System (Django Templates + DRF + Chart.js).

> NOTE: `../frontend/proxy.js` is ONLY a plumbing bridge for the Emergent preview
> sandbox (which forces a 2-port setup). You do NOT need it anywhere else.
> On your own machine you run pure Django on a single port.

---

## Prerequisites
- Python 3.10+ installed
- (Optional) PostgreSQL if you want to use it instead of SQLite

## Step-by-step: run locally

1. Open a terminal inside the `backend/` folder (the one containing `manage.py`):
   ```bash
   cd backend
   ```
   (A copy of `requirements.txt` also exists at the project root, so
   `pip install -r requirements.txt` works from either location. All
   `manage.py` commands below must be run from inside `backend/`.)

2. Create & activate a virtual environment:
   ```bash
   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate

   # Windows (PowerShell)
   python -m venv venv
   venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create the database tables (SQLite by default — nothing to configure):
   ```bash
   python manage.py migrate
   ```

5. Load the coordinator account + sample data:
   ```bash
   python manage.py seed_data
   ```
   This creates login **admin / admin123** and demo students/companies/placements.
   (To create the login only, without demo rows, use:
   `python manage.py createsuperuser` instead.)

6. Run the development server:
   ```bash
   python manage.py runserver
   ```

7. Open the app in your browser:
   ```
   http://127.0.0.1:8000/login/
   ```
   Log in with **admin / admin123**.
   Django admin is at http://127.0.0.1:8000/django-admin/

That's it — one command (`runserver`) serves the pages AND the `/api/` JSON.

---

## Using PostgreSQL (optional, for production)
Set these environment variables (or put them in `backend/.env`) BEFORE running migrate:
```
POSTGRES_DB=placement
POSTGRES_USER=postgres
POSTGRES_PASSWORD=yourpassword
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```
When `POSTGRES_DB` is set, Django uses PostgreSQL automatically; otherwise it uses SQLite.
Then: `python manage.py migrate && python manage.py seed_data`.

---

## Production run (no Node, no proxy)
```bash
python manage.py collectstatic --noinput
gunicorn core.wsgi:application --bind 0.0.0.0:8000
```
Static files are served by WhiteNoise. Set `DJANGO_DEBUG=False` and a strong
`DJANGO_SECRET_KEY` in the environment for production.

---

## Common URLs
| Page | URL |
|------|-----|
| Login | `/login/` |
| Dashboard | `/` |
| Students | `/students/` |
| Companies | `/companies/` |
| Applications | `/applications/` |
| Interview Tracking | `/interviews/` |
| Placements | `/placements/` |
| Analytics | `/analytics/` |
| Reports | `/reports/` |
| Settings | `/settings/` |
| REST API root | `/api/` |
| Django admin | `/django-admin/` |
