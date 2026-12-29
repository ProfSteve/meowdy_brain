# ADR-004: Consolidating the Dual PHP/Flask Backend onto Python

- **Status:** Proposed
- **Date:** 2026-12-28

## Context
The current v0 repository contains both a working PHP + SQLite prototype (`index.php`, `modules/`, `api/`) and an unfinished Flask stub (`app.py`, `app.wsgi`, `meowdybrain.wsgi`, `templates/index.html`). Maintaining two parallel web runtimes slows feature development and fragments database access logic.

## Decision (Proposed)
Consolidate Phase 1+ application development onto a **single Python service** (FastAPI or Flask) using `sqlite3` / SQLAlchemy Core against `schema/unified_schema.sql`, retiring the unused WSGI stubs once Phase 1 parity with v0 is reached. Keep existing PHP files untouched on `main` until that cutover.

*(Alternative considered: PHP 8 + SQLite to match `meowdy_place` and `meowdy_job_site`. Python is favored for `meowdy_brain` because of richer DAG/scheduling algorithms, optional NLP progressive structuring, direct RDF/OWL/YAML tooling, and alignment with MkDocs.)*

## Consequences
- **Positive:** One runtime, one test suite (`pytest`), clean support for topological DAG checks, YAML/RDF ontology checks, and optional local NLP structuring.
- **Negative:** Differs from the PHP runtime used in `meowdy_place` (mitigated by clean JSON/REST interoperability at the `meowdy_place` boundary).
