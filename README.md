# JanSahayak AI

**Apply once. Reuse with consent. Verify faster.**

JanSahayak AI is a hackathon prototype for AI-assisted government service delivery. It reduces repeated document uploads and manual screening by combining a personal document vault, OCR, Gemini-powered extraction, evidence-backed classification, configurable verification rules and human officer review.

> AI assists; officers decide. This is not an official government service or a certificate-authentication system. Use fictional documents only.

## Problem and solution

Citizens repeatedly prove the same facts across services, while officers manually check applications, documents and eligibility rules. JanSahayak provides a guided application workflow, reusable citizen-controlled documents, and structured findings that officers can inspect instead of starting from scratch.

## Features

| Citizen | Officer | Administrator |
|---|---|---|
| Registration and role-based sign-in | Assigned application queue | User and officer management |
| Service discovery and catalogue-grounded assistant | Original document preview | Service catalogue configuration |
| Personal document vault with direct upload and automatic scanning | Extracted fields and supporting evidence | Document requirements and verification rules |
| OCR text, detected categories and field-level feedback | Verification history and review findings | Application monitoring and audit logs |
| Vault selection or direct upload for application requirements | Individual document verification | Analytics and officer reassignment API |
| Same document across compatible categories | Approve, reject or request additional information | |
| AI autofill suggestions, confirmation and status tracking | Human final decision with remarks | |

English/Hindi assistance and browser-dependent voice input and text-to-speech are available; full interface localization and accessibility testing remain outstanding.

## Document intelligence

The pipeline validates file formats, signatures, size and readability; extracts embedded PDF text or uses Tesseract OCR; uses Gemini for structured extraction; and grounds accepted fields in available document evidence. Explicitly labelled OCR values can supplement omitted AI fields. Processing errors and uncertain information are surfaced rather than silently passed.

### Classification rules

| Category | Required evidence-backed fields |
|---|---|
| Identity proof | Name, date of birth, gender |
| Income proof | Name, income |
| Academic marksheet | Citizen/student name, institution |
| Address proof | Name, address |

Aliases include DOB / D.O.B., sex / gender, applicant / student / candidate name, school / college / university name, and residential / permanent address. Income and dates are normalized; monthly income is not treated as annual income. Other specialist document types may be recognized, but ambiguous or unsupported information requires review.

A single document may match multiple categories. For example, an identity card with name, DOB, gender and address can fill identity and address requirements. Duplicate copies are not treated as independent corroborating evidence. These rules establish field compatibility, not official authenticity or suitability for every service.

### Document vault

Citizens upload documents before starting an application, consent to AI processing, inspect OCR text and field feedback, and select compatible files from the vault when completing an application. Scans run through the worker, with status reporting and retry controls. Existing scans can be rerun after classification updates. Revoking future reuse does not erase copies already attached to applications. AI screening is distinct from officer verification.

## Architecture

```mermaid
flowchart TD
    C[Citizen portal] --> F[React + TypeScript / Nginx]
    O[Officer portal] --> F
    A[Admin portal] --> F
    F -->|REST / JWT| B[FastAPI]
    B --> D[(SQLite + SQLAlchemy)]
    B --> S[(Persistent document storage)]
    B --> R[(Redis job broker)]
    R --> W[Celery worker]
    W --> S
    W --> P[PDF text / Tesseract OCR]
    P --> G[Gemini structured extraction]
    G --> E[Evidence checks + field classification]
    E --> V[Deterministic verification rules]
    V --> D
    D --> B
    B -->|Reports and status| F
```

The API and worker share database and upload volumes. The frontend uses the Nginx `/api` reverse proxy; production assets are built with TypeScript and Vite. Gemini is an external API, not a locally trained model.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Bootstrap, Nginx |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy |
| Data | SQLite, persistent Docker volumes |
| AI / OCR | Google GenAI SDK, Gemini, Tesseract, pypdf, Poppler, Pillow |
| Background processing | Celery, Redis |
| Security | JWT, bcrypt, role and ownership checks |
| Deployment / tests | Docker Compose, pytest |

## Quick start (local demo)

Prerequisites: Docker Desktop / Docker Engine with Compose v2, Python on the host for helper scripts, internet access and a Gemini API key. Node.js is only needed for a host-side frontend build.

From the repository root:

```powershell
python scripts/setup_demo.py
```

This creates a local `.env` with a random JWT secret and demo accounts enabled, unless the file already exists. If it exists, inspect it rather than overwrite it. Set the following values in `.env`:

```dotenv
# Keep the generated random JWT_SECRET; never publish it.
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
ENABLE_DEMO_ACCOUNTS=true
BIND_ADDRESS=127.0.0.1
```

The model above is the current repository configuration; availability depends on the API account. Never commit the actual key or `.env`.

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps
python scripts/smoke_test.py
```

| Endpoint | URL |
|---|---|
| Web application | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Swagger / OpenAPI | http://localhost:8000/docs |
| Health | http://localhost:8000/api/health |

### Local demo accounts

| Role | Email | Password |
|---|---|---|
| Citizen | citizen1@jansahayak.com | `citizen1` |
| Officer | officer1@jansahayak.com | `officer1` |
| Admin | admin@jansahayak.com | `admin123` |

These are fixed local demo credentials. Existing passwords may differ because startup preserves accounts. Never expose the demo stack to the public internet.

## Suggested live demo

1. Sign in as a citizen or register a fictional citizen matching the sample documents.
2. Ask the assistant for scholarship requirements and open the service catalogue.
3. Upload an identity card, income certificate and marksheet to the personal vault. Wait for scans and inspect the extracted name, DOB, income, issue date and institution.
4. Show identity/address multi-category classification using one compatible document.
5. Create a scholarship application and choose documents from the vault rather than upload them again. Use the same document across compatible requirements where applicable.
6. Run AI verification; inspect findings, review suggested values, and confirm submission.
7. Sign in as the assigned officer, inspect the evidence and original documents, mark mandatory documents verified and issue a decision.
8. Return to the citizen portal to show status. Demonstrate a second application reusing existing documents and then show the admin audit log.

Use the separate `JanSahayak-demo-documents.zip` demo pack (if available) or the synthetic fixtures under `data/phase13/`. To demonstrate safe failure, use a missing-DOB identity document, a mismatched name or income above the configured service threshold.

## Verification results

Latest user-reported Docker test run (December 6, 2026):

- **114/114 backend tests passed**, zero failures, in **1.29 seconds**; two reported deprecation warnings.
- Deployment smoke test passed: health, reverse proxy, demo sign-ins and role endpoints. `AI configured: True` indicates configuration is present, not a successful live Gemini request.
- Tests cover field-based classification, aliases, income/date extraction, multi-category reuse, duplicate-evidence handling, validation, workflow guards and vault persistence.

No live AI accuracy, processing-time reduction, production security or complete browser end-to-end success is claimed from these tests. The full functional release checklist and live demo must still be completed on the final build.

### Run tests

If pytest is missing in the container, install it for the test session (or include it in a development requirements file for repeatable builds):

```powershell
docker compose exec backend python -m pip install pytest pytest-asyncio httpx
docker compose exec backend python -m pytest -v
python scripts/smoke_test.py
```

Host-side frontend build:

```powershell
cd frontend
npm ci
npm run build
cd ..
```

### Troubleshooting

```powershell
docker compose logs --tail=100 backend worker frontend
docker compose logs -f backend worker
```

If Gemini returns a model-not-found error, check the configured model and API account access. After editing `.env`, recreate the backend and worker:

```powershell
docker compose up -d --force-recreate backend worker
```

To apply source updates:

```powershell
docker compose up -d --build backend worker frontend
```

## Repository layout

```text
├── backend/
│   ├── app/ai/          # OCR, extraction, classification, verification
│   ├── app/api/routes/  # Authentication, applications, wallet, officer, admin
│   ├── app/core/       # Security and workflow guards
│   ├── app/models/     # Persistence models
│   ├── app/workers/    # Celery tasks
│   ├── scripts/        # Demo initialization and evaluation
│   └── tests/          # Backend regression tests
├── frontend/
│   ├── src/            # Portals, components, services and types
│   ├── nginx.conf
│   └── Dockerfile
├── data/phase13/       # Synthetic evaluation fixtures
├── docs/              # Historical phase and fix notes
├── scripts/           # Demo setup and smoke test
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

Older guides may describe the pre-vault workflow or older model defaults; use this README for the current demo path.

## Persistence and deployment safety

The SQLite database is located at `/app/data/jansahayak.db` in the `database_data` volume. Uploads and Redis use separate persistent volumes. Back up the database and document storage together with writers stopped. Normal `docker compose down` preserves named volumes; **never use `docker compose down -v` unless intentionally deleting data**.

For a non-demo environment, use a fresh stack, a unique JWT secret, `ENABLE_DEMO_ACCOUNTS=false`, and an administrator created with:

```powershell
docker compose exec backend python -m scripts.provision_admin
```

Disabling demo accounts does not remove previously seeded accounts. A remote deployment needs HTTPS, controlled access, appropriate secret management and a security review. Do not expose demo accounts or real citizen records through public tunnels. Exclude `.env`, database copies, uploads and secrets from version control.

## Limitations and next steps

- OCR and Gemini extraction can make errors; unsupported or conflicting values require human review.
- Field compatibility is not proof of document authenticity. No authoritative government issuer integration or universal verified identity is claimed.
- Full frontend, live provider, Celery failure recovery, cross-role authorization and end-to-end testing are required before release sign-off.
- Production use needs encryption at rest, retention controls, identity proofing, database migrations, stronger operational monitoring and independent security/privacy assessment.
- Assistant responses are catalogue-grounded; do not treat them as official government advice.

**JanSahayak AI — a hackathon release candidate designed to make government applications less repetitive and more transparent.**
