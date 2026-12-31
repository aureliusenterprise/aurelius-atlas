# 16.10b Design decisions

## DD-1093 — The sidebar keeps the legacy sections and drops the read-only ones

- **Status:** proposed
- **Date:** 2026-12-31
- **Relates to:** RFS-01, RFS-02; amends VSR-06 (16.5a) and SDX-12 (7.63)

The legacy sidebar had Source, Type and a section per related type, all selectable. The current sidebar has
Type and three read-only sections: State, Owner and Service Type, which came from Apache Atlas's quick
search (7.4b) and were kept when the screen moved to the search door (16.5a).

The read-only sections are dropped. State counts only active entities, because the door holds no other
(AVR-14). Owner counts Atlas's `owner` attribute, while the catalogue names its people as owners and
stewards, which the People section lists. Service Type is an Atlas notion the
catalogue's users do not use. None of them can be ticked. The legacy sections answer the question a person
has after a search: where do these matches belong.

The Type section stays as 7.60 and 7.63 made it, the creatable types with their aliases, not the legacy's
`supertypenames` list, which also listed Atlas's base types.

**Alternatives.**

- Keep the read-only sections below the new ones. Eight sections are already a long column, and the three
  answer no question a tick can act on.

## DD-1094 — One `all` of per-section legs: widen within a section, narrow across

- **Status:** proposed
- **Date:** 2026-12-31
- **Relates to:** RFS-06

The request's filter becomes an `all` with one leg per section that has a tick. A section's leg is the field
with the list of its ticked values, which matches any of them (AVR-03): `{sourceType: [...]}` or
`{"related.system": [guid, ...]}`. The Type section's leg is today's `any` of type, supertype and alias legs
(VSR-04, SDX-14). A request with ticks in only one section sends that leg alone, so today's type-only request
is unchanged.

This is the legacy App Search behaviour: its filters were an `all` of fields, each with the ticked values of
its facet.

**Alternatives.**

- Narrow within a section too (`all` of the ticked values). Ticking two systems would then answer only the
  entities related to both, almost always nothing, and the legacy widened.

## DD-1095 — The seen-row rule generalises from Type to every section

- **Status:** proposed
- **Date:** 2026-12-31
- **Relates to:** RFS-07, RFS-08

The store keeps the rows it has shown for the current query, per section, as it does for Type (DD-426). A
narrowed answer updates the counts it carries and leaves the other rows with their last count. A relation
row is keyed by its GUID, so two same-named rows stay apart (RFS-04). The rows reset when the query changes.

A relation section with no rows is hidden, as the legacy dropped empty facets. Source and Type keep SDX-11's
empty body, because a person expects those two on every search.

**Alternatives.**

- Show every relation section, empty ones with SDX-11's body. Six empty titles under a search for a domain
  name crowd out the sections that have rows.
