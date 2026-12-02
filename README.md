# FamilyLoop

FamilyLoop is a web app built with Django that helps families stay connected. Users can create family circles, join existing circles using an invite code, and manage circle members from their dashboard.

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
