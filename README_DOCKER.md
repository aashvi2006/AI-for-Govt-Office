# Docker development setup (SQLite)
Start Docker Desktop in Linux container mode. Keep the root .env; set JWT_SECRET, ADMIN_EMAIL (a valid email such as admin@jansahayak.com) and ADMIN_PASSWORD. Gemini is optional. POSTGRES_PASSWORD and old DATABASE_URL values in the root .env are unused by Compose. Do not commit secrets.

From the project root:

    docker compose up --build -d --remove-orphans
    docker compose ps -a

Subsequent starts: docker compose up --build -d
Frontend: http://localhost:5173; API: http://localhost:8000/docs.
Admin and demo services are initialized automatically; existing admin passwords are unchanged. SQLite is created at backend/data/jansahayak.db (container /app/data/jansahayak.db). Backend and worker share this directory. Foreign keys and a 30-second busy timeout are enabled; rollback journal is used for Windows bind mounts. Stop containers before copying the database for backup. Do not edit the file while the application is running.

Old PostgreSQL records are not migrated. The old volume is not deleted by this update. Existing uploads_data is retained, but old uploads are not linked to new records. Do not run docker compose down -v unless intentionally deleting volumes.

Runtime dependencies remain in /app/.venv and /app/node_modules inside images. Optional Linux dependency snapshots:

    docker compose --profile export-deps run --rm export-python
    docker compose --profile export-deps run --rm export-node

These are not native Windows environments and may fail on Windows symlinks.

Troubleshoot: docker compose logs --tail=100 backend worker frontend. Stop: docker compose down. Verification is synchronous; Celery remains a placeholder. English OCR is local; Gemini requires internet and an API key. Local development only; SQLite has limited concurrent writes.

### Local quick sign-in

Compose enables `ENABLE_DEMO_ACCOUNTS=true` by default. On startup the three
fixed demo accounts are seeded using real password hashes: admin@jansahayak.com
(admin123), citizen1@jansahayak.com (citizen1), officer1@jansahayak.com (officer1).
Existing matching active accounts have their passwords synchronized; conflicting
roles or inactive accounts stop initialization. Old accounts are not deleted.
These public credentials are for local demos only. Disabling the flag hides quick
sign-in and stops seeding, but does not remove previously created accounts.
Use a separate database without demo accounts for production.
