# Getting Started

You can explore Meowdy Brain today in two ways:

- **v0 Prototype (PHP + SQLite)** — Immediate lightweight note, mood, and tag filtering UI.
- **v1 Unified Data Model (SQLite)** — Inspect and query the full ontology-backed database (`items`, `plans`, `workflows`, `location_roles`, `state_snapshots`, and `disclosure_policies`).

## Option A: Run the v0 Prototype

```bash
mkdir -p data
sqlite3 data/meowdybrain.db < schema.sql
php -S localhost:8081
```

Open `http://localhost:8081` in your browser. You can:

1. **Add a note** using the text box (`modules/add_note.php`).
2. **Set your mood** (`joyful`, `focused`, `foggy`, `zesty`) via `modules/set_mood.php`.
3. **Filter notes by comma-separated tags** using `modules/tagfilter.php`.

*(Note: in v0, tags can be attached via the JSON API endpoint `api/add_note.php`.)*

```bash
curl -X POST http://localhost:8081/api/add_note.php \
  -H "Content-Type: application/json" \
  -d '{"content":"Review location role taxonomy","tags":["pim","privacy"]}'
```

## Option B: Explore the v1 Unified Schema

Load the unified schema and the example commuter-student dataset into a local SQLite database:

```bash
sqlite3 /tmp/meowdybrain_v1.db < schema/unified_schema.sql
sqlite3 /tmp/meowdybrain_v1.db < schema/seed_example.sql
```

Try a few instant queries:

```bash
# 1. What tasks are unblocked and ready right now?
sqlite3 -header -column /tmp/meowdybrain_v1.db "
  SELECT id, title, task_class_code, est_duration_min, min_energy, preferred_mood
  FROM v_eligible_tasks;
"

# 2. Where can each eligible task be performed?
sqlite3 -header -column /tmp/meowdybrain_v1.db "
  SELECT item_title, location_role_code, place_scope, place_label, suitability_score
  FROM v_location_role_matches
  ORDER BY item_id, suitability_score DESC;
"

# 3. How are my long-term plans doing?
sqlite3 -header -column /tmp/meowdybrain_v1.db "
  SELECT plan_name, completed_items, total_items, completion_rate, health_status
  FROM v_plan_health;
"
```

## Preview This Wiki Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-docs.txt
mkdocs serve
```

Then visit `http://127.0.0.1:8000` to browse and search the wiki offline.
