# Prototype Audit & Migration Roadmap

This page documents the exact state of the existing v0 prototype on `main` (commit `6420989`) and outlines a safe, incremental migration path to v1.

## Current v0 Repository Audit (`main` @ `6420989`)

Commit `6420989` cleaned up earlier rough edges in the PHP prototype—all SQL writes/reads now use PDO prepared statements, `modules/set_mood.php` opens `../data/meowdybrain.db` properly, `index.php` routes tag filtering to `modules/tagfilter.php`, and `display_errors` is no longer forced on in `modules/add_note.php`.

### Remaining Prototype Gaps

| Area | Current State on `main` | Gap / Next Action |
| --- | --- | --- |
| **Dual Backend Split** | PHP/SQLite (`index.php`, `modules/`, `api/`) coexists with an unconnected Flask stub (`app.py`, `app.wsgi`, `meowdybrain.wsgi`, `templates/index.html`). | Consolidate onto a single backend runtime (see [ADR-004](../adr/004-backend-stack-consolidation.md)). |
| **Missing Tag Entry in HTML Form** | `modules/add_note.php` saves note content only; tag assignment exists only in `api/add_note.php`. | Add tag picker/input and Tag Tree drawer to the main UI. |
| **Flat Tag Schema** | `schema.sql` has flat `tags(id, name, description)` with no `facet` or `parent_id`. | Migrate to `schema/unified_schema.sql` (`facet` + `parent_id`). |
| **No TIM / LIM / SIM / Privacy Tables** | `schema.sql` contains only `notes`, `tags`, `note_tags`, `moods`. | Adopt `unified_schema.sql` (`items`, `plans`, `workflows`, `location_roles`, `user_place_roles`, `state_snapshots`, `disclosure_policies`). |
| **Hardcoded WSGI Path** | `meowdybrain.wsgi` references `/var/www/html/meowdybrain`; `app.wsgi` imports missing `flaskapp`. | Remove legacy WSGI stubs once backend consolidation lands. |
| **No Automated Tests** | No schema/API/DAG tests yet. | Add SQLite fixture verification and pytest API tests in Phase 1. |

## Phased Migration Roadmap

```mermaid
flowchart LR
    P0["Phase 0 (Done)\nv0 Prototype + v1 Ontology,\nSchema & MkDocs Wiki"] --> P1["Phase 1\nUnified SQLite Core\n& v0 Migration Script"]
    P1 --> P2["Phase 2\nTIM/LIM/SIM Context Engine\n& Tag Tree UI"]
    P2 --> P3["Phase 3\nmeowdy_catalog Cache &\nPrivacy-Gated meowdy_place"]
```

### Phase 1 — Unified Local SQLite Core
- Provide a repeatable migration script copying v0 `notes` → `items (item_type='note')`, `tags` → `tags (facet='topic')`, `note_tags` → `item_tags`, and `moods` → `moods`.
- Replace dual PHP/Flask stubs with the chosen single runtime (ADR-004).
- Implement full CRUD for `items`, `tags` (with `parent_id` tree), `moods`, and `items_fts` search.

### Phase 2 — TIM, LIM & SIM Context Engine
- Implement DAG cycle validation (`INV-TIM-01`) on `item_dependencies`.
- Add `workflow_templates` instantiation and `v_plan_health` review card.
- Add `state_snapshots` quick-check-in UI ("Mood + Time + Role + Corridor") backed by `v_eligible_tasks` and `v_location_role_matches`.

### Phase 3 — Ecosystem & Civic Plaza Integration
- Sync read-only GTFS/GBFS/Weather snapshots from `meowdy_catalog` into `mobility_signals`.
- Build the Privacy Gatekeeper UI showing active `disclosure_policies`, a live preview of `v_safe_disclosures`, and `disclosure_log` revocation.
- Connect opt-in 15-minute `grid_cell_300m` activity pings to `meowdy_place`.
