# Phase 3: Structured AI Extraction

## Added files
- `backend/app/ai/extraction_schemas.py`: typed extraction response contracts and document-type field allowlists.
- `backend/app/ai/extraction_v2.py`: guarded Gemini extraction, JSON/Pydantic validation, literal-evidence checks, normalization, prompt versioning, and safe failure states.
- `backend/tests/test_phase3_extraction.py`: tests for allowlists, normalization, evidence validation, and API-key absence.

## Integration
- `backend/app/ai/pipeline.py` now integrates Phase 2 OCR (`ocr_v2`) and Phase 3 extraction (`extraction_v2`).
- `backend/app/api/routes/verification.py` now includes OCR page results, quality flags, field details/evidence, extraction status and prompt version in report output and stores the supplied literal evidence as the ExtractedField source text.

## Safety semantics
- OCR/document text is treated as untrusted prompt input.
- Extraction does not make eligibility or authenticity decisions.
- Evidence is accepted only if the quote is a literal substring of OCR text.
- Values without validated literal evidence are not given a confidence value.
- API key missing, empty OCR, invalid response, or AI failure returns an explicit manual-review state.

## Validation
- `python -m pytest -q tests`: 10 passed.
- `python -m compileall -q app tests`: passed.
- App import smoke test could not complete because this execution environment does not have `python-jose` installed. Install backend requirements and rerun before local deployment.
