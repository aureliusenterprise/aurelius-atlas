# 16.10a Design decisions

## DD-1090 — The door names the stored source type and relation GUID lists, under `related.`

- **Status:** proposed
- **Date:** 2026-12-31
- **Relates to:** RLF-01, RLF-02

The search documents already hold the fields the legacy facets counted: `sourcetype` and the
`derived<relation>guid` lists, all mapped as keywords (ASD-02). So the door adds names for them to its
field table (AVR-03) and reads the stored fields. No mapping changes and no index round is needed.

The relation names carry a `related.` prefix, as the quality sub-fields carry `quality.`. The prefix keeps
them apart from the registry's own attribute names, such as a type's `system` or `dataset` attribute, and
tells a reader of the request that the value is a related entity's GUID, not a text.

**Alternatives.**

- The legacy field names (`deriveddataentity`). They name the storage, not the meaning, and would let a
  client filter by name, which DD-1091 rules out.
- Facets over the data attribute and field relations as well. The legacy sidebar never asked for them, and a
  search for a field lists the field itself.

## DD-1091 — A relation entry is one related entity: counted by GUID, named from the documents

- **Status:** proposed
- **Date:** 2026-12-31
- **Relates to:** RLF-03, RLF-04; recorded as DV-223 by 16.10b

The legacy facets counted the relation names. Two systems both named `Kafka Broker` merged into one entry
with the sum of their counts, and a tick filtered by the name, so it matched both.

The door counts the GUID list instead. Each `terms` bucket on `derived<relation>guid` gets a `top_hits`
sub-aggregation of size 1 that reads the bucket's first document's name and GUID lists. The two lists are
parallel, in stored order (AVS-02), so the name sits at the GUID's position. The door then orders the
answered entries by count, then name, then GUID (RLF-03). Elasticsearch already cut the list by count, with
ties broken by GUID, so only the order within the answered list changes.

**Alternatives.**

- Count the names, as the legacy did. It is simpler, but it merges same-named entities, and a filter by name
  matches more than the person ticked.
- A second request that reads each related entity's own document for its name. It costs one more request per
  search, and the row would then show a name the results' own breadcrumbs and relations may not yet show.
- A `composite` aggregation of GUID and name, as `typeAlias` pairs type and alias (VSR-11). The two lists are
  arrays: a composite of two arrays pairs every GUID with every name of the same document, not each GUID
  with its own name.

## DD-1092 — The facet entry gains an optional `guid`; every other entry stays as it was

- **Status:** proposed
- **Date:** 2026-12-31
- **Relates to:** RLF-03, RLF-07

A relation entry needs the GUID to filter by and the name to show. The door adds an optional `guid` to the
facet entry, as 7.63 added `typeName` to the alias entries (VSR-11). Entries of every other facet keep
`{value, count}`, so no client that reads them changes.

**Alternatives.**

- `value` holding the GUID and a separate name map in the answer. The sidebar would then join two parts of
  the answer to show one row.
