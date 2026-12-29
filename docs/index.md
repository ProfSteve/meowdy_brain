# Meowdy Brain

**Meowdy Brain** is a local-first, privacy-preserving Personal Information Management (PIM) system that unites three things mainstream productivity apps keep separated:

1. **What you need to do** — Freeform notes, dependency-aware tasks, reusable weekly workflows, and long-horizon plans (**TIM**).
2. **Where a task can happen** — Abstract *Location Roles* (like `quiet_study` or `grocery`) and coarse travel corridors instead of brittle GPS geofences (**LIM**).
3. **What state you are in right now** — Available time, corridor, energy, focus, and mood (**SIM**), bounded by explicit **Social Trust & Privacy** rules.

> *"The highest gains in efficiency come from improved task and time context—and knowing the **roles** a location can play—rather than tracking precise GPS coordinates."*  
> — Synthesized from Lackey (2013), *Integrating Place and Time with Tasks: Supporting the Student Commuter*

---

## Architecture at a Glance

```mermaid
flowchart LR
    U["User (Web / Mobile / CLI)"] --> CAP["Capture & Progressive Structuring"]
    CAP --> KB[("Unified Local SQLite DB\n(items, tags, plans, roles, moods)")]

    KB --> TIM["TIM Engine\n(Plans, Workflows, DAG)"]
    KB --> LIM["LIM Resolver\n(TaskClass <-> LocationRole)"]
    KB --> SIM["SIM Context Matcher\n(Mood, Energy, Time, Tags)"]

    CAT["meowdy_catalog\n(GTFS / GBFS / Weather)"] -. "read-only signals" .-> LIM
    TIM --> SIM
    LIM --> SIM

    SIM --> PRIV["Privacy Gatekeeper\n(Disclosure Policies & Audit Log)"]
    PRIV -- "role / corridor / 300m cell + TTL" --> PLACE["meowdy_place\n(Ephemeral Civic Grid)"]
    PRIV --> UI["Today / Corridor View"]
```

---

## Choose Your Path

<div class="grid cards" markdown>

-   **For Users**

    Start with plain-language guides to quick capture, the Context Stack, reusable weekly workflows, and safe Plaza sharing.

    [:octicons-arrow-right-24: User Guide](user-guide/index.md)

-   **For Architects & Ontologists**

    Explore the five-domain semantic model (`kb`, `tim`, `lim`, `sim`, `priv`), formal invariants, and OWL/Turtle files.

    [:octicons-arrow-right-24: Ontology](ontology/index.md)

-   **For Database & Backend Engineers**

    Review the unified SQLite 3 schema, ER diagrams, Dissertation Table 6-1 operator mappings, and FTS5 setup.

    [:octicons-arrow-right-24: Data Model](data-model/index.md)

-   **For Contributors**

    See C4 diagrams, sequence flows, the v0 prototype audit, migration roadmap, and Architecture Decision Records.

    [:octicons-arrow-right-24: Architecture](architecture/index.md)

</div>

---

## Ecosystem Map

| Repository | Role | Privacy Boundary |
| --- | --- | --- |
| **`meowdy_brain`** | Local-first personal notes, tasks, workflows, location roles, mood state, and privacy policies. | **Private by default** (`exact_coord` stays on device). |
| **`meowdy_place`** | Ephemeral (15-min TTL) civic grid chat scoped to 300m × 300m cells and Plus Codes. | Public/ephemeral; receives at most `grid_cell_300m` activity summaries. |
| **`meowdy_catalog`** | Normalized SQLite city & feed catalog (GTFS transit, GBFS scooters, weather, zones, Census FIPS). | Read-only public civic data. |
| **`meowdy_docs`** | Centralized MkDocs Material engineering wiki across Meowdy services. | Internal engineering docs. |

---

## Core Artifacts in This Repository

- **Machine-Readable Ontology**: `ontology/meowdy_brain.yaml` (canonical YAML) and `ontology/meowdy_brain.ttl` (OWL/Turtle RDF).
- **Unified SQLite Schema**: `schema/unified_schema.sql` with sample dataset `schema/seed_example.sql`.
- **Existing v0 Prototype**: `index.php`, `schema.sql`, `modules/`, `api/`, and `app.py` (kept intact during architecture design).
