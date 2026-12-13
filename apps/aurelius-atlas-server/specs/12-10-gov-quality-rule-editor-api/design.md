# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) apply: an
accepted entry is never edited except its status line, and a changed decision
is a new entry that supersedes the old one.

## Entries

### DD-1020. The governance vocabulary rides its own pair of routes, not a flag on the dataset pair

- **Status:** Proposed
- **Increment:** 12.10
- **Date:** 2026-12-10

**Decision.** The governance vocabulary and its validate call get their own two
routes — `GET /api/aurelius/v1/quality/gov/kinds` and
`POST /api/aurelius/v1/quality/gov/rules/validate` — on the existing `QUALITY`
router, beside 12.5's dataset pair. The dataset pair is unchanged. The gov
kinds answer renders `GOV_KINDS` (12.6) at request time, the same render shape
`KINDS` uses (name, dimension, required, optional, reason), and carries no
`castableTypes` and no threshold bounds: a governance rule is a boolean verdict
over one record, not a score (GQ-01). The gov validate route runs the stored
shape through `rule_from_gov_attributes` (GQ-07), answering the same
`{valid, kind, dimension}` / `{valid, reason}` shape as the dataset route.

**Reason.** The two vocabularies are different engines' vocabularies: the
dataset vocabulary measures rows of a dataset against a threshold, the
governance vocabulary measures one catalogue record and answers a boolean. A
`?kind=gov` flag on the dataset pair would carry two parameter sets, two
threshold postures, and two parsers through one route, and the webapp's two
rule forms would each have to remember which flag their kind list came from.
Two routes keep each vocabulary's contract in one place, the way 12.5 keeps the
dataset contract in one place. The gov validate route reads the stored shape
GQ-07 states, including the expression fallback a legacy rule carries (ASG-02),
so a rule the scanner can read validates the same way the editor built it.

**Alternatives.** A `?kind=gov` flag on the dataset pair: refused, it merges
two engines' vocabularies into one route and one answer shape that carries two
postures. Serving the governance vocabulary from the webapp as a constant:
refused, the vocabulary is the engine's (DD-475), and a webapp copy would drift
from the engine the moment a kind is added. One route answering both
vocabularies with a discriminator field: refused, the two answers carry
different fields (threshold bounds, castable types), and a discriminator would
force every reader to branch on it.
