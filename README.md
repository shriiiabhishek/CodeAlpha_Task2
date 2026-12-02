# LinkedIn Lite

A lightweight professional social networking platform built with **Python Django**, **Django REST Framework**, **SQLite**, **HTML5**, **CSS3**, and **Vanilla JavaScript**.

Designed for students, fresh graduates, developers, and job seekers to create structured professional profiles, share text and image updates, interact through live likes and comments, and grow their professional network.

---

## Tech Stack

- **Frontend:** HTML5 (Django Templates), CSS3 (Responsive Grid & Custom Properties), Vanilla JavaScript (Fetch API / AJAX)
- **Backend:** Python 3, Django, Django REST Framework
- **Database:** SQLite (`db.sqlite3`) with relational ForeignKey, OneToOne, Unique, and Check constraints
- **Media Validation:** Pillow (`PIL`) for uploaded avatar and post image verification

---

## Project Structure

```text
linkedin-lite/
├── manage.py
├── requirements.txt
├── README.md
├── linkedin_lite/          # Django project settings, URLs, WSGI/ASGI, cookie middleware
├── accounts/               # Registration, login, logout, and demo seed command
├── profiles/               # UserProfile model, edit/detail views, search, DRF endpoints
├── posts/                  # Post, Comment, Like models, feed views, DRF endpoints
├── network/                # Follow model, My Network, followers/following lists, DRF endpoints
├── templates/              # HTML5 templates (base, accounts, profiles, posts, network)
├── static/                 # CSS3 stylesheets and Vanilla JS interactions
└── media/                  # Uploaded and seeded profile avatars & post images
```

---

## Database Schema

1. **User** (`django.contrib.auth.models.User`) — Authentication and account credentials.
2. **UserProfile** — `OneToOneField(User)`, full name, headline, about, education, skills, location, contact info, avatar.
3. **Post** — `ForeignKey(User)`, text content, optional image, timestamps, chronological ordering (`-created_at`).
4. **Comment** — `ForeignKey(Post)` and `ForeignKey(User)`, comment text, timestamp.
5. **Like** — `ForeignKey(Post)` and `ForeignKey(User)` with `UniqueConstraint(['post', 'user'])` preventing duplicate likes.
6. **Follow** — `ForeignKey(User, related_name='following_relations')` and `ForeignKey(User, related_name='follower_relations')` with `UniqueConstraint(['follower', 'following'])` and `CheckConstraint` preventing self-follows.

---

## Installation & Running Locally

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Apply database migrations:**
   ```bash
   python3 manage.py makemigrations
   python3 manage.py migrate
   ```

3. **Seed sample demo accounts & posts (optional, idempotent):**
   ```bash
   python3 manage.py seed_demo
   ```

4. **Run the development server:**
   ```bash
   python3 manage.py runserver 0.0.0.0:3000
   ```
   Open `http://127.0.0.1:3000` in your browser.

---

## Sample Test Accounts

All seeded demo accounts use the password **`DemoUser@2026`**:

| Username | Role / Headline |
| --- | --- |
| `aarav_sharma` | Computer Science Final Year \| Python & Django Developer |
| `maya_lin` | Product Designer & Frontend Engineer \| Design Systems |
| `rohan_verma` | Junior Full-Stack Engineer \| Open Source Contributor |
| `elena_rostova` | Backend & Cloud Infrastructure Engineer \| Mentor for Grads |

---

## Running Automated Tests

```bash
python3 manage.py test
```

The test suite verifies account registration/login/logout, profile editing and image upload validation, member search, post creation/editing/deletion with ownership checks, duplicate-safe likes, comment creation/deletion permissions, and follow/unfollow constraints.

---

Copyright All India Right Abhishek Shrivastava @2026
