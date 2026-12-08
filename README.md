# HireFlow — End-to-End DevOps Job Portal

A complete multi-page Job Portal web application built with **Python Flask**, **SQLite**, **Docker**, and **Pytest**, ready for CI/CD deployment to AWS EC2.

## Features
- **Home Page:** Hero search bar, live portal stats, and featured job cards.
- **Browse Jobs:** Search & filter by keyword, location, category, and job type.
- **Job Detail & Apply:** Full role overview, skill tags, and candidate application form.
- **Authentication:** Secure Register/Login with password hashing for **Recruiters** and **Candidates** (includes 1-click Demo Accounts).
- **Recruiter Dashboard:** Post new jobs, delete listings, review applicants, and update status (`Pending`, `Shortlisted`, `Rejected`).
- **Candidate Tracker:** View all submitted applications and live status updates.
- **DevOps Ready:** `/health` and `/api/jobs` JSON endpoints, `pytest` test suite, `Dockerfile` with Gunicorn, and `docker-compose.yml`.

## Demo Credentials
- **Recruiter:** `recruiter@demo.com` / `demo123`
- **Candidate:** `candidate@demo.com` / `demo123`

## Quick Start (Local)
```bash
pip install -r requirements.txt
pytest
python app.py
```
Open `http://localhost:5000` in your browser.

## Quick Start (Docker)
```bash
docker build -t job-portal .
docker run -p 5000:5000 job-portal
```
Or with Docker Compose:
```bash
docker compose up --build
```
