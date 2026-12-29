# Views & Processing Operators

This page maps the processing operators defined in **Lackey (2013), Chapter 6, Table 6-1** to the SQL views and application operations in Meowdy Brain v1.

## Dissertation Operator Mapping

| Planning Phase | Dissertation Operator | Category | v1 SQL View / Operation |
| --- | --- | --- | --- |
| **Operational** | `FindAvailableTasks` | Task | `v_eligible_tasks` |
| **Operational / Action** | `QueryLocation` | Place | `v_location_role_matches` |
| **Operational** | `FindUserAppointments` | Time | Query `items WHERE item_type = 'event' AND sched_start_at IS NOT NULL` |
| **Operational** | `AddNewTask` / `ModifyTask` / `RemoveTask` | Task | `INSERT` / `UPDATE` / `DELETE` on `items` |
| **Operational** | `AddNewAppointment` / `ModifyAppointment` / `RemoveAppointment` | Time | `INSERT` / `UPDATE` / `DELETE` on `items` (`item_type = 'event'`) |
| **Action** | `ConnectTask` / `DisconnectTask` | Workflow | `INSERT` / `DELETE` on `item_dependencies` (with cycle check) |
| **Action** | `CreateWorkflow` / `FindUserWorkflow` | Workflow | Instantiate `workflow_templates` → `workflows` + `items` |
| **Action** | `TaskEarlyStart` / `LateStart` / `EarlyFinish` / `LateFinish` | Workflow | Application-layer topological pass over `item_dependencies` + `est_duration_min` |
| **Activity** | `AddLocation` / `ModifyLocation` / `RemoveLocation` | Place | `places` (public only) or `user_place_roles` (private) |
| **Activity** | *(New in v1)* Plan Evaluation | Plan | `v_plan_health` |
| **Operational (SIM)** | *(New in v1)* Current State | State | `v_latest_state` |
| **Boundary (PRIV)** | *(New in v1)* Safe Disclosure Gate | Privacy | `v_safe_disclosures` + `disclosure_log` |
| **Compatibility** | *(v0 Legacy)* Notes feed | KB | `v_legacy_notes` |

## View Reference & Example Queries

### `v_eligible_tasks`
Returns tasks in `('inbox', 'active', 'scheduled')` that have **no incomplete `finish_to_start` predecessors**.

```sql
-- Fit tasks to my current state snapshot (energy, available time)
SELECT e.id, e.title, e.task_class_code, e.est_duration_min, e.preferred_mood
FROM v_eligible_tasks e
CROSS JOIN v_latest_state s
WHERE (e.est_duration_min IS NULL OR e.est_duration_min <= s.available_minutes)
  AND (e.min_energy IS NULL OR s.energy_level IS NULL OR e.min_energy <= s.energy_level)
ORDER BY e.priority ASC, e.due_at ASC;
```

### `v_location_role_matches`
Resolves eligible tasks across `task_classes → task_class_location_roles → location_roles` to both public `places` (`place_scope = 'public_place'`) and private `user_place_roles` (`place_scope = 'private_user_place'`).

```sql
-- Find eligible errands along the active evening corridor
SELECT DISTINCT m.item_title, m.place_label, m.grid_cell_id, m.suitability_score
FROM v_location_role_matches m
JOIN corridors c ON c.id = 1
WHERE m.place_scope = 'public_place'
  AND c.grid_cells_json LIKE '%' || m.grid_cell_id || '%';
```

### `v_plan_health`
Aggregates `completed_items / total_items` across all workflows belonging to each plan and classifies health as `on_track`, `at_risk`, or `review_needed`.

### `v_latest_state`
Returns the single most recent `state_snapshots` row joined with its `moods` record, active `location_roles`, and `corridors`.

### `v_safe_disclosures`
Joins non-private items (or `self` circle) with enabled `disclosure_policies` and `circles`:

- **Never selects** `private_latitude`, `private_longitude`, or `private_address`.
- Automatically downgrades `exact_coord` to `location_role` when `share_activity_instead_of_location = 1`.
- Automatically caps `civic_plaza` (`meowdy_place`) disclosures at `grid_cell_300m`.
- Omits `grid_cell_id` on private anchors unless `never_share_exact = 0`.

### Full-Text Search (`items_fts`)

```sql
SELECT i.id, i.item_type, i.title, snippet(items_fts, 1, '[', ']', '...', 12) AS match_snippet
FROM items_fts
JOIN items i ON i.id = items_fts.rowid
WHERE items_fts MATCH 'privacy OR location'
ORDER BY rank;
```
