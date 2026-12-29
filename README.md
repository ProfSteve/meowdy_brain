# Meowdy Brain

A local-first, role-based, privacy-aware Personal Information Management (PIM) system integrating freeform notes, mood/cognitive state, dependency-aware task workflows, location *roles*, and optional civic plaza context.

## Quick Start — Phase 1 Web App (Python + SQLite v1)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional: seed with the commuter-student example dataset
export MEOWDY_AUTO_SEED=1
python3 app.py
```

Open `http://localhost:8080`. Your local SQLite database is created at `data/meowdybrain.db` (gitignored).

### 1-Box Quick Capture Shorthand (All Optional)

Plain prose saves directly as a `note` in your **Reflect (Inbox)** queue. You can also mix in lightweight tokens:

| Token | Example | Effect |
| --- | --- | --- |
| `task:` / `event:` / `note:` | `task: Draft outline` | Sets `item_type` explicitly |
| `#tag` or `#facet:name` | `#topic:privacy #mood:focused` | Attaches faceted tags |
| `@role` or `@role:code` | `@grocery`, `@role:quiet_study` | Adds `location_role` tag & Task Class hint |
| `~<N>m` / `~<N>h` | `~15m`, `~1.5h` | Sets `est_duration_min` (infers `task`) |
| `!<1-5>` | `!1` (high) .. `!5` (low) | Sets `priority` (infers `task`) |
| `+wf:<slug>` | `+wf:errands` | Matches an active workflow |

### Migrate an Existing v0 Database

```bash
python3 scripts/migrate_v0_to_v1.py --source data/legacy_v0.db --target data/meowdybrain.db
```

## What's in This Repository

| Area | Path | Description |
| --- | --- | --- |
| **Phase 1 App** | `app.py`, `meowdy_brain/`, `templates/`, `static/` | Flask + SQLite v1 web UI (Capture, Reflect, Act Now SIM, Tag Tree, Plans & Workflows). |
| **Migration Tool** | [`scripts/migrate_v0_to_v1.py`](scripts/migrate_v0_to_v1.py) | Copies v0 `notes`, `tags`, `note_tags`, and `moods` into the unified v1 schema. |
| **Ontology (YAML)** | [`ontology/meowdy_brain.yaml`](ontology/meowdy_brain.yaml) | Canonical 5-domain semantic model (`kb`, `tim`, `lim`, `sim`, `priv`), enumerations, object properties, and invariants. |
| **Ontology (OWL/Turtle)** | [`ontology/meowdy_brain.ttl`](ontology/meowdy_brain.ttl) | RDF/OWL/SKOS/Time/GeoSPARQL representation under `https://meowdy.org/ontology/brain#`. |
| **Unified Schema (v1)** | [`schema/unified_schema.sql`](schema/unified_schema.sql) | Production SQLite 3 DDL implementing unified `items`, TIM workflows/plans, LIM location roles & corridors, SIM mood/state snapshots, FTS5, and privacy-gated disclosure views. |
| **Example Seed Data** | [`schema/seed_example.sql`](schema/seed_example.sql) | End-to-end sample scenario (commuter student week, corridor errands, privacy-separated Home/Work, civic plaza check-in). |
| **Tests** | [`tests/test_app.py`](tests/test_app.py) | Automated `pytest` suite covering parser, API, DAG cycle check, SIM ranking, and v0→v1 migration. |
| **MkDocs Wiki** | [`mkdocs.yml`](mkdocs.yml) & [`docs/`](docs/) | Complete user guide, ontology reference, data model reference, architecture diagrams, ADRs, and research traceability. |
| **Legacy Prototype (v0)** | `index.php`, `schema.sql`, `modules/`, `api/` | Existing lightweight PHP + SQLite prototype (preserved untouched). |

## Ecosystem Context

- **`meowdy_brain`** (this repo) — Private, local-first personal knowledge, planning, and state engine.
- **`meowdy_place`** — Ephemeral (15-min TTL) civic grid chat scoped to 300m × 300m cells and Plus Codes.
- **`meowdy_catalog`** — Normalized SQLite city & feed catalog (GTFS transit, GBFS scooters, weather, zones, Census FIPS).
- **`meowdy_docs`** — Centralized platform engineering wiki.

## Build & Preview the Wiki (MkDocs Material)

```bash
pip install -r requirements-docs.txt
mkdocs serve
```

To run a strict static build check:

```bash
mkdocs build --strict
```

## Run the Legacy v0 PHP Prototype

```bash
mkdir -p data
sqlite3 data/meowdybrain.db < schema.sql
php -S localhost:8081
```
