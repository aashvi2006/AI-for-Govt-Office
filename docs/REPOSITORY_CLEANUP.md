# Repository consolidation audit

The root working tree is the canonical Phase 13 source. Comparison excluded Git metadata and generated Python bytecode. All 154 files in `p12work/` were byte-identical to their root counterparts. All 120 files in `jansahayak_p4/` had root counterparts: 99 identical and 21 different. No unique nested source files were found. The root versions were retained as the later integrated implementation. No application logic was rewritten.

## Removed or relocated
- Removed the two nested full project copies (274 files).
- Excluded root and backend `.env` files, the local SQLite database, `.git` metadata/history and Python/test caches. Keep the original archive privately if local records, credentials or Git history are needed; none of these were migrated. Configure new environment files from examples. Rotate any exposed API keys as appropriate.
- Moved phase notes and examples to `docs/phases/`, and historical fixes to `docs/fixes/`. Updated the README tree and expanded ignore rules.
- Retained separate environment examples, lockfile, Dockerfiles, compatibility Compose entry point, tests, demo/mock functionality, and synthetic Phase 13 fixtures/report. These have distinct uses. Historical AI modules and frontend assets were retained rather than risk breaking compatibility; no dead-code refactor was attempted.

## Validation
- Python compileall: passed for app, scripts and tests.
- Backend pytest with `tests/test_phase8_timeline.py` excluded: 53 passed, one warning. Full collection was blocked by the missing `python-jose` dependency in the execution environment. That test remains in the repository.
- Docker and frontend build/live AI integration were not executed. This is a source consolidation, not certification of production readiness.
- The source archive includes uncommitted Phase 13 work relative to its Git HEAD. The working files, not the older committed snapshot, were retained. The clean ZIP is intended to be extracted or imported into an existing Git checkout; it does not contain Git history.
