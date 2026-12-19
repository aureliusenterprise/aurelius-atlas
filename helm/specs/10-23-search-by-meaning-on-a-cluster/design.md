# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md).
Their [rules](../../../docs/architecture/conversion/design-log.md#rules)
still apply: an accepted entry is never edited except its status line, and a
changed decision is a new entry that supersedes the old one.

## Entries

### DD-1033. The chart ships the embedder without tokens, behind a network policy

- **Status:** Proposed
- **Increment:** 10.23
- **Date:** 2026-12-19
- **Supersedes:** DD-432's clause that token authentication, OTLP export and
  network policy come together with the Helm chart

**Context.** DD-432 kept the embedder token-free on the standalone stack's
closed network, and deferred token authentication, OTLP export and network
policy to "its Helm chart". Without a chart, a cluster cannot offer search by
meaning at all: the Meaning and Both modes fail, and the webapp's fallback
stores Words each time (SBW-06).

**Decision.** The chart ships now, with the network policy and without the
other two. The ingress allow admits the server's pods alone (CHT-177); with the
umbrella's namespace deny (CHT-66), that is the closed network DD-432 relies
on. The embedder stores nothing and answers only with vectors of the text it
is sent, so what a stray caller could take is its CPU.

**Alternatives.** (a) Token checks first, with a service account for the server
in every realm: right, but it changes the dev, demo and production realms and
the server's embedding client, which is larger than the gap this closes.
(b) No policy, relying on the Service being ClusterIP: every pod in the
namespace could reach it.

**Consequences.** A cluster whose CNI does not enforce NetworkPolicy has no
closed network: there the embedder must not run beside untrusted workloads.
Token authentication and OTLP export stay open work.

### DD-1034. Two switches, one guard

- **Status:** Proposed
- **Increment:** 10.23
- **Date:** 2026-12-19

**Context.** The embedder is an umbrella dependency, and the server's leg lives
in the server chart, which cannot see a sibling's `enabled` flag.

**Decision.** `atlas-embedder.enabled` and `atlas-server.embedding.enabled`
are separate values, both false by default. The umbrella's render fails when
the server's leg is on and no embedder is: neither this release's chart nor
one named by `atlas-server.embedding.service` (CHT-178). `deploy-aks.sh` sets
both from one setting, `EMBEDDER_ENABLED`.

**Alternatives.** (a) A `global.embedding` flag: every chart declares the
global contract whole (CHT-03), so it would touch every chart for one join.
(b) The server leg on whenever the dependency is: impossible from the
server chart, and an external embedder would have no way in.

**Consequences.** Turning on only the embedder runs it unused; the reverse is
refused at render. Off by default because the embedder takes about a gigabyte
of memory.

### DD-1035. The starting search mode is the deployment's choice

- **Status:** Proposed
- **Increment:** 10.23
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** SBX-01 (11.5b, beside DD-473's stored setting) made Words the
default while search by meaning was new and clusters ran no embedder. With the
chart, a cluster can run one, and then Both is the better start. Whether it
runs differs per deployment.

**Decision.** The webapp reads `defaultSearchMode` from `/config.json`: the
mode a browser that stored none, or a corrupt one, starts with (SBX-01 as
amended). Without the key it is Words, as before. The webapp chart serves
`config.defaultSearchMode` and refuses a value that names no mode (CHT-179).
`deploy-aks.sh` sets it from `DEFAULT_SEARCH_MODE`, which follows the embedder
when unset: `hybrid` with `EMBEDDER_ENABLED=true`, `words` otherwise. On a
server without an embedder SBW-06 is unchanged: a meaning search warns, stores
Words and searches again.

**Alternatives.** (a) Both, hard-coded: every deployment without an embedder
would warn on its first search. (b) Ask the server whether it embeds: a new
endpoint for what the deployment already knows. (c) Couple the default to the
embedder flag in the chart: the webapp chart cannot see it, and a deployment
may want Words even with an embedder.

**Consequences.** A browser that already stored a mode keeps it: the deployment
sets the start, not the person's choice.
