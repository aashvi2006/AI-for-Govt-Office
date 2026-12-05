# JanSahayak AI — Hackathon release candidate

**Start here: [Hackathon setup, deployment and demo guide](HACKATHON.md).**

The current package uses a production-build frontend, a private API proxy, persistent Docker volumes and a consent-based document wallet. Earlier development notes below may describe superseded commands.


# JanSahayak AI

An AI-powered government service application and document verification platform designed to simplify public service delivery, reduce manual verification workload, and improve transparency between citizens and government officials.

## Project Overview

JanSahayak AI provides a unified digital platform where citizens can apply for government services, upload supporting documents, and track their application status.

The platform uses Artificial Intelligence (AI) and Optical Character Recognition (OCR) to extract information from documents, identify inconsistencies, and assist government officers during application verification.

AI assists the verification process. The final decision remains with the authorized government officer.

---

## Key Features

### Citizen Portal

- Citizen registration and authentication.
- Browse available government services.
- Submit government service applications.
- Upload supporting documents.
- View document requirements.
- Track application status.
- View verification findings where permitted.
- Respond to requests for additional information.

### Officer Portal

- Review submitted applications.
- Inspect uploaded documents.
- Review AI-extracted information.
- Identify missing or inconsistent information.
- Review verification results.
- Approve or reject applications.
- Request additional information from citizens.

### Admin Portal

- Administrative dashboard.
- User and role management.
- Government service management.
- Document requirement configuration.
- Verification rule configuration.
- Application monitoring.
- Audit and activity tracking.

### AI and Document Processing

- Optical Character Recognition using Tesseract.
- PDF document processing using Poppler.
- AI-powered structured information extraction using Google Gemini.
- Document requirement verification.
- Missing information detection.
- Cross-document consistency checks.
- Human-in-the-loop verification.

### Authentication and Security

- JWT-based authentication.
- Password hashing using bcrypt.
- Role-based access control.
- Citizen, Officer, and Admin roles.
- Automatic demo account creation.
- Quick sign-in using actual backend authentication.
- Protected API endpoints.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React |
| Frontend Language | TypeScript |
| Build Tool | Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Data Validation | Pydantic |
| Authentication | JWT, bcrypt |
| Artificial Intelligence | Google Gemini |
| OCR | Tesseract OCR |
| PDF Processing | Poppler |
| Background Task Infrastructure | Celery |
| Message Broker | Redis |
| Containerization | Docker |
| Container Orchestration | Docker Compose |
| API Documentation | Swagger UI, OpenAPI |

---

## System Architecture

```mermaid
flowchart TD
    A[Citizen] --> D[React Frontend]
    B[Government Officer] --> D
    C[Administrator] --> D

    D --> E[FastAPI Backend]

    E --> F[Authentication and Authorization]
    E --> G[Application Management]
    E --> H[Document Management]
    E --> I[Verification Engine]

    H --> J[Tesseract OCR and Poppler]
    J --> K[Google Gemini AI]
    K --> I

    F --> L[SQLAlchemy ORM]
    G --> L
    H --> L
    I --> L

    L --> M[(SQLite Database)]

    E --> N[(Redis)]
    N --> O[Celery Worker]

    H --> P[Persistent Document Storage]
```

The frontend, backend, Redis, and Celery worker run inside Docker containers.

SQLite is embedded within the backend application and does not require a separate database container.

Google Gemini is accessed through an external API.

---

## Application Workflow

```mermaid
flowchart TD
    A[Citizen Registration or Login]
    B[Select Government Service]
    C[Complete Application Form]
    D[Upload Supporting Documents]
    E[OCR and AI Information Extraction]
    F[Document Verification]
    G[Officer Review]
    H{Officer Decision}
    I[Application Approved]
    J[Application Rejected]
    K[Additional Information Required]
    L[Citizen Tracks Status]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    H --> J
    H --> K
    K --> D
    I --> L
    J --> L
```

---

## Project Structure

```text
JanSahayak-AI/
├── backend/
│   ├── app/             # API, AI, models, workers, configuration
│   ├── scripts/         # Setup, seeding and evaluation
│   ├── tests/           # Backend tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── public/
│   ├── src/             # Pages, components, services and types
│   ├── Dockerfile
│   ├── package.json
│   └── .env.example
├── data/phase13/       # Synthetic evaluation fixtures and report
├── docs/
│   ├── phases/         # Phase implementation notes
│   ├── fixes/          # Historical bug-fix notes
│   └── REPOSITORY_CLEANUP.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── docker-compose.backend.yml  # Compatibility entry point
├── README.md
└── README_DOCKER.md
```

The SQLite database is generated automatically during backend initialization.

The `.venv` and `node_modules` directories on the host are optional. Docker maintains its own isolated runtime dependencies.

---

## Prerequisites

Before running the project, ensure that the following are available:

- Docker Desktop or Docker Engine.
- Docker Compose V2.
- Git, if cloning the repository.
- Google Gemini API key for AI-powered document extraction.
- Internet connectivity for initial Docker image downloads and Gemini API requests.

There is no requirement to install Python, Node.js, SQLite, Redis, Tesseract, or Celery separately on the host machine.

---

## Installation and Setup

### Step 1: Open the Project

Clone the repository or extract the project into a local directory.

Open a terminal in the project root containing `docker-compose.yml`.

For example, on Windows:

```powershell
cd "D:\AI for Govt Office"
```

### Step 2: Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Only run this command if a `.env` file does not already exist.

Configure the following environment variables:

```env
# Application security
JWT_SECRET=replace_with_a_long_random_secret

# Google Gemini configuration
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite

# Local demo accounts
ENABLE_DEMO_ACCOUNTS=true

# Default administrator configuration
ADMIN_EMAIL=admin@jansahayak.com
ADMIN_PASSWORD=admin123
```

Replace the example JWT secret and Gemini API key with your actual values.

Do not commit the `.env` file to version control.

PostgreSQL credentials are no longer required.

### Step 3: Start Docker

Ensure Docker Desktop or Docker Engine is running.

Validate the Docker Compose configuration:

```bash
docker compose config --quiet
```

### Step 4: Build and Run the Application

Run the entire project using a single command:

```bash
docker compose up --build -d
```

Docker handles:

- Backend image creation.
- Frontend image creation.
- Python dependency installation.
- Node.js dependency installation.
- OCR dependency installation.
- Redis initialization.
- SQLite database creation.
- Database table initialization.
- Demo service initialization.
- Demo account creation.
- Backend startup.
- Celery worker startup.
- Frontend startup.

No manual database setup is required.

### Step 5: Verify Container Status

```bash
docker compose ps -a
```

The following four core services should be running:

| Service | Purpose |
|---|---|
| backend | FastAPI application and AI verification |
| frontend | React web application |
| redis | Message broker |
| worker | Celery background task worker |

---

## Application URLs

| Application | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| Swagger API Documentation | http://localhost:8000/docs |
| ReDoc API Documentation | http://localhost:8000/redoc |
| Backend Health Check | http://localhost:8000/api/health |

---

## Default Demo Accounts

When demo accounts are enabled, three accounts are automatically created during backend initialization.

| Role | Email | Password |
|---|---|---|
| Administrator | admin@jansahayak.com | admin123 |
| Citizen | citizen1@jansahayak.com | citizen1 |
| Government Officer | officer1@jansahayak.com | officer1 |

These accounts are stored in the SQLite database.

Passwords are hashed before being stored.

The initialization script prevents duplicate demo accounts from being created during subsequent restarts.

Existing account passwords are preserved during startup. Fixed demo credentials apply only when a demo account is first created.

### Quick Sign-In

The frontend login page provides three quick sign-in options:

- Sign in as Citizen.
- Sign in as Officer.
- Sign in as Admin.

Each option uses the normal backend authentication API with the corresponding demo account credentials.

Quick sign-in does not bypass authentication or generate mock authentication tokens.

After successful authentication, users are redirected to their respective dashboards.

Manual email and password authentication is also supported.

### Disable Demo Accounts

To disable demo account initialization and quick sign-in, configure:

```env
ENABLE_DEMO_ACCOUNTS=false
```

Rebuild and restart the application:

```bash
docker compose up --build -d
```

Disabling demo account creation does not automatically delete existing demo accounts.

The default accounts and passwords are intended exclusively for local development and demonstrations. They must not be used in production.

---

## Database

JanSahayak AI uses SQLite with SQLAlchemy.

Unlike PostgreSQL, SQLite does not require:

- A separate database server.
- A database container.
- A database username.
- A database password.
- A database network connection.

### Database Location

The database is automatically created at:

```text
backend/data/jansahayak.db
```

Inside the Docker container, the database is accessible at:

```text
/app/data/jansahayak.db
```

The SQLAlchemy connection URL is:

```text
sqlite:////app/data/jansahayak.db
```

The database directory is mounted from the host machine into the backend container to preserve data across container restarts and rebuilds.

### Database Tables

| Table | Description |
|---|---|
| users | Citizen, Officer, and Admin accounts |
| services | Available government services |
| applications | Citizen service applications |
| documents | Uploaded document metadata |
| document_requirements | Required supporting documents |
| eligibility_rules | Configured verification rules |
| audit_logs | Application and user activity records |
| verification_runs | Document verification sessions |
| verification_checks | Individual verification findings |
| extracted_fields | Information extracted from documents |

### Viewing the Database

The database can be inspected using:

- DB Browser for SQLite.
- SQLite Viewer extension for VS Code.
- Python's built-in sqlite3 module.
- SQLite command-line tools, if installed.

Example query to view registered users:

```sql
SELECT id, email, role FROM users;
```

Example query to view available services:

```sql
SELECT * FROM services;
```

Example query to view submitted applications:

```sql
SELECT * FROM applications;
```

### Database Backup

Stop the application before copying the database to ensure a consistent backup:

```bash
docker compose down
```

On Windows PowerShell:

```powershell
Copy-Item .\backend\data\jansahayak.db .\jansahayak_backup.db
```

Restart the application:

```bash
docker compose up -d
```

### Reset the Database

WARNING: Resetting the database permanently deletes all registered users, applications, verification records, and other database information.

Stop the application:

```bash
docker compose down
```

Delete the SQLite database using PowerShell:

```powershell
Remove-Item .\backend\data\jansahayak.db
```

Start the application again:

```bash
docker compose up --build -d
```

The backend should recreate the database, tables, demo services, and demo accounts.

Previously uploaded files may remain in persistent document storage but will no longer be associated with database records.

---

## Dependency Management

All runtime dependencies are managed by Docker.

### Backend Dependencies

Python dependencies are defined in:

```text
backend/requirements.txt
```

The backend Docker image installs dependencies into:

```text
/app/.venv/
```

The backend and Celery worker use the same backend image.

### Frontend Dependencies

Node.js dependencies are defined in:

```text
frontend/package.json
frontend/package-lock.json
```

Dependencies are installed using npm inside the frontend Docker image.

Container location:

```text
/app/node_modules/
```

### Optional Local Dependency Export

For development purposes, the existing Docker dependency export services can be used to attempt to populate local dependency folders.

Python:

```bash
docker compose --profile export-deps run --rm export-python
```

Node.js:

```bash
docker compose --profile export-deps run --rm export-node
```

Expected host locations:

```text
backend/.venv/
frontend/node_modules/
```

These exported dependencies are Linux-based and may not be directly compatible with Windows.

They are not required for Docker execution.

Do not commit dependency directories to Git.

---

## AI Verification Pipeline

The document verification pipeline consists of the following stages:

1. Document upload.
2. File processing.
3. OCR text extraction.
4. AI-assisted structured information extraction.
5. Document requirement verification.
6. Cross-document consistency checking.
7. Verification result generation.
8. Government officer review.
9. Final application decision.

### Google Gemini

Google Gemini assists with extracting and interpreting relevant information from uploaded documents.

Configure the API key in the root `.env` file:

```env
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Gemini requires internet connectivity and a valid API key.

### Tesseract OCR

Tesseract extracts text from supported images and scanned documents.

It is installed inside the backend Docker image.

The current OCR configuration primarily supports English documents.

### Poppler

Poppler supports PDF processing and conversion of PDF pages into images for OCR.

It is installed automatically inside the backend Docker image.

### Human-in-the-Loop Verification

AI-generated findings are advisory.

An authorized government officer remains responsible for reviewing documents and recording the final application decision.

AI-generated inconsistencies must not be treated as conclusive evidence of fraud.

---

## Background Task Infrastructure

Redis and Celery provide infrastructure for background processing.

Potential background tasks include:

- Asynchronous document verification.
- OCR processing.
- AI extraction.
- Application notifications.
- Report generation.
- Scheduled maintenance.

The current verification pipeline remains primarily synchronous.

The Celery worker infrastructure is available, but full asynchronous verification requires further implementation.

---

## Useful Docker Commands

### Start the Application

```bash
docker compose up --build -d
```

### Start with Live Logs

```bash
docker compose up --build
```

### Stop the Application

```bash
docker compose down
```

### Restart All Services

```bash
docker compose restart
```

### Check Container Status

```bash
docker compose ps -a
```

### View All Logs

```bash
docker compose logs -f
```

### View Backend Logs

```bash
docker compose logs -f backend
```

### View Frontend Logs

```bash
docker compose logs -f frontend
```

### View Worker Logs

```bash
docker compose logs -f worker
```

### View Redis Logs

```bash
docker compose logs -f redis
```

### Rebuild Backend

```bash
docker compose build backend
docker compose up -d backend worker
```

### Rebuild Frontend

```bash
docker compose up --build -d frontend
```

### Rebuild Without Cache

```bash
docker compose build --no-cache
docker compose up -d
```

### Open Backend Container Shell

```bash
docker compose exec backend sh
```

### Open Frontend Container Shell

```bash
docker compose exec frontend sh
```

### Remove Obsolete Containers

```bash
docker compose up --build -d --remove-orphans
```

---

## Troubleshooting

### Docker Compose Environment Variable Error

If Docker reports a missing required environment variable, verify that the root `.env` file exists and contains all required values.

For example:

```env
ADMIN_EMAIL=admin@jansahayak.com
ADMIN_PASSWORD=admin123
ENABLE_DEMO_ACCOUNTS=true
```

Validate the configuration:

```bash
docker compose config --quiet
```

### Container Remains in Created State

Check the service status:

```bash
docker compose ps -a
```

Attempt to start the services:

```bash
docker compose up -d
```

Inspect the startup error and container logs before modifying the configuration.

### Celery Worker Fails to Start

Inspect worker logs:

```bash
docker compose logs --tail=100 worker
```

Ensure the backend requirements include Celery with Redis support and the packaging dependency.

Rebuild the backend image if dependencies were changed.

### Login Returns HTTP 422

Verify that:

- The email address is valid.
- All required login fields are provided.
- The request payload matches the backend authentication schema.

Use the default `.com` demo email addresses rather than `.local` addresses.

### Login Returns HTTP 401

Verify the email address and password.

Check whether the account exists in the SQLite database.

Inspect backend logs:

```bash
docker compose logs --tail=100 backend
```

### Demo Accounts Are Missing

Ensure demo account creation is enabled:

```env
ENABLE_DEMO_ACCOUNTS=true
```

Recreate the backend container:

```bash
docker compose up --build -d --force-recreate backend
```

If necessary, run the initialization script manually:

```bash
docker compose exec backend python -m scripts.create_admin
```

### SQLite Database Is Locked

SQLite supports concurrent reads but has limited concurrent write capacity.

Close unnecessary database editing tools and allow active transactions to finish.

Do not delete SQLite journal files while the application is running.

Inspect backend and worker logs if the problem persists.

### Old PostgreSQL Container Still Exists

PostgreSQL is no longer required.

Remove obsolete containers:

```bash
docker compose up --build -d --remove-orphans
```

This does not intentionally remove the old PostgreSQL data volume.

### Gemini AI Is Not Working

Verify:

- The Gemini API key is valid.
- The configured model is available.
- Internet connectivity is working.
- API quota has not been exhausted.
- Backend logs do not contain API authentication errors.

Recreate the backend after changing environment variables:

```bash
docker compose up -d --force-recreate backend worker
```

---

## Security Guidelines

- Never commit API keys or JWT secrets.
- Never commit the `.env` file.
- Never commit SQLite database files containing personal information.
- Never use real citizen documents for demonstrations.
- Use synthetic documents and sample application data.
- Use strong passwords outside local demonstrations.
- Disable demo account functionality before production deployment.
- Remove existing default demo accounts before production deployment.
- Restrict access according to user roles.
- Validate uploaded files and enforce file size restrictions.
- Protect stored documents and application records.
- Treat AI-generated findings as advisory.
- Maintain human oversight for final decisions.

---

## Development Roadmap

### Phase 1: Core Infrastructure

- Docker-based application setup.
- FastAPI backend.
- React frontend.
- SQLite and SQLAlchemy integration.
- Redis and Celery infrastructure.
- Automatic demo account initialization.
- Role-based authentication.

### Phase 2: Government Service Management

- Government service catalogue.
- Service-specific application forms.
- Configurable document requirements.
- Application submission.
- Application status tracking.

### Phase 3: AI and Document Verification

- OCR integration.
- AI-powered structured information extraction.
- Configurable verification rules.
- Cross-document consistency checks.
- Verification findings and explanations.
- Improved document processing reliability.

### Phase 4: Officer and Admin Workflows

- Officer review dashboard.
- Application decision management.
- Requests for additional information.
- User management.
- Service configuration.
- Audit and activity tracking.

### Phase 5: Future Enhancements

- Fully asynchronous document verification.
- Multilingual interface.
- Regional language OCR.
- Application notifications.
- Intelligent citizen assistance chatbot.
- Advanced document authenticity checks.
- Application analytics and reporting.
- Automated testing.
- Production deployment.
- Scalability and performance improvements.

---

## Production Considerations

The current Docker configuration is intended for development and hackathon demonstrations.

Before production deployment, the following improvements should be considered:

- Migration to a production-grade database such as PostgreSQL.
- HTTPS and secure reverse proxy configuration.
- Production frontend build and hosting.
- Secure secret management.
- Removal of default demo accounts.
- Strong authentication and authorization policies.
- Rate limiting.
- Secure document storage.
- Malware scanning for uploaded documents.
- Database migrations and automated backups.
- Monitoring and centralized logging.
- Load testing.
- Privacy and regulatory compliance.
- Independent security assessment.

SQLite is suitable for local development and small-scale demonstrations but may not be appropriate for high-concurrency government deployments.

---

## Team Development Guidelines

- Use Git branches for individual features.
- Keep frontend, backend, and AI modules coordinated.
- Maintain consistent API contracts.
- Avoid committing secrets and generated dependencies.
- Test changes before merging.
- Preserve existing functionality when implementing new features.
- Document significant architectural changes.
- Use synthetic data for testing.
- Perform regular end-to-end integration testing.

---

## Project Objective

JanSahayak AI aims to make government service applications more accessible, efficient, transparent, and easier to verify.

By combining digital application management, document processing, artificial intelligence, and human oversight, the platform seeks to reduce repetitive administrative work while maintaining accountability in government decision-making.

---

## Disclaimer

JanSahayak AI is a development and demonstration project.

It is not an official government portal and is not affiliated with any government authority unless explicitly authorized.

AI-generated verification results are advisory and must not be considered final eligibility decisions, legal determinations, or conclusive evidence of document fraud.

---

**JanSahayak AI — Simplifying Government Services Through Intelligent Assistance.**

## Corrective implementation update

See [corrective implementation and known limitations](docs/fixes/CORRECTIVE_IMPLEMENTATION.md). The verification endpoint now queues a background job; the citizen pre-check requires explicit confirmation before officer submission. Docker Compose must start the worker and Redis as well as the API. The measured synthetic OCR benchmark is in `data/phase13/actual_ocr_benchmark.json`. This development build is not end-to-end certified.
