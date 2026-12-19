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

### DD-1035. The search searches by Both by default

- **Status:** Proposed
- **Increment:** 10.23
- **Date:** 2026-12-19
- **Supersedes:** none

**Context.** SBX-01 (11.5b, beside DD-473's stored setting) made Words the
default while search by meaning was new and clusters ran no embedder. With the
chart, a cluster can run one.

**Decision.** A browser that stored no mode, or a corrupt one, searches by
Both (SBX-01 as amended). On a server without an embedder, SBW-06 is
unchanged: the first such search warns, stores Words and searches again by
words, so the warning shows once per browser.

**Alternatives.** (a) Ask the server whether it embeds before choosing the
default: a new endpoint for a one-time warning. (b) Keep Words: the better
search stays hidden behind a setting few people open.

**Consequences.** A browser that already stored Words, for example through an
earlier fallback, keeps it until the person chooses again. The unit specs
whose subject is the Words search store Words first.
