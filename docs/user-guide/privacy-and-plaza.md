# Privacy & Civic Plaza

Meowdy Brain is **private by default**. Your notes, moods, schedules, and personal addresses live in your local SQLite database. Sharing—whether with a study group or the public **Meowdy Place** civic grid—is always explicit, scoped, and audited.

## Why Privacy Needs First-Class Design

Two core lessons from social-network privacy research shape every sharing feature in Meowdy Brain:

1. **Privacy is only as good as the least private person in your group.** Once an item leaves your device into a group channel, assume recipients aren't selective filters.
2. **You don't need exact GPS to coordinate.** Revealing *what role or activity* you're doing (`quiet_study`, `grocery`) along a coarse corridor unlocks collaboration without exposing where you live or sleep.

## Location Sensitivity Tiers

Meowdy Brain isolates your personal anchors (`user_place_roles`) from public venues (`places`) and tags every personal anchor with a sensitivity tier:

| Tier | Permanence | Exposure | Example | Default Sharing Rule |
| --- | --- | --- | --- | --- |
| `home_private_permanent` | Permanent | Private | Home apartment | **Never** share exact coordinates or street address. |
| `work_semi_public_semi_permanent` | Semi-permanent | Semi-public | Campus office / studio | Coarse role or schedule window to trusted circles only. |
| `social_public_temporary` | Temporary | Public | Library, park, café | Safe at role or 300m grid level when opted in. |
| `current_ephemeral` | Ephemeral | Context-dependent | Live trip / corridor | Explicit opt-in + short TTL (e.g., 15 minutes). |

## The Spatial Granularity Ladder

When sharing is requested, your **Disclosure Policy** caps how precise the emitted location can be:

```text
0: none            -> "Studying" (no location at all)
1: location_role   -> "At a quiet study space"
2: corridor        -> "Heading from campus to downtown"
3: grid_cell_300m  -> "In 300m civic cell albany_r08_c33" (meowdy_place)
4: exact_coord     -> Self-only by default (blocked for external shares)
```

## Circles, Not One Giant "Friends" List

Like real life, trust varies by relationship:

- **Self Only** — Full precision on your own device.
- **Study Group** (`trusted`, `symmetric`) — Can see `location_role` or `corridor` activity with a 2-hour TTL.
- **Civic Plaza** (`civic_plaza`, ephemeral) — Posts optional activity pings to **`meowdy_place`** capped at `grid_cell_300m` with a **15-minute TTL**.

Every outbound share passes through `v_safe_disclosures` and is recorded in **`disclosure_log`**, so you can always see what left your device, which policy allowed it, when it expires, and revoke it if needed.

!!! warning "Non-selective resharing"
    Even when a policy sets `allow_reshare = 0`, technical systems cannot stop another human from screenshotting or repeating what they see. Treat any non-self Circle disclosure as potentially quotable, and prefer **activity over coordinates**.
