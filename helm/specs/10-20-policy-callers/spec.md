# 10.20 The in-cluster callers of the server and validate-entity are let in

- **Status:** in review
- **Pull request:** [#524](https://github.com/aureliusenterprise/aurelius-atlas/pull/524)
- **Records:** no new ADR. DD-968 in [design.md](./design.md).

## Scope

Increment 10.6 gave each chart an ingress policy that names the pods that dial it (CHT-65, CHT-66). Two
callers came later and were never added: validate-entity reads the rules from the server (VEV-04, 12.7),
and the MCP server calls the server and validate-entity (MCP-21, 21.2). Under the namespace's default deny
their connections are dropped, so on a cluster validate-entity answers every check `502` ("the catalogue is
unreachable") and the MCP tools fail. Found on the AKS install.

This increment delivers:

- the server's policy admitting validate-entity and the MCP server on 21000,
- validate-entity's policy admitting the MCP server on 21003.

This increment does not deliver:

- allows for the three scanner charts. They are installed as releases of their own, and a peer selector
  names the server's release (CHT-70), so an allow for them needs a selector across releases; a scanner
  that runs against a cluster install goes through the edge until then.

## Semantics

| Id      | Rule                                                                                                                                                                                                                                                                                                           |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CHT-159 | The server accepts 21000 from the webapp, lineage-model, validate-entity and MCP pods of its release; validate-entity accepts 21003 from the webapp and MCP pods. Each new peer is renamed by `networkPolicy.peers.validateEntity` or `networkPolicy.peers.mcp`. This widens CHT-65's and CHT-66's peer lists. |

## Java origin

Not a port. Apache Atlas 2.4.0 ships no cluster policies.

## Deviations

None.

## Acceptance

- `tests/test__charts_server.py` and `tests/test__charts_aux.py` pin the peers of both policies (CHT-159).
- By hand, on the AKS install: after the upgrade, the editor's governance check answers with verdicts
  instead of `502`, and validate-entity's log shows no "Catalogue … unreachable" line.
