# ADR-002: Role-Based Location Indirection (`TaskClass ↔ LocationRole`)

- **Status:** Accepted
- **Date:** 2026-12-28

## Context
Most location-aware PIM tools bind tasks directly to GPS geofences or street addresses (e.g., *"Remind me at 42.6567, -73.7640"*). Lackey (2013) demonstrated that task/time context and abstract **location roles** outperform exact GPS precision for task completion—while also allowing recurring workflows to be reused and shared without exposing personal addresses.

## Decision
Never store `latitude`/`longitude` or `address` on `items`. Resolve task locations exclusively through:

```text
items.task_class_id -> task_classes -> task_class_location_roles -> location_roles -> places | user_place_roles
```

## Consequences
- **Positive:** Errands automatically match any eligible venue along the user's active `corridors`; `workflow_templates` stay completely place-agnostic and shareable; privacy exposure drops dramatically.
- **Negative:** Slightly more relational indirection (2 join tables) and an upfront catalog of sensible default `task_classes` / `location_roles`.
- **Mitigation:** Pre-seed common roles (`quiet_study`, `grocery`, `transit_corridor`, `civic_plaza`, `home`, `work`) and encapsulate joins in `v_location_role_matches`.
