# 075. Vendored surfaces answer on hostnames of their own, the product's own surfaces on paths

- **Status:** Proposed
- **Date:** 2026-12-07
- **Deciders:** Aurelius Enterprise

## Decision

**A browser-facing surface gets a hostname of its own when it runs code this project does
not write, and runs the project's own code on a path of the product's host.** The line
follows the code that runs in the person's browser, not the organisation that ships the
product. This record supersedes [ADR 069](./069-each-browser-facing-surface-answers-on-its-own-hostname.md)
and [ADR 074](./074-the-system-answers-on-one-hostname-each-surface-on-a-path.md), which
took one hostname and one path each as universal rules.

On the domain a deployment sets, these addresses answer:

| Address                                                                   | The surface a person opens                                                     | The code it runs                                        |
| ------------------------------------------------------------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------- |
| `<domain>`                                                                | the product                                                                    | written here                                            |
| `<domain>/api/`, `/lineage-model/`, `/validate-entity/`, `/otel/`, `/mcp` | the catalogue API, the auxiliary APIs, the telemetry leg, the agent front door | written here                                            |
| `<domain>/atlas2/`                                                        | the Atlas dashboards                                                           | vendored, adopted and patched in this project's release |
| `auth.<domain>`                                                           | the sign-in door                                                               | vendored Keycloak                                       |
| `admin.<domain>`                                                          | the console of the sign-in door                                                | vendored Keycloak                                       |
| `observability.<domain>`                                                  | the observability surface                                                      | vendored Grafana, with the plugins it fetches at boot   |

A person who installs a cluster creates a DNS record and a certificate name for the
sign-in door, for its console, and for the observability surface, and creates none for
the product or any part of it. Turning a first-party surface on or off changes no name.
Turning a vendored surface off removes its hostname, its route and its certificate name.
The two Keycloak names answer different audiences. Customers and services use the sign-in
name, which stays public, because every sign-in flow and every token check rides it.
Operators use the console name, and an identity-aware proxy guards it with a company
identity ahead of any Keycloak password. The proxy guards the observability name the same
way, and guards the sign-in name's `/admin/` path as well, because the vendored software
answers its administration API there whatever console name it advertises.

The chart decides every address from the one domain and hands each surface its host or
its prefix from that place, the way both superseded records require. A deployment names
any address differently by setting a value, never by editing a template
([ADR 018](./018-settings-arrive-at-startup-through-one-channel.md)).

Four sharp edges are part of the decision:

- The sign-in address is fixed when the system is first installed, stays free of any
  path, and stays valid for the life of the data. It names the vendored surface whose
  tokens every other part checks, so it sits where ADR 069 put it.
- The console address names the same vendored software as the sign-in address, and the
  two stay separate. The vendored software advertises the console address in its console
  while it answers sign-in flows on the sign-in address, so one address serves both only
  by leaking one audience's traffic into the other's door.
- The Atlas dashboards share the product's origin. The code is vendored, but this
  project adopts it, patches it, builds it into its own image, and releases it on its
  own cadence, so the record treats it as the product's own surface.
- The single-machine bundle keeps the one-host shape of
  [ADR 067](./067-the-standalone-stack-ships-as-one-generated-release-bundle.md) on
  `localhost`, bounded by its purpose as ADR 069 bounded it.

## Context

Two Proposed records describe opposite layouts for the same system, and each is right
about something. [ADR 069](./069-each-browser-facing-surface-answers-on-its-own-hostname.md)
rests on the browser's origin model: a hostname is the smallest unit a browser separates
(RFC 6454), so a flaw in one surface stays inside it.
[ADR 074](./074-the-system-answers-on-one-hostname-each-surface-on-a-path.md) rests on
installation cost: every hostname is a DNS record, a certificate name, and a name every
in-cluster part must resolve, and the first public install showed what that costs at a
registrar without an API. The single-machine bundle, the setup people try first, already
serves the product and most surfaces under paths of one address.

The records disagree because each carries one rule to its end, and the two rules point
in different directions depending on the surface. The evidence separates the surfaces on
its own:

- Grafana installs external plugins at first boot and renders them with the signed-in
  person's session (CHT-159, DD-969). Their code is chosen by a vendor, not by this
  project.
- Keycloak mints every token in the system and ships on its vendor's cadence, with its
  own history of security advisories.
- The product, its APIs, and the agent front door arrive in this project's release,
  reviewed by its reviewers and tested by its tests. A defect there is a bug in the
  product, contained by the product's own guards.
- The Atlas dashboards sit in between: vendored source, built and patched here.

The largest hosts draw the same line for the same reason. GitHub runs one product, one
company, one operator, and still serves user-authored pages from a hostname of its own
so that code outside its release cannot act in its session. The line was never about
suspecting a colleague's service. It is about keeping code the project does not control
out of the origin that carries what the project cares about: the person's session.

Naming the surfaces by their code's origin also settles the arguments each superseded
record had with the other. Plainness of the address is a wash and decides nothing: a
role label before a dot carries the same word as the same label after a slash. Origin
separation is real and applies exactly where third-party code runs. Per-name DNS and
certificate cost is real and applies exactly where the system has extra hostnames, which
this record limits to the vendored surfaces.

A deployment's zone can make hostnames cheap, and the two superseded records argued as
if it always does or never does. A wildcard DNS record answers every name under the
domain at one address, and a wildcard certificate signs every one of them, so an
operator who holds both adds a vendored hostname without touching the zone. Neither
covers everything. A wildcard stops below the zone apex, so the product's own name
takes a precise record and a precise certificate name in every layout. An ACME issuer
validates a wildcard only through a challenge that writes to the zone, which a
registrar without an API cannot answer, and the first public install sat at exactly
such a registrar. A wildcard certificate also promises every name under the domain,
including the names the system never routes. This record therefore needs no wildcard
and assumes none: its three vendored names are precise, so an install with a manual
registrar and an install with an automated zone meet the layout equally.

## Requirements

- R1 — The origin that carries the person's product session runs only code this project
  reviews and ships in its own release.
- R2 — A new cluster install creates one DNS record and one certificate name per vendored
  browser surface, and turning a first-party surface on or off needs no DNS change.
- R3 — A cookie one surface sets reaches only that surface.
- R4 — The sign-in address is fixed at the first install and stays valid for the life of
  the data.
- R5 — One place decides every address, and each surface derives its host or its prefix
  from that place, never from a value a person keeps in step by hand.
- R6 — The system ships one address layout, and its chart tests cover that layout.
- R7 — A person who runs the single-machine bundle needs no DNS zone and no certificate
  work.
- R8 — The layout names each surface by what the person opens, and no address carries the
  machinery of the deployment.
- R9 — The layout needs no wildcard DNS record and no wildcard certificate: an install
  with a registrar that answers no API meets it, and an install that holds wildcards
  gains convenience from them rather than depending on them.
- R10 — The operator addresses answer only through an identity-aware proxy that checks a
  company identity ahead of the vendored surface's own login, and the proxy's identity
  source stays separate from the tokens the vendored surface mints for customers.

## Alternatives

**A hostname per surface** (the layout of ADR 069). It gives every surface its own
origin, so it meets R1 with room to spare. It fails R2: the dashboards and each
auxiliary API carry a name the person must create and keep, and turning one off edits
DNS. A wildcard record and certificate soften that cost for an operator whose zone
automates DNS, and R2 binds on every install rather than on the automated ones only:
where a registrar answers no API, or a DNS policy forbids wildcard records, the names
are created by hand for the life of the install. It also splits the cluster's addresses
further from the bundle's. It stays available as a value override, as every address here
does, but the system tests and documents one layout.

**One hostname for every surface** (the layout of ADR 074). It gives the cheapest install
and fails R1. Grafana's boot-time plugins, the vendored dashboard code and the sign-in
surface all run in the product's origin with the person's session, so a flaw in any
of them acts as the product. ADR 074 names this risk and defers its mitigations to later
increments, which is the same bet this record declines.

**Keep both layouts, chosen by a setting** (the posture the two records leave behind).
It fails R6, and it makes every later change to an address twice, tested in only the
layout someone happens to run. ADR 074's own tradeoff list names this cost. A system that
tests neither layout well serves neither.

**Do nothing, and leave both records Proposed.** It fails R6 and answers no install. While
the records compete, the guides carry two address tables and the chart team carries two
mental models.

## Tradeoffs

- **Positive:** the product's origin holds only this project's code, so the person's
  session lives where the project's own review, tests, and release gates reach. The
  sign-in issuer keeps a clean hostname with no path, so the permanence warning of
  ADR 069 never binds on a path. An install carries three DNS records and three certificate
  names instead of four, and the in-cluster DNS rule names the sign-in host only. The
  cluster and the bundle agree on the product's paths, and the record supersedes two
  competing layouts with one that the chart mostly builds today. The layout assumes
  nothing about the deployment's zone: the three vendored names are precise, so a
  registrar without an API can create them by hand, and an operator who holds a wildcard
  record and certificate sets them up once and edits the zone no more for an address
  this record names.
- **Negative:** `/atlas2/` runs vendored dashboard code in the product's origin. The
  record accepts this because the project patches that code in its own release, and it
  names the containment work under follow-ups. Three vendored hostnames still cost DNS
  records, certificate names, and private-DNS entries, and the apex still needs its own
  name. The operator proxy adds a workload to the namespace and one identity provider
  that the platform team runs outside the cluster, so an outage there pauses operator
  access while customer sign-in keeps working. A missing edge route for a product
  path falls through to the webapp's wildcard
  redirect and shows a default screen instead of an error, so the chart tests must pin
  every path route. The product's root namespace now reserves the prefixes its parts use,
  and a new first-party surface claims a new prefix under this record's rule. The zone
  apex takes no wildcard, so the product's name stays a precise record and certificate
  name in every install, and ADR 074's single-name claim was never exact. The chart
  keeps requesting precise names rather than a wildcard: an ACME issuer validates a
  wildcard only through a challenge that writes to the zone, and many deployments'
  operators cannot or will not grant that.
- **Neutral / follow-ups:** the runbook's host sections and the user guides carry this
  layout once the record is accepted. The GKE overlay, validated with a hostname per
  surface, needs revalidation with the dashboards collapsed to a path. A content security
  policy per path at the edge, a loud failure for a missing product-path route, and the
  retirement of the vendored dashboards are later increments. The project questions
  serving the vendored dashboard UI at all, and its retirement removes that surface rather
  than amending this record. An install that moves a vendored surface to another address
  signs every person out, because the issuer rides in every token. The runbook carries
  both certificate shapes, precise names or a wildcard record with a certificate signed
  through a DNS challenge, so an install chooses by what its zone automates.
