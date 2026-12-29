# Ontology

The **Meowdy Brain Ontology** (`https://meowdy.org/ontology/brain#`, prefix `mb:`) defines the shared conceptual vocabulary connecting freeform note capture, personal task/workflow planning, role-based location awareness, cognitive/emotional state, and privacy-bounded social disclosure.

## Machine-Readable Artifacts

- **Canonical YAML Ontology**: [`ontology/meowdy_brain.yaml`](https://github.com/ProfSteve/meowdy_brain/blob/main/ontology/meowdy_brain.yaml) — Human- and tool-friendly specification of all domains, enumerations, classes, attributes, object properties, and invariants.
- **OWL / Turtle RDF Ontology**: [`ontology/meowdy_brain.ttl`](https://github.com/ProfSteve/meowdy_brain/blob/main/ontology/meowdy_brain.ttl) — Semantic Web representation aligned with standard W3C vocabularies.

## Five Core Domains

```mermaid
flowchart TB
    subgraph KB["1. Knowledge & Context (kb)"]
        Item["Item (Note / Task / Event)"]
        Tag["Tag (Faceted Tree)"]
        CS["ContextStack"]
    end

    subgraph TIM["2. Task Information Mgmt (tim)"]
        Plan["Plan"]
        WT["WorkflowTemplate"]
        WI["WorkflowInstance"]
        Dep["TaskDependency (DAG)"]
    end

    subgraph LIM["3. Location Information Mgmt (lim)"]
        TC["TaskClass"]
        LR["LocationRole"]
        P["Place (Public Only)"]
        UPR["UserPlaceRole (Private)"]
        COR["Corridor"]
        MS["MobilitySignal"]
    end

    subgraph SIM["4. State Information Mgmt (sim)"]
        Mood["MoodEntry"]
        SS["StateSnapshot"]
        EE["EligibilityEvaluation"]
    end

    subgraph PRIV["5. Social Trust & Privacy (priv)"]
        Contact["Contact"]
        Circle["Circle"]
        DP["DisclosurePolicy"]
        DE["DisclosureEvent"]
    end

    Item --> Tag
    CS --> Tag
    Plan --> WI
    WT --> WI
    WI --> Item
    Item --> Dep
    Item --> TC
    TC --> LR
    LR --> P
    LR --> UPR
    COR --> P
    COR --> UPR
    SS --> Mood
    SS --> LR
    SS --> COR
    EE --> SS
    EE --> Item
    Contact --> Circle
    DP --> Circle
    DE --> DP
    DE --> Item
    MS -. "feeds" .-> COR
```

## External Vocabulary Alignment

| Standard Vocabulary | Prefix | Alignment in Meowdy Brain |
| --- | --- | --- |
| **OWL 2** | `owl:` | Classes, disjointness (`mb:UserPlaceRole owl:disjointWith mb:Place`), inverse properties, enumerations (`owl:oneOf`). |
| **SKOS** | `skos:` | `mb:Tag` subclasses `skos:Concept`; `mb:broaderTag` sub-properties `skos:broader`. |
| **W3C Time** | `time:` | `mb:Event` subclasses `time:ProperInterval`; `mb:TimeConstraint` subclasses `time:TemporalEntity`. |
| **GeoSPARQL** | `geo:` | `mb:Place` subclasses `geo:Feature` for public/civic locations. |
| **PROV-O** | `prov:` | `mb:Item` subclasses `prov:Entity`; `mb:DisclosureEvent` subclasses `prov:Activity` for auditability. |
| **FOAF** | `foaf:` | `mb:Contact` subclasses `foaf:Person`; `mb:Circle` subclasses `foaf:Group`. |

## Pages in This Section

- [Core Concepts](core-concepts.md) — Formal class summary, object properties, cardinalities, and system invariants.
- [Location Roles & Privacy](location-roles-and-privacy.md) — Deep dive into `TaskClass ↔ LocationRole ↔ Place`, Public/Private separation, and the Spatial Granularity Ladder.
