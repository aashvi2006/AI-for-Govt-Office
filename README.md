# JanSahayak AI
FastAPI + SQLite + SQLAlchemy, React, JWT roles, service applications, document uploads, officer/admin review, configurable verification rules, local OCR and optional Gemini extraction.

See README_DOCKER.md for setup. Start Docker Desktop and run `docker compose up --build -d --remove-orphans` from the project root after configuring .env.

Database: backend/data/jansahayak.db. Fresh database; no PostgreSQL migration. API docs: http://localhost:8000/docs.

Verification is advisory and requires human review. Celery infrastructure is present but verification remains synchronous. Tables are created using SQLAlchemy create_all; schema migrations are not configured. Use synthetic documents only; this is a local prototype, not a production government deployment.
