# ADR-001: Unified `items` Table & Local-First SQLite Storage

- **Status:** Accepted
- **Date:** 2026-12-28

## Context
The v0 prototype stores only `notes`, while Lackey (2013) consolidated scheduled appointments and unscheduled tasks into a single `Tasks` table. Keeping separate tables for `notes`, `tasks`, and `events` forces awkward cross-table joins for tagging, FTS search, dependency graphs, and privacy disclosure—and makes promoting a captured thought into a task friction-heavy.

## Decision
1. Store `note`, `task`, and `event` records in a single unified **`items`** table differentiated by `item_type` (`note`, `task`, `event`), with nullable scheduling, duration, workflow, and SIM hint columns.
2. Keep **SQLite 3** (WAL mode + `PRAGMA foreign_keys = ON` + FTS5) as the canonical local-first store.
3. Preserve backward compatibility with v0 `schema.sql` via `v_legacy_notes`.

## Consequences
- **Positive:** One tagging table (`item_tags`), one FTS5 index (`items_fts`), one dependency graph (`item_dependencies`), and seamless progressive structuring (`note → task → event`). Zero cloud requirement.
- **Negative:** Some columns (e.g., `sched_start_at`) are null on notes; enforced invariants rely on `CHECK` constraints plus application-level validation.
- **Mitigation:** Clear views (`v_eligible_tasks`, `v_legacy_notes`) hide irrelevant nullable fields per consumer.
