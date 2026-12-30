# System Architecture

Meowdy Brain is designed as a **local-first, modular monolith** backed by SQLite 3. Every personal note, mood, plan, and private address stays on the user's machine; external systems are accessed strictly through read-only civic feeds or a policy-gated outbound disclosure lens.

## Architectural Principles

1. **Local-first & single-file ownership** — One SQLite database (`meowdybrain.db`) holds the complete personal brain with zero mandatory cloud dependency.
2. **Low-friction capture, progressive structure** — The front door accepts raw text; TIM/LIM/SIM facets are added incrementally or suggested optionally.
3. **Indirection over hardcoding** — Tasks resolve through `TaskClass → LocationRole`, never raw GPS coordinates.
4. **Coarse corridors over live tracking** — Planning relies on time-bounded 300m grid corridors rather than continuous GPS telemetry.
5. **Privacy enforced at the boundary** — All non-self egress runs through the Privacy Gatekeeper (`v_safe_disclosures` + `disclosure_log`) and defaults to activity-over-location.

## C4 Level 1: System Context

```mermaid
flowchart TB
    User["Personal User\n(Student / Commuter / Creator)"]
    Brain["Meowdy Brain\n(Local-First PIM & Context Engine)"]
    Catalog["meowdy_catalog\n(GTFS, GBFS, Weather, Zones)"]
    Place["meowdy_place\n(300m Ephemeral Civic Grid Chat)"]
    Cal["External Calendar\n(ICS / CalDAV - Optional)"]
    NLP["Optional Local / API NLP\n(Structuring Suggestions Only)"]

    User <-->|"capture, filter, plan, review"| Brain
    Catalog -.->|"read-only mobility signals"| Brain
    Cal -.->|"two-way scheduled anchors"| Brain
    Brain <-.->|"opt-in task/tag suggestions"| NLP
    Brain -- "activity + role / 300m cell + 15m TTL" --> Place
```

## C4 Level 2: Container Architecture

```mermaid
flowchart TB
    subgraph Client["Presentation Layer"]
        UI["Responsive Web UI / PWA\n(Today, Context Stack, Tag Tree, Corridor, Privacy Log)"]
    end

    subgraph App["Application Core (Recommended: Single Python Service)"]
        API["REST / HTML API Layer\n(FastAPI or Flask)"]
        CAP["Capture & Progressive Structuring"]
        TIM["TIM Engine\n(DAG Cycle Check, Workflows, Plan Health)"]
        LIM["LIM Resolver\n(Roles, Corridors, Mobility Cache)"]
        SIM["SIM Context Matcher\n(Mood, Energy, Time Budget, Tag AND)"]
        PRIV["Privacy Gatekeeper\n(Disclosure Policies & Audit Log)"]
    end

    DB[("SQLite 3 (WAL + FTS5)\nschema/unified_schema.sql")]

    UI <--> API
    API --> CAP
    API --> TIM
    API --> LIM
    API --> SIM
    API --> PRIV
    CAP --> DB
    TIM --> DB
    LIM --> DB
    SIM --> DB
    PRIV --> DB
```

!!! note "Why consolidate on one backend?"
    The v0 repo currently holds both a PHP/SQLite app (`index.php`, `modules/`, `api/`) and an unconnected Flask stub (`app.py`, `templates/index.html`). See [ADR-004: Backend Stack Consolidation](../adr/004-backend-stack-consolidation.md) and [Prototype Audit & Migration](prototype-migration.md).

## Pages in This Section

- [Core Subsystems](subsystems.md) — Responsibilities and contracts for each module.
- [Processing Lifecycle](processing-lifecycle.md) — Sequence diagrams for key end-to-end flows.
- [Prototype Audit & Migration](prototype-migration.md) — Accurate audit of v0 `main` (`6420989`) and phased roadmap.
- [Meowdy Workbench Compatibility](workbench-compatibility.md) — Requirements and `workbench.example.json` for running the app and docs via `mwb`.
