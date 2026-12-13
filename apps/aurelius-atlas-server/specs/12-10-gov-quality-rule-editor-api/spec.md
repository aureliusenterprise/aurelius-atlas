# 12.10 The governance rule vocabulary endpoint

- **Status:** in review
- **Pull request:** #549
- **Records:** adds QRE-06..08 (here); relies on GQ-01..08 (12.6, the governance
  vocabulary and its parser), QRE-01..05 (12.5, the endpoint pair this mirrors),
  DD-475/476 (12.5, the render and the validate posture), DD-440 (the
  `/api/aurelius/v1` precedent), ADR 046 (Atlas's own API stands), AUZ (6.2, the
  signed-in posture of the Aurelius endpoints), and ADR 051.

## Scope

The webapp will let a user author a governance quality rule (7.68). The browser
needs the governance vocabulary that today lives only in Python: the two
presence kinds and their parameters (12.6's `aurelius_atlas_quality.governance`).
It also needs to know, before it saves, whether the rule it built is one the
scanner can read. 12.5 gave the dataset rule its vocabulary and validate
endpoints; the governance rule has neither.

Delivered here:

- `GET /api/aurelius/v1/quality/gov/kinds`: the engine's closed governance
  vocabulary as a resource, answered from `GOV_KINDS` at request time (QRE-06,
  mirroring QRE-01, DD-475).
- `POST /api/aurelius/v1/quality/gov/rules/validate`: a stored governance-rule
  shape checked through the engine's own parser (QRE-07, mirroring QRE-02,
  DD-476). It reads no data and touches no store.
- in `apps/aurelius-atlas-server`: the two routes on the existing `QUALITY`
  router, beside 12.5's pair.

Explicitly not delivered here, with the increment that will:

| Not delivered                                               | Lands with        | Why                                                             |
| ----------------------------------------------------------- | ----------------- | --------------------------------------------------------------- |
| The webapp's governance rule form and its save flow         | 7.68              | The browser slice rides these two endpoints                     |
| A dry run: a rule evaluated over a record's real attributes | a later increment | It needs a server-side evaluation surface for one record        |
| Any rule write surface                                      | stands as it is   | A rule saves through entity write REST (EWR) with `atlas-write` |

## Semantics

Python tests name the ids, the `@pytest.mark.covers(..., rules=["QRE-NN"])`
convention (ADR 056). The vocabulary content itself is 12.6's contract
(GQ-01/GQ-03), cited here, not restated per kind.

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| QRE-06 | `GET /api/aurelius/v1/quality/gov/kinds` answers 200 with the governance vocabulary the engine holds: `kinds`, one entry per check kind sorted by name, each `{name, dimension, required, optional, reason}` with the parameter lists as the `GOV_KINDS` map holds them. The governance vocabulary has no castable types and no threshold bounds: a governance rule is a boolean verdict, not a score (GQ-01). Nothing is hardcoded in the route besides the render (mirroring QRE-01, DD-475). |
| QRE-07 | `POST /api/aurelius/v1/quality/gov/rules/validate` takes the stored governance-rule attribute shape of GQ-07: a JSON object holding the `dq`-prefixed attributes of patch `002-gov_data_quality_vocabulary` (`dqcheckkind`, `dqattribute`, `dqanyOf`), the `name`, the `qualityDimension`, and the two verdict messages. A rule the vocabulary can read answers 200 `{valid: true, kind, dimension}` with the kind and dimension the engine parsed.                                             |
| QRE-08 | A governance rule the vocabulary cannot read answers 200 `{valid: false, reason}` with the engine's own `QualityRuleError` text (an unknown kind, a missing or unknown parameter, an `anyOf` that is not a list, or a stored expression the engine cannot read). An unreadable rule is the product of the validation, not a rejected request (mirroring QRE-03, DD-476). A body that is not a JSON object answers 400 in Atlas's error shape. Validation reads no entity and no record.         |

## Aurelius origin

None of Apache Atlas, which has no rule engine (12.1). The legacy product's
governance editor kept its fields in the browser with no API at all
(`apps/atlas/src/app/search/components/editor/gov-quality/**`). These endpoints
exist so the new editor reads one source of truth, the engine (DD-475), the same
reason 12.5 gives for the dataset pair.

## Deviations

Against Apache Atlas: none, the endpoints add a product surface Atlas does not
have, under `/api/aurelius/` like 11.4's searches (DD-440). Against the Aurelius
product: none, and no new `DV` entry. DV-146 already carries the
closed-vocabulary decision, and GQ-01 carries the no-threshold decision.

## Acceptance

- `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_quality.py`:
  QRE-06..08 on the in-process app with the fake store, the 12.5 test file's
  fixture pattern. The QRE-06 test compares the answer against the imported
  `GOV_KINDS` map, and the QRE-07/08 tests pair each answer with a rule the
  engine parses or raises on.
  `uv run pytest apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_quality.py`.
- No e2e here by choice: the routes hold no store call, and 7.68's webapp e2e
  drives them through the served origin against the real server, so an e2e at
  this level would only re-prove the unit matrix.
