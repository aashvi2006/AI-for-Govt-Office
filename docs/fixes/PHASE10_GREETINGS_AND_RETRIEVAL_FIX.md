# Phase 10 assistant behaviour and retrieval fix

## Problem
A short greeting (for example `Hi`) was being answered with the service-catalogue no-match fallback. The screenshot indicates that the running application was not applying the greeting branch present in the inspected Phase 10 source, likely because a stale container/image or mismatched API/frontend deployment was running. This fix also strengthens assistant intent handling and the fallback UX.

## Changes
- Expanded greeting recognition (punctuation, variants, `hey there`, `hiii`, `Namaste`) and thanks/help responses.
- Added a catalogue listing intent, with an explicit empty-catalogue response.
- Improved lexical ranking to include requirement titles/descriptions/document types and service-name/code weighting.
- Added a cautious no-match response with concrete suggested query and administrator configuration guidance.
- Added regression tests for greetings, service listing, empty catalogue, requirement matching and no-match guidance.

## Tests
- Phase 10 assistant tests: 13 passed.
- Selected regression tests (assistant, document validation, OCR quality, Phase 3, Phase 4, Phase 5, Phase 9): 38 passed, 1 Pillow deprecation warning.
- Python compileall: passed.
- Docker/browser E2E: not verified in this environment.

## Local rebuild to ensure this code is actually running
From the project root:

```bash
docker compose down
# Optional, only if stale images persist:
docker compose build --no-cache backend frontend
docker compose up --force-recreate
```

If Compose doesn't have a `frontend` build service (it may instead use an image or proxy), run `docker compose build --no-cache backend` and `docker compose up --force-recreate`. Then hard refresh the browser (Ctrl+Shift+R). Inspect Network for POST `/api/assistant/chat`; `Hi` should return the greeting with empty sources, not a catalogue fallback. Verify that the request is being sent to the current backend.
