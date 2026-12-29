# Meowdy Brain

A local-first, role-based, privacy-aware Personal Information Management (PIM) system integrating freeform notes, mood/cognitive state, dependency-aware task workflows, location *roles*, and optional civic plaza context.

## What's in This Repository

| Area | Path | Description |
| --- | --- | --- |
| **Ontology (YAML)** | [`ontology/meowdy_brain.yaml`](ontology/meowdy_brain.yaml) | Canonical 5-domain semantic model (`kb`, `tim`, `lim`, `sim`, `priv`), enumerations, object properties, and invariants. |
| **Ontology (OWL/Turtle)** | [`ontology/meowdy_brain.ttl`](ontology/meowdy_brain.ttl) | RDF/OWL/SKOS/Time/GeoSPARQL representation under `https://meowdy.org/ontology/brain#`. |
| **Unified Schema (v1)** | [`schema/unified_schema.sql`](schema/unified_schema.sql) | Production SQLite 3 DDL implementing unified `items`, TIM workflows/plans, LIM location roles & corridors, SIM mood/state snapshots, FTS5, and privacy-gated disclosure views. |
| **Example Seed Data** | [`schema/seed_example.sql`](schema/seed_example.sql) | End-to-end sample scenario (commuter student week, corridor errands, privacy-separated Home/Work, civic plaza check-in). |
| **MkDocs Wiki** | [`mkdocs.yml`](mkdocs.yml) & [`docs/`](docs/) | Complete user guide, ontology reference, data model reference, architecture diagrams, ADRs, and research traceability. |
| **Legacy Prototype (v0)** | `index.php`, `schema.sql`, `modules/`, `api/`, `app.py` | Existing lightweight PHP + SQLite prototype (preserved untouched). |

## Ecosystem Context

- **`meowdy_brain`** (this repo) — Private, local-first personal knowledge, planning, and state engine.
- **`meowdy_place`** — Ephemeral (15-min TTL) civic grid chat scoped to 300m × 300m cells and Plus Codes.
- **`meowdy_catalog`** — Normalized SQLite city & feed catalog (GTFS transit, GBFS scooters, weather, zones, Census FIPS).
- **`meowdy_docs`** — Centralized platform engineering wiki.

## Build & Preview the Wiki (MkDocs Material)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-docs.txt
mkdocs serve
```

To run a strict static build check:

```bash
mkdocs build --strict
```

## Validate the Unified SQLite Schema (v1)

```bash
sqlite3 /tmp/meowdybrain_v1.db < schema/unified_schema.sql
sqlite3 /tmp/meowdybrain_v1.db < schema/seed_example.sql
sqlite3 /tmp/meowdybrain_v1.db "PRAGMA foreign_keys = ON; PRAGMA foreign_key_check; PRAGMA integrity_check;"
sqlite3 /tmp/meowdybrain_v1.db "SELECT * FROM v_eligible_tasks;"
```

## Run the Existing v0 Prototype

```bash
mkdir -p data
sqlite3 data/meowdybrain.db < schema.sql
php -S localhost:8081
```
