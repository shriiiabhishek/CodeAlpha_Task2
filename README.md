# LinkedIn Lite

![Python](https://img.shields.io/badge/Python-Django-blue)
![Database](https://img.shields.io/badge/Database-SQLite-003B57)
![Frontend](https://img.shields.io/badge/UI-Django%20Templates%20%7C%20Vanilla%20JS-0A66C2)

A Django-based professional networking application for students, graduates, developers, and job seekers. Members can create profiles, build a connection network, exchange private messages with accepted connections, and explore and apply for jobs.

> **Application note:** Django templates, CSS, and vanilla JavaScript power the working web application. The `src/` directory is a separate, currently unintegrated Vite/React scaffold.

## Project overview

The application uses Django for authentication, server-rendered pages, REST endpoints, and business rules. SQLite is the single configured application database. The site includes social networking, private messaging, job listings and applications, company profiles, notifications, and staff-only administration and analytics.

### Implemented features

#### Accounts and profiles

- Django registration, login, logout, and secure password hashing.
- Member profiles with name, headline, biography, education, skills, location, contact information, avatar, and privacy settings.
- The home feed greets the signed-in member and shows their login time in the browser's local timezone.
- Login presence is stored in SQLite and visible to staff in Django Admin. Authenticated activity refreshes presence; logout clears it, and idle presence expires after two minutes on a subsequent authenticated request.
- Staff can search the user list and inspect profile details inline. Password hashes are not included in the custom user detail form.
- Profile QR-code and profile-only PDF downloads.

#### Networking and social features

- Connection requests with pending, accepted, rejected, and canceled states.
- Connections are distinct from follows. Members can follow or unfollow, and can accept, reject, cancel, or remove connections.
- Profile, search, and network views show connection status and appropriate connect/message actions.
- Posts with image uploads, editing and deletion; likes and comments with AJAX updates.
- Notifications for network, post, messaging, and job-application events.
- Member blocking, user reports, and skill endorsements.

#### Private messaging

- One-to-one conversations with message history, sender identification, timestamps, read status, unread counts, and conversation/user search.
- Chat updates use periodic HTTP polling; typing and online indicators are approximate and are not WebSocket-based.
- **Only currently accepted connections may start, view, or send messages.** Server-side checks also protect private message attachments. Removing a connection or blocking a member revokes access.
- Supported attachments include common images, PDF/DOCX documents, and audio formats, with type and size validation.

#### Jobs and companies

- Company profiles with descriptions and logo uploads, plus company job listings.
- Job listings include category, required skills, location, work mode, employment type, experience, compensation, deadline, and description.
- Search by title, company, or skills; filter by category, location, work mode, and employment type.
- PDF/DOCX resume applications with file validation, ownership checks, duplicate-application prevention, application history, and status updates.
- Optional category-based assessments scored on the server; recruiter/admin status changes enforce assessment requirements where configured.
- Demo listings for Full Stack Engineer, Python Developer, Java Developer, and SQL Developer are labeled as fictional, not real vacancies.

#### Administration and analytics

- Django Admin for staff and superusers, including users/profiles, companies, jobs, applications, notifications, and networking records.
- Read-only messaging and user-presence administration.
- Staff-only analytics dashboard/API for application, network, profile privacy, skills, and post-engagement summaries.
- Internal Django REST Framework endpoints for member/profile and post features.

VoiceMate and Career AI were removed. The project does not require an external AI API or other external API integration.

## Latest updates

- Consolidated the Django configuration to one SQLite database: `db.sqlite3`.
- Added connection-gated messaging and protected conversation/media access.
- Added searchable job portal features, company profiles, and application workflows.
- Added persistent active-login presence in the `messaging_userpresence` table and a staff-visible Admin listing.
- Added idempotent demo seeding that reuses matching existing accounts without changing their passwords.
- Added database migrations for the new and updated models.
- Updated `.gitignore` to exclude local databases, backup files, environment files, virtual environments, caches, and uploaded media.

## Technology

| Area | Technologies |
| --- | --- |
| Working frontend | Django Templates, HTML5, CSS3, vanilla JavaScript |
| Backend | Python, Django, Django REST Framework |
| Database | SQLite (`db.sqlite3`) |
| Uploads and documents | Pillow, validated file uploads, ReportLab PDF generation |
| Optional scaffold | React, TypeScript, Vite under `src/` (not integrated with Django pages) |

The Python dependency ranges are listed in [`requirements.txt`](requirements.txt). The separate JavaScript scaffold dependencies are listed in [`package.json`](package.json). The Django app was validated locally with Python 3.13 and Django 4.2.

## Project structure

```text
accounts/       Authentication, forms, and demo-data command
dashboard/      Staff-only analytics dashboard and API
jobs/           Companies, job listings, applications, assessments
linkedin_lite/  Django settings, middleware, and root URLs
messaging/      Conversations, messages, presence, and access checks
network/        Connections, follows, notifications, blocks, reports
posts/          Feed, posts, likes, comments, and API
profiles/       User profiles, profile APIs, PDF and QR generation
templates/      Django-rendered pages and shared components
static/         CSS and browser JavaScript
media/          Local uploaded files; do not commit private uploads
backups/        Local database backups; excluded from Git
screenshots/     Existing UI screenshots
src/            Separate Vite/React scaffold, not used by Django
db.sqlite3      Local SQLite database; excluded from Git
```

Demo images currently included in the repository are sample assets. User-uploaded media and local database/backups are excluded by `.gitignore`.

## Installation and local setup

### Windows PowerShell

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For a fresh checkout, create the database schema and optionally load fictional demo data:

```powershell
python manage.py migrate
python manage.py seed_demo
```

Create a staff administrator when needed:

```powershell
python manage.py createsuperuser
```

Start the Django application:

```powershell
python manage.py runserver 127.0.0.1:3000
```

Open <http://127.0.0.1:3000>. The primary site uses Django directly; no Node build is required to run it. The optional `server.ts` launcher runs migrations and demo seeding before starting Django, so use the Python command above when you do not want that automatic seed behavior.

## Database and migrations

`linkedin_lite/settings.py` defines one database alias, `default`, pointing to the project-root `db.sqlite3`. Companies, jobs, applications, profiles, connections, messages, login presence, and other Django models use this database.

For an existing database, make a verified backup before applying schema changes:

```powershell
python manage.py migrate
```

Keep local database backups inside `backups/`. Do not replace the active database with an older backup, and do not commit `db.sqlite3`, backup copies, or private user data.

### Inspect current active logins

Open **Admin → Messaging → User presences** as a staff user. Active status is refreshed by authenticated requests and a browser heartbeat. A user who logs out is marked inactive immediately; idle sessions are marked inactive after two minutes when a subsequent authenticated request is processed.

The following query can be run against the local SQLite database:

```sql
SELECT u.username, u.email, p.is_active, p.last_seen
FROM auth_user AS u
JOIN messaging_userpresence AS p ON p.user_id = u.id
WHERE p.is_active = 1;
```

## Configuration and security

The project reads deployment settings from environment variables. `.env` files are not automatically loaded by Django. Before deployment, configure a strong secret key and restrict allowed hosts:

```powershell
$env:DJANGO_DEBUG = "False"
$env:DJANGO_SECRET_KEY = "<set a long random secret outside source control>"
$env:DJANGO_ALLOWED_HOSTS = "your-domain.example"
$env:DJANGO_CSRF_TRUSTED_ORIGINS = "https://your-domain.example"
```

- Never commit `.env` files, API keys, secret keys, credentials, the local SQLite database, backups, or private uploads.
- Production should use HTTPS and a deployment-specific secret manager/environment.
- Django authentication and CSRF middleware protect account and state-changing routes.
- Private resumes, private-profile media, and message attachments have server-side access checks.
- Demo job listings are fictional. They must not be presented as verified vacancies.

## Demo data and user accounts

`python manage.py seed_demo` creates missing sample accounts, profiles, posts, and job data. It is idempotent and does not reset passwords for matching existing users. Newly created demo users receive Django-hashed passwords; the command source contains the local demo seeding behavior. Do not use demo accounts on a public deployment.

The requested demo profile names include Priya Nair, Abhishek Shrivastava, Abhishek Nigam, Saurabh Kulshrestha, and Radha Bhatnagar. Existing matching users are reused. The command also creates clearly labeled fictional sample jobs for the four requested categories.

## Routes

| Route | Purpose |
| --- | --- |
| `/accounts/login/`, `/accounts/register/` | Sign in and create an account |
| `/profiles/me/`, `/profiles/edit/` | View or edit your profile |
| `/profiles/search/` | Search members |
| `/network/` | Connections, requests, follows, and notifications |
| `/messages/` | Connection-only private inbox |
| `/jobs/` | Search job listings |
| `/jobs/post/` | Create a company profile or listing |
| `/jobs/applications/mine/` | View your applications |
| `/admin/` | Staff Django administration |
| `/analytics/` | Staff-only application analytics |

## Screenshots

These screenshots are already present in the repository. Some may show the UI before the latest feature updates.

| Login | Home feed (desktop) |
| --- | --- |
| ![Login screen](screenshots/01_login.png) | ![Desktop home feed](screenshots/02_home_desktop.png) |

| Network | Member search |
| --- | --- |
| ![Network screen](screenshots/03_network.png) | ![Member search](screenshots/04_search.png) |

| Profile | Home feed (mobile) |
| --- | --- |
| ![Profile screen](screenshots/05_profile.png) | ![Mobile home feed](screenshots/06_home_mobile.png) |

## Tests and checks

Run the project checks and tests:

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
```

The test runner uses a temporary test database. Applying migrations with `python manage.py migrate` affects the configured local `db.sqlite3`.

## Future improvements

Possible future work (not currently implemented):

- Use PostgreSQL for a multi-instance production deployment.
- Replace periodic message polling with Django Channels/WebSockets.
- Add email verification, account recovery, and deployment-ready operational monitoring.
- Add continuous integration and automated deployment workflows.

## Developer

**Abhishek Shrivastava**
GitHub: [@shriiiabhishek](https://github.com/shriiiabhishek)
