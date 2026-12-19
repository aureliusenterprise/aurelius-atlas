# 10.23 Search by meaning on a cluster

- **Status:** in review
- **Pull request:** [#564](https://github.com/aureliusenterprise/aurelius-atlas/pull/564)
- **Records:** CHT-175..CHT-179 (adds), DD-1033, DD-1034, DD-1035 (adds).
  Amends SBX-01 (11.5b) in place. Supersedes DD-432's clause that token
  authentication, OTLP export and network policy come together with the chart.
  Relies on 11.2 (EMB), 11.3 (VEC-08), 10.6 (CHT-66, CHT-70, CHT-71) and
  10.3a (CHT-27).

## Scope

The Meaning and Both modes of the search need the embedder (11.2), and the
server embeds through it once `AURELIUS_ATLAS_SERVER_EMBEDDING_URL` names it
(VEC-08). The standalone stack runs it; the Helm chart did not. On a cluster
the server therefore ran with embedding off, refused every Meaning or Both
search with 404 `AURELIUS-404-00-001` (ASV-09), and the webapp stored Words
again each time (SBW-06): the setting looked stuck on Words. Found on
azure.aurelius-atlas.com (2026-12-19).

This increment delivers:

- An `atlas-embedder` component chart: Deployment, Service, ServiceAccount,
  the leaf Certificate and the ingress allow, on the aux charts' shape
  (CHT-175, CHT-176, CHT-177).
- The server chart's embedding leg: the URL of the co-deployed embedder and
  the CA, on the server Deployment and in the provisioning environment
  (CHT-178).
- The umbrella dependency, off by default, and a render guard that refuses the
  server's leg without an embedder (CHT-178).
- `deploy-aks.sh`: `EMBEDDER_ENABLED` turns both on, `EMBEDDER_IMAGE_TAG`
  picks the image.
- The webapp's starting search mode becomes a deployment value: `config.defaultSearchMode` in the
  webapp chart, served in `/config.json`, and `DEFAULT_SEARCH_MODE` in `deploy-aks.sh`, which
  follows the embedder when unset (CHT-179, SBX-01 as amended, DD-1035).

This increment does not deliver: token authentication or OTLP export on the
embedder (DD-1033 keeps DD-432's internal posture, with the network policy as
the closed network), a GPU option, or more than one replica's tuning.

## Semantics

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CHT-175 | The `atlas-embedder` chart runs the embedder image on port 21004 over TLS: its Certificate's Secret is mounted read-only at `/etc/aurelius-atlas/tls` and names the certificate, key and CA settings; readiness is `/readiness` (the model loaded, EMB-07), liveness `/liveness`. The umbrella lists it as a dependency behind `atlas-embedder.enabled`, false by default                                                                                     |
| CHT-176 | The embedder pod runs as the image's nonroot user with a read-only root filesystem and a 64 MiB `/tmp`; it requests 500m CPU and 1 GiB of memory, limits memory to 2 GiB and no CPU, and caps ONNX Runtime at two threads per inference                                                                                                                                                                                                                       |
| CHT-177 | The embedder's ingress allow admits the Atlas server's pods alone, on its port, by pod labels (CHT-70), with `networkPolicy.peers.server` renaming them; `networkPolicy.enabled=false` drops it                                                                                                                                                                                                                                                               |
| CHT-178 | With `atlas-server.embedding.enabled`, the server Deployment and the provisioning environment carry `AURELIUS_ATLAS_SERVER_EMBEDDING_URL` (`https://<embedder Service>:21004`, `embedding.service` overriding the name) and `AURELIUS_ATLAS_SERVER_EMBEDDING_CA_FILE` (the server's mounted `ca.crt`); without it they carry neither. The umbrella refuses to render the leg when `atlas-embedder.enabled` is false and `embedding.service` names no embedder |
| CHT-179 | The webapp chart's `config.defaultSearchMode` is served as `defaultSearchMode` in `/config.json` when set; empty leaves the key out. A value other than `words`, `semantic` or `hybrid` fails the render. `deploy-aks.sh` sets it from `DEFAULT_SEARCH_MODE`, which defaults to `hybrid` when `EMBEDDER_ENABLED=true` and to `words` otherwise                                                                                                                |

SBX-01 (11.5b) is amended in place: the default is the deployment's
`defaultSearchMode`, Words without one, and a corrupt store is that default.

## Java origin

None. This increment ports no Apache Atlas behaviour.

## Deviations

None against Atlas. Against 11.2: DD-432's "come with its Helm chart" clause is
superseded by DD-1033.

## Acceptance

- `tests/test__charts_embedder.py` names CHT-175..CHT-179;
  `tests/test__charts_umbrella.py` pins the dependency list.
- `npx nx run aurelius-atlas-webapp:test -c ci`: the SBX-01 specs and the config parser's
  `defaultSearchMode`.
- Hand check on azure.aurelius-atlas.com (reported in the PR): with
  `EMBEDDER_ENABLED=true` and `DEFAULT_SEARCH_MODE=hybrid`, a fresh browser starts on
  Both, a Both search answers 200, and the setting stays.
