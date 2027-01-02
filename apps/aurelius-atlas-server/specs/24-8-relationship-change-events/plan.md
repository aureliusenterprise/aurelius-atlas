# Plan: 24.8 Relationship change events

## Implementation

1. Pass relationship changes through the existing entity-update notification. Record one full-entity audit
   entry per affected entity and one SSE publication containing both entity GUIDs.
2. Notify relationship create, update, soft delete and hard delete after their committed writes. Entity
   deletion records relationship removals for surviving ends without changing existing entity events.
3. Reload a visible details entity when its GUID or a current relationship-end GUID is affected. Re-seed its
   sections so counts and related cards use the refreshed view.
4. Update the increment ledger, Java map and deviations in the same change.

## Verification

Run focused relationship, event, details and related-section tests, then the server and webapp unit suites.
