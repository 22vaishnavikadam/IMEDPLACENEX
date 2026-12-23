# IMEDPLACENEX Flow

A full-stack placement management system for students and the Training & Placement Office (TPO) at IMED, Pune. Students build profiles, upload resumes, browse eligible placement drives and track applications; the TPO team manages companies, drives, selection rounds, results and notifications from an admin dashboard.

## Tech stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios
- **Backend:** Python, Flask, PyMongo, PyJWT, bcrypt, Flask-Limiter
- **Database & services:** MongoDB, Redis (rate limiting), Cloudinary (resume storage), Gemini API (AI guidance), SMTP (email notifications)
- **DevOps:** Docker, Docker Compose (Gunicorn + Nginx + Redis), health checks

## Features

- Separate **Student** and **TPO (admin)** roles with JWT authentication and role-based access control
- Company management, placement drives, applications, selection rounds, result publishing and notifications
- Rule-based drive eligibility checks (CGPA, department, graduation year, backlogs, required skills) in a dedicated eligibility service
- PDF resume upload with text extraction and AI-assisted guidance, with graceful fallback when AI is unavailable
- Rate limiting and unique indexes to prevent duplicate applications
- Automated backend tests covering admin APIs, eligibility rules and integrations

## Project structure

```
frontend/   React + TypeScript single-page app (Vite)
backend/    Flask REST API (routes -> services -> database)
docs/       Architecture, class diagram and use-case diagram
docker-compose.yml
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the system design.

## Run locally with Docker

1. Copy `backend/.env.example` to `backend/.env` and fill in your own values (MongoDB URI, JWT secret, and optional Gemini/Cloudinary/SMTP keys). Never commit `.env`.
2. Start everything:

```bash
docker compose up --build
```

3. Open http://localhost:8080

## Run without Docker

Backend:

```bash
cd backend
python -m venv .venv
# activate the virtual environment, then:
pip install -r requirements.txt
python run.py
```

Frontend (in a second terminal):

```bash
cd frontend
npm install
npm run dev
```

## Environment variables

Backend variables are listed in `backend/.env.example`; the frontend only uses the public `VITE_API_BASE_URL` (see `frontend/.env.example`). All secrets stay on the backend — the frontend never talks to MongoDB or third-party APIs directly.

## Tests

```bash
cd backend
python -m pytest tests/
```

## Author

Vaishnavi Kadam — MCA (Cloud Computing & Data Science), IMED Pune
GitHub: https://github.com/22vaishnavikadam
