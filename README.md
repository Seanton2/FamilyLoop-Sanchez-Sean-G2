# FamilyLoop

FamilyLoop is a web app built with Django that helps families stay connected. Users can create family circles, join existing circles using an invite code, and manage circle members from their dashboard.

---

## Live Demo

**Deployment link:** https://familyloop-sanchez-sean-g2.onrender.com

> The site runs on Render's free plan, so the first page load after a quiet period can take 30-60 seconds while it wakes up.

### Test accounts (test passwords only)

| Role | Username | Password | What to try |
|---|---|---|---|
| Family Administrator (account type) | `admin_test` | `Test-Pass-123!` | Admin dashboard, create and manage your own circles |
| Family Member and circle administrator | `owner_test` | `Test-Pass-123!` | Edit or delete "The Sanchez Family", remove members, make another member admin, see the invite code |
| Family Member | `member_test` | `Test-Pass-123!` | View the circle, leave the circle (cannot use admin actions) |
| Family Member | `parent_test` | `Test-Pass-123!` | Second regular member of the demo circle |
| Family Member (no circle yet) | `outsider_test` | `Test-Pass-123!` | Join the demo circle with invite code `FAMILY26`, or try opening a circle you do not belong to (404) |

The accounts and the demo circle "The Sanchez Family" are created automatically on every deploy by `python manage.py seed_demo`.

---

## Implemented and Planned Features

| Feature | Status |
|---|---|
| Registration, login, logout, profile | Implemented |
| Role-based dashboards | Implemented |
| Family circles: create, join with invite code, edit, delete, leave | Implemented |
| Member management: view, remove, transfer administrator | Implemented |
| Interactive map | Coming soon |
| Location history | Coming soon |
| Location sharing on/off, real-time location, notifications, invitations by user | Planned (future work) |

---

## What It Can Do

* **Create Family Circles**: Anyone can create a new family circle and automatically become its administrator.
* **Join with Invite Codes**: Users can join multiple family circles using unique invite codes.
* **Manage & Monitor Circles**: View each circle's member list, edit circle names, remove members (as an admin), or leave a circle anytime.
* **Location Sharing & Family Map *(Coming Soon)***: Toggle real-time location sharing and see active family members on a map.

---

## Built With

* **Backend**: Python & Django
* **Database**: PostgreSQL (Supabase)
* **Frontend**: HTML & CSS

---

## How to Run Locally

1. **Clone the project and open the folder:**
   ```bash
   git clone https://github.com/Seanton2/FamilyLoop-Sanchez-Sean-G2.git
   cd FamilyLoop-Sanchez-Sean-G2
   git checkout develop
   ```

2. **Create a virtual environment and install the requirements:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   ```

3. **Create your `.env` file** (copy `.env.example` to `.env`) and fill in the values. `.env` is ignored by Git and must never be committed.
   ```
   SECRET_KEY=your-long-random-string
   DEBUG=True            # set to False to see the custom 404/500 pages
   ALLOWED_HOSTS=localhost,127.0.0.1
   DB_NAME=...  DB_USER=...  DB_PASSWORD=...  DB_HOST=...  DB_PORT=...   # Supabase PostgreSQL
   ```

4. **Apply the database migrations and start the server:**
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

---

## How to Run the Tests

```bash
python manage.py test
```

* The tests use a temporary in-memory SQLite database, so they never touch the Supabase database and need no database settings in `.env`.
* To run one app only: `python manage.py test circles` or `python manage.py test accounts`.
* The core-feature tests (`circles/tests.py`) cover valid input, invalid input, login required, blocked access to another user's circle, business rules (admin transfer, no admin leaving, no duplicate memberships), and the custom 404/500 pages. The standard-feature tests (`accounts/tests.py`) cover registration, login/logout, profile and dashboard access.

---

## Security and Hardening Notes

* Every circle, dashboard and profile view requires login, and roles are checked inside the views.
* Other families' circles return a 404 when the ID in the URL is changed.
* Delete, leave, remove and transfer-admin actions show a confirmation page on GET and only change data on POST (with a CSRF token). Logout is POST-only.
* Secrets and `DEBUG` come from `.env`.

---

## Deployment Steps (Render + Supabase)

1. **Database (Supabase):** open the project, click **Connect**, and copy the **Session pooler** connection details (host `aws-0-...pooler.supabase.com`, port `5432`, user `postgres.<project-ref>`). Render cannot reach the direct database host, so the pooler is required.
2. **Push the code:** the deployment branch is `main` (work branches -> `develop` -> `main`).
3. **Create the web service on Render:** New > Web Service > connect this GitHub repository > branch `main`.
   * Runtime: **Python 3**
   * Build command:
     ```
     pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate --no-input && python manage.py seed_demo
     ```
   * Start command:
     ```
     gunicorn familyloop.wsgi:application
     ```
   * Instance type: **Free**
4. **Environment variables** (Render > Environment). Nothing secret is in the code:

   | Key | Value |
   |---|---|
   | `PYTHON_VERSION` | `3.12.8` |
   | `SECRET_KEY` | a long random string |
   | `DEBUG` | `False` |
   | `ALLOWED_HOSTS` | `YOUR-SERVICE.onrender.com` |
   | `CSRF_TRUSTED_ORIGINS` | `https://YOUR-SERVICE.onrender.com` |
   | `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | from the Supabase session pooler |

   Render also sets `RENDER` and `RENDER_EXTERNAL_HOSTNAME` automatically; the settings use them to trust the domain, force HTTPS and enable secure cookies.
5. **Deploy.** Render builds, collects static files (served by WhiteNoise), applies the migrations to Supabase, creates the demo data and starts gunicorn. Every push to `main` redeploys automatically.
6. **Check:** open the link in a private window, log in as `owner_test`, open the circle, and visit `/nothing-here/` to see the custom 404 page.
