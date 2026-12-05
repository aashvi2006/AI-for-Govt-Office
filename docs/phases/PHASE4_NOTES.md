# JanSahayak AI — Phase 4: Deterministic Verification

Integrated additively with Phases 1–3.

## What was added
- `backend/app/ai/deterministic_verification.py`: canonical field mapping, normalization and cross-source comparisons.
- Compares application-form values against extracted document values and compares values across distinct documents.
- Name, DOB, address, ID/document number, PAN/Aadhaar identifiers, income and banking field aliases are recognized when present.
- Extraction confidence below 0.65 is excluded from comparisons to reduce low-confidence OCR noise.
- Mismatches produce explainable `consistency_check` WARNING findings and structured evidence. They are not automatic rejection or fraud determinations.
- Consistency score is calculated from assessed comparisons (100 when no comparisons are available); details include comparison counts and confidence threshold.
- Verification route persists structured finding evidence and includes consistency details in the report.
- No database migration/new columns required.

## Safety and limitations
- Deterministic comparisons are advisory; officers must review mismatches.
- Normalized exact comparison is used. Name similarity is provided as context only, not used to auto-accept a mismatch.
- This phase does not implement official eligibility decisions, authenticity verification against issuing authorities, or advanced fuzzy matching.

## Tests
Run from `backend`:
`PYTHONPATH=. python -m pytest -q tests`
`PYTHONPATH=. python -m compileall -q app tests`
