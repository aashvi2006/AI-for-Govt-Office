# Phase 13 — Synthetic Validation & Evaluation Framework

## Scope
Phase 13 implements the validation deliverables described in AI Development.pdf sections 16–18 and the test/measurement portions of section 22: a synthetic scenario manifest, ground-truth annotations, dependency-light evaluation utilities, and a report runner. This is not a live OCR/Gemini accuracy benchmark.

## Dataset manifest
`data/phase13/synthetic_validation_manifest.json` contains 28 scenario records: 8 clean-readable, 4 missing-field, 4 poor-quality, 4 OCR-challenge, 5 cross-document-difference, and 3 invalid/unsupported-input scenarios. Records are synthetic-only and include scenario annotations. No actual citizen documents are included.

## Evaluator
- Normalized exact field match metrics
- Missing-field detection binary metrics (TP/FP/TN/FN, precision, recall, accuracy)
- Scenario counts by category
- Explicit note preventing results from being mistaken for live provider benchmarks

## Run
From `backend`:
```bash
python scripts/evaluate_phase13.py
pytest -q tests/test_phase13_evaluation.py
```

## Guardrails / limits
This phase evaluates a synthetic manifest and evaluator utility correctness. It does not run OCR, Gemini, image/PDF quality, Celery or full end-to-end flows against the manifest. Accuracy results from these scenario annotations must not be represented as model accuracy. External-provider benchmark testing must be separate and credentials/environment permitting.
