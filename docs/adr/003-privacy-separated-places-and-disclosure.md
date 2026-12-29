# ADR-003: Privacy-Separated Places & Policy-Gated Disclosure

- **Status:** Accepted
- **Date:** 2026-12-28

## Context
`SocialNetworkLocationPrivacy.md` identifies fundamental privacy failures in social/location platforms: treating Home, Work, and Social venues equally, broadcasting exact coordinates, and assuming recipients act as selective filters (*"privacy is only as good as the least private person in your group"*). Lackey (2013) similarly recommended separating private `UserLocationClass` records from public `Locations`.

## Decision
1. Enforce hard separation between public **`places`** (`CHECK (is_public = 1)`) and private **`user_place_roles`** (carrying `sensitivity_tier` and `never_share_exact DEFAULT 1`). Declare them disjoint in OWL (`mb:UserPlaceRole owl:disjointWith mb:Place`).
2. Route all non-self outbound sharing through **`disclosure_policies`** and **`v_safe_disclosures`**, enforcing the ordered Spatial Granularity Ladder (`none < location_role < corridor < grid_cell_300m < exact_coord`).
3. Cap `civic_plaza` (`meowdy_place`) disclosures at `grid_cell_300m` with a finite TTL (default 15 minutes), and default to `share_activity_instead_of_location = 1`.
4. Log every outbound emission in **`disclosure_log`**.

## Consequences
- **Positive:** Structural defense against accidental leakage of Home/Work coordinates; auditable, revocable civic sharing aligned with `meowdy_place`.
- **Negative:** Requires resolving public and private anchors via a `UNION ALL` in `v_location_role_matches` and maintaining explicit `circles` / `disclosure_policies`.
- **Mitigation:** Ship safe default policies (`Self Full View`, `Study Group Activity`, `Plaza 15-min Check-in`).
