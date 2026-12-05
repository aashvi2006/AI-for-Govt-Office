# Upload error fix (Phases 1–6)

## Root cause
The document validator had incorrect byte-signature checks for JPEG and PNG files. The signature constants were escaped such that they did not match the actual binary bytes uploaded by browsers. This caused valid image uploads to be rejected with a signature mismatch.

## Fixes
- Corrected JPEG and PNG byte-signature validation.
- Added positive tests for PNG, JPEG and WebP signature recognition, alongside negative/mismatch tests.
- Removed the manually specified multipart Content-Type header from the frontend upload request so the browser/Axios supplies the multipart boundary.

## Validation
- Integrated backend test suite: 22 passed.
- Python compileall: passed.
- Frontend production build: could not be verified because the local dependency tree lacks `vite/client` and Node type definitions.
- Docker runtime: not tested here because Docker CLI is unavailable in this environment.

No major architecture, database, or workflow changes were made.
