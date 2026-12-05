# Phase 10 — AI Citizen Assistant

## Integrated functionality
- Citizen-only authenticated `POST /api/assistant/chat` endpoint.
- Retrieval over active government services in the configured SQLite catalogue, including descriptions, eligibility summary, fees, processing estimates and linked document requirements.
- Simple deterministic lexical retrieval/ranking (no vector database needed at this scale).
- Optional application context is looked up only when the authenticated citizen owns the selected application; response context includes status, requested documents and officer remarks.
- Returns source records (service/application) alongside answers.
- Does not answer beyond retrieved catalogue/application facts; unmatched questions return a clear no-source response.
- Queries are audit logged without storing the query text itself.
- Citizen portal chat UI, optional application selector and sidebar navigation.

## Endpoint
`POST /api/assistant/chat`
```json
{"message":"What documents do I need for an income certificate?", "application_id": null}
```

## Guardrails
- Citizen role only; officers/admins receive 403.
- Application context is owner-filtered in the DB query; unauthorized/missing IDs do not expose details.
- Retrieval is from active catalogue services and linked requirements only.
- No eligibility decisions, predictions, or invented requirements.
- Unmatched query: explicit no supporting catalogue source message.

## Test results in this build environment
- Phase 10 tests: 5 passed.
- Selected regression suite (Phase 3, 4, 5, 9, OCR/document validation + Phase 10): 30 passed, 1 Pillow deprecation warning.
- `python -m compileall -q backend`: passed.
- Full suite: blocked at Phase 8 test collection by missing `python-jose` package (`jose`).
- Frontend build: not run; `node_modules` is not installed in this working environment.
- Docker/live E2E: not verified (Docker unavailable).

## Notes
Assistant answer generation is currently deterministic and retrieval-backed rather than a free-form LLM generation call; this reduces hallucination risk and satisfies the initial SQLite retrieval-first design. A model generation layer can be added after source-citation and grounding tests are established.
