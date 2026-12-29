# Location Roles & Privacy Ontology

This page explains the two signature innovations uniting the dissertation (Lackey 2013) and the privacy notes (`SocialNetworkLocationPrivacy.md`):

1. **Role-based location indirection** (`TaskClass ↔ LocationRole ↔ Place | UserPlaceRole`).
2. **Policy-gated spatial granularity** separating personal permanence tiers from civic collaboration.

## Why Not Attach GPS Coordinates to Tasks?

Hardcoding `"Buy milk at Lat 42.6567, Lon -73.7640"` fails in three ways:

- **Brittle reuse** — If you're on a different bus corridor today, another grocery store works just as well.
- **No workflow portability** — You cannot share a `Weekly Course Module` workflow template with a classmate if it embeds your private address.
- **Unnecessary surveillance** — The dissertation found that precise GPS accuracy yields sharply diminishing returns for task completion compared to knowing **location roles** and **time corridors**.

```mermaid
flowchart LR
    Task["Item: Buy milk & oats"] --> TC["TaskClass: grocery"]
    TC -- "suitability: 5" --> LR["LocationRole: grocery"]
    LR --> PUB["Place: Lark St Corner Market\n(is_public = 1, 300m grid)"]
    TC2["Item: Read Ch. 4"] --> TC_R["TaskClass: reading"]
    TC_R -- "suitability: 5" --> LR_Q["LocationRole: quiet_study"]
    TC_R -- "suitability: 4" --> LR_H["LocationRole: home"]
    LR_Q --> LIB["Place: Campus Library\n(is_public = 1)"]
    LR_H --> PRIV["UserPlaceRole: Home Apartment\n(never_share_exact = 1)"]
```

## Public vs. Private Disjointness (`mb:Place` vs. `mb:UserPlaceRole`)

In OWL, `mb:UserPlaceRole` is explicitly declared **`owl:disjointWith mb:Place`**:

- **`mb:Place`** — Public, civic, shareable locations (libraries, classrooms, markets, plazas). Aligned with `meowdy_place` 300m grid cells, Open Location Code (Plus Code), and optional Census TLIDs.
- **`mb:UserPlaceRole`** — Strictly private bindings unique to the user (`home`, `work`). May optionally reference a shared public building (`referencesSharedBuilding` → `place_id`), e.g., knowing your office sits inside the public Campus Library building without ever tagging the building itself as *"Stephen's private office."*

## Privacy Domain Taxonomy

Directly grounded in `SocialNetworkLocationPrivacy.md`, every `mb:Item` and `mb:DisclosurePolicy` is classified under one of four privacy domains:

| Domain | Scope & Examples |
| --- | --- |
| `physical` | Search/seizure, medical, bodily presence |
| `location` | Current position, Home, Work, Social venues, travel corridors |
| `informational` | Financial, academic standing, notes, social relationships |
| `organizational` | Internal deliberations, institutional policies, unintended org exposure |

## Social Graph & Trust Dimensions

Unlike early flat friend lists, Meowdy Brain models social ties explicitly so disclosure policies reflect real human trust:

- **Symmetry** (`symmetric`, `asymmetric_following`, `asymmetric_follower`) — Recognizes that a reciprocal follow ≠ a real symmetric friendship.
- **Tie duration** (`ephemeral`, `short_term`, `long_term`) — Distinguishes a 15-minute `meowdy_place` encounter from a multi-year study partner.
- **Prior knowledge** (`none`, `minimal`, `established`) — Governs whether context like `work` or `corridor` is appropriate to expose.
- **Multi-membership Circles** — A contact can belong to multiple Circles (e.g., *Study Group* and *Civic Plaza*); disclosure must satisfy the narrowest applicable policy for the target channel.

## Spatial Granularity Ladder

| Rank | Code | Example Emitted Value | Typical Audience |
| --- | --- | --- | --- |
| `0` | `none` | *(omitted — intent/activity only)* | Any non-self |
| `1` | `location_role` | `quiet_study` | Peer / Trusted |
| `2` | `corridor` | `Campus to Home (Evening)` | Trusted (`symmetric`) |
| `3` | `grid_cell_300m` | `albany_r08_c33` | Civic Plaza (`meowdy_place`, 15m TTL) |
| `4` | `exact_coord` | `42.6601, -73.7812` | **`self` only** (blocked externally) |
