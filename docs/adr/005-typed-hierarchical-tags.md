# ADR-005: Typed, Hierarchical Tags Preserving AND Intersection

- **Status:** Accepted
- **Date:** 2026-12-28

## Context
The v0 prototype features flat `tags(id, name, description)` with multi-tag `AND` intersection (`HAVING COUNT(DISTINCT tags.name) = ?`), while `templates/index.html` envisioned a *"Tag Tree"* for pushing tags into active context. Flat tags blur together unrelated concepts (`quiet_study` vs. `foggy` vs. `pim`), making context filtering noisy as a personal knowledge base grows.

## Decision
Extend `tags` with:

1. **`facet`** (`topic`, `location_role`, `task_class`, `mood`, `workflow`, `privacy_scope`, `civic`), with `UNIQUE (facet, name)`.
2. **`parent_id`** (nullable self-FK) to form a hierarchical Tag Tree aligned with `skos:broader`.
3. **`is_shared`** (`0`/`1`) to flag which tags are safe for community/civic contexts.
4. Retain strict **`AND` intersection** semantics (`INV-SIM-01`) when evaluating the `ContextStack`.

## Consequences
- **Positive:** One tagging mechanism supports knowledge browsing, TIM/LIM/SIM context filtering, and privacy scoping while remaining compatible with v0's mental model.
- **Negative:** Tag uniqueness moves from `name` alone to `(facet, name)`.
- **Mitigation:** Migration from v0 defaults legacy tags to `facet = 'topic'`.
