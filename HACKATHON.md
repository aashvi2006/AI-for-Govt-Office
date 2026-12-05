# JanSahayak AI — hackathon release candidate

**Pitch:** Apply once, reuse with consent, check in minutes, let officers decide. This is an illustrative civic workflow, not an official government integration. Use only fictional documents. Gemini receives document text when configured; do not enter actual citizen information.

## Quick start (Docker Desktop / Docker Compose v2)

1. Extract the entire ZIP. Open a terminal at its root.
2. `python scripts/setup_demo.py` (on Windows, `py scripts/setup_demo.py` also works). This creates a random JWT secret and enables local demo accounts; existing `.env` is preserved.
3. Add your Gemini API key to `.env` for live extraction. Without it, the application reports extraction unavailable and allows manual review, not a fabricated AI result.
4. `docker compose up --build -d`
5. `docker compose ps`; `docker compose logs -f backend worker` for troubleshooting.
6. Visit http://localhost:5173. Run `python scripts/smoke_test.py` for basic role/health checks.

Local demo accounts: `citizen1@jansahayak.com` / `citizen1`; `officer1@jansahayak.com` / `officer1`; `admin@jansahayak.com` / `admin123`. Do not expose this configuration publicly.

## Demo path

1. Citizen: ask the service-catalogue assistant for requirements and select an Income Certificate application. Enter fictional details, upload fictional identity and address documents (create them using a text editor, mark clearly SYNTHETIC, and export PDF). Synthetic income documents also exist in `data/phase13/actual_documents/` for scholarship workflows.
2. Run AI pre-verification, review OCR findings, accept/edit suggestions, confirm submission. Missing mandatory documents block submission. Provider failures remain visible; officers can review manually.
3. Officer: inspect each mandatory document individually and mark it verified if appropriate. Review report evidence and issue a decision with remarks. Approvals require reviewed mandatory documents.
4. Citizen: open Document wallet; explicitly save an officer-verified document from the approved application. Start a second service with the same document type. Reuse the saved document with consent instead of reuploading. Revocation disables future reuse; previously submitted copies remain part of the application record. A new officer review is still required. This is document reuse, not a cross-government verified identity claim.
5. Admin: show service configuration, the illustrative scholarship income rule, and audit logs.

## Non-demo configuration

Use a fresh stack/data volume, set ENABLE_DEMO_ACCOUNTS=false, use a random JWT secret, and configure the intended AI provider. Provision the initial administrator with `docker compose exec backend python -m scripts.provision_admin`; then create officers and services via the admin portal. No sample services or fixed accounts are inserted on non-demo startup. Existing demo accounts are not deleted when the flag changes. The stack binds locally by default; use an authenticated HTTPS reverse proxy for remote deployment only after security review. It is not certified for real citizen data. Back up database and upload volumes together. Do not use `docker compose down -v` unless intentionally deleting all data.

## Verification and limitations

- 68 runnable backend tests passed locally (one pre-existing dependency-blocked timeline module excluded). The new tests exercise wallet model persistence, revocation, catalogue aliases and mismatched-document filtering; they do not replace authenticated endpoint tests.
- Docker executable unavailable in authoring environment; npm offline cache incomplete; Python runtime lacks python-jose/Celery/Google GenAI. Thus the production frontend build, full Docker startup, wallet API integration, Celery execution and live Gemini were not verified. Run the smoke script and the manual demo path before judging deployment readiness.
- The original measured synthetic OCR report is retained. It is not a live Gemini benchmark.
- Assistant remains catalogue/template grounded; advanced issuer verification, complete translations, stale worker recovery, and distributed metrics remain outstanding. No official eligibility or authenticity claim is made. Wallet copies are not cryptographically issued credentials; they are stored on the same private server as application documents. At-rest encryption, formal retention controls, identity proofing, rate limiting, migrations for existing deployments, and comprehensive security testing are required before real-world use.
- Docker now uses named database and upload volumes rather than the previous host bind mount. Existing data is not migrated automatically. Use a fresh synthetic demo database or arrange an explicit backup/migration.
