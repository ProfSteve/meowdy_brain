# Core Subsystems

Each subsystem maps cleanly to a domain in `ontology/meowdy_brain.yaml` and a subset of `schema/unified_schema.sql`.

## 1. Capture & Progressive Structuring (`kb`)

- **Responsibility:** Accept zero-friction input (single text box or quick API post) and persist it immediately as `items(item_type='note', status='inbox')`.
- **Progressive enrichment:** Users (or an opt-in local parser) can propose `item_type` promotion (`note → task` / `event`), `est_duration_min`, `task_class_id`, `due_at`, and `tags` with `confidence < 1.0` and `source = 'nlp_capture'`—never silently overwriting user intent.
- **Tag Tree service:** Maintains hierarchical `tags(facet, parent_id)` and executes strict `AND` intersection queries for the active `ContextStack`.
- **Search:** Delegates keyword lookup to `items_fts` (SQLite FTS5).

## 2. TIM Engine (`tim`)

- **Responsibility:** Manage Activity (`plans`), Action (`workflow_templates`, `workflows`, `item_dependencies`), and Operational (`items` readiness) logic.
- **Key guarantees:**
  - Enforces **DAG acyclicity (`INV-TIM-01`)** on every `ConnectTask` / `item_dependencies` insert using topological check or recursive CTE traversal before commit.
  - Instantiates `workflow_templates` + `workflow_template_steps` into concrete `workflows`, `items`, and `item_dependencies` shifted by `relative_day_offset`.
  - Computes **early/late start & finish** bounds (Dissertation Table 6-1) when scheduling weekly workflows.
  - Surfaces **`v_plan_health`** metrics on review cadence boundaries so failing plans can be revised, paused, or abandoned.

## 3. LIM Resolver (`lim`)

- **Responsibility:** Translate between `TaskClass` codes and eligible physical destinations without ever leaking private addresses into public tables.
- **Resolution path:** `items.task_class_id → task_classes → task_class_location_roles → location_roles → (places ∪ user_place_roles)`.
- **Corridor matcher:** Intersects `grid_cells_json` of the active `corridors` row with `places.grid_cell_id` (and optionally `user_place_roles.grid_cell_id` for *self-only* queries).
- **External feed adapter:** Periodically caches read-only GTFS transit, GBFS scooter/bike, and weather snapshots from **`meowdy_catalog`** into `mobility_signals` with explicit `expires_at` TTLs.

## 4. SIM Context Matcher (`sim`)

- **Responsibility:** Answer *"What should I do right now?"* by composing:
  1. `v_eligible_tasks` (TIM dependency readiness).
  2. `v_latest_state` (`available_minutes`, `current_location_role`, `active_corridor`, `mood`, `energy_level`, `focus_level`).
  3. `v_location_role_matches` (LIM feasibility).
  4. Active `ContextStack` tags (strict `AND` intersection).
- **Mood weighting:** Ranks tasks where `min_energy <= state.energy_level` and `preferred_mood` matches current mood higher, preventing high-cognitive-load tasks from crowding a `foggy` commute window.

## 5. Privacy Gatekeeper (`priv`)

- **Responsibility:** Act as the **only** outbound egress path from Meowdy Brain to external collaborators or `meowdy_place`.
- **Enforcement rules:**
  1. Look up active `disclosure_policies` for the target `circle_id` and item `privacy_domain`.
  2. Reject any payload targeting `civic_plaza` (`meowdy_place`) that exceeds `grid_cell_300m` or lacks a finite TTL (default 15 minutes).
  3. Never project `user_place_roles.private_latitude`, `private_longitude`, or `private_address` (`INV-PRIV-01`).
  4. Apply `share_activity_instead_of_location` projection by default.
  5. Record an immutable row in `disclosure_log` with `expires_at` before transmitting.
