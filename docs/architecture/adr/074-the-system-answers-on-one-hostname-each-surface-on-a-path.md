# 074. The system answers on one hostname, each surface on a path

- **Status:** Superseded by [075](./075-vendored-surfaces-answer-on-hostnames-product-surfaces-on-paths.md)
- **Date:** 2026-12-07
- **Deciders:** Aurelius Enterprise

## Decision

**By default, a person reaches every browser-facing surface of a cluster install at one hostname, each surface
on a path of its own.** The product answers at `/`, the sign-in surface at `/auth/`, the observability
surface at `/observability/` and the vendor dashboards at `/atlas2/`. The agent front door stays at `/mcp`,
where the product already serves it. A deployment that wants a hostname per surface keeps it: the layout of
[ADR 069](./069-each-browser-facing-surface-answers-on-its-own-hostname.md) stays available as a setting, and
the deployments validated with it keep it.

This changes the default of ADR 069, not its option. The chart decides each surface's path in one place and
hands it to the surface, the way the single-machine bundle already serves the same surfaces under the same
paths.

Both layouts are kept only while installs depend on both. Once no install uses a hostname per surface, a
later record retires that layout instead of carrying two indefinitely.

## Context

Each hostname of a cluster install is a DNS record a person creates by hand, a name on a certificate, and a
name every in-cluster component must resolve to the right place. The first public install, on Azure, made
that cost visible: three records at a registrar without an API, three names in every Let's Encrypt order,
and an in-cluster DNS rule for the sign-in name. The single-machine bundle never had that cost, because it
already serves the product, the sign-in surface and the dashboards under paths of one address, and it is the
setup people use first.

The cost grows when the system runs on infrastructure a customer operates. Every hostname is then a record
and a certificate name that another party creates and keeps in step through every later change, so each
extra hostname means coordination with that party for the life of the install.

ADR 069 weighed one host with paths and rejected it, mainly because each surface would have to know its own
prefix and the sign-in address would carry a path forever. Since then the bundle has shown both are
manageable: the identity provider and Grafana take their prefix as a setting, and the dashboards are served
under a stripped prefix.

### Why ADR 069's model of a surface does not fit

ADR 069 treats each surface as a trust boundary of its own. It cites RFC 6265bis, which warns against serving
mutually distrusting services from different paths of one host, and the largest cloud operators, which give
each customer's service a hostname of its own. That reasoning holds for an ecosystem: many services, which
each customer combines into an environment of its own, run on multi-tenant platforms that separate one
customer's service from another's by hostname.

Aurelius Atlas is not such an ecosystem:

- **One product, one operator.** Its surfaces are parts of one system, installed and run by one party: the
  customer on its own infrastructure, or Aurelius as a hosted service. They are not services that distrust
  each other.
- **Tenants are separated in the data, not by the surfaces.** Every tenant uses the same surfaces, one
  identity provider with an organization per tenant, and one store with indices per tenant
  ([ADR 063](./063-each-tenant-is-an-organization-with-its-own-store.md)). A hostname per surface separates
  no tenant from another.
- **The identity provider serves this system alone.** No other product shares it. Where another product,
  such as an integration platform, must work with Aurelius Atlas, it most likely runs on other
  infrastructure. Each product then keeps its own identity provider, joined by a trust relationship where
  needed, so each is managed on its own rather than through one shared configuration.

## Requirements

- R1 — A new cluster install needs one DNS record and one certificate name, and turning a surface on or off
  needs no DNS change.
- R2 — The sign-in address is fixed when the system is first installed and stays valid for the life of the
  data.
- R3 — A cookie one surface sets is scoped to that surface's path, so it does not travel to the others.
- R4 — One place decides each surface's path. A surface gets its prefix from that place, never from a value a
  person must keep in step by hand.
- R5 — A deployment can keep a hostname per surface without a chart fork.
- R6 — The cluster and the single-machine bundle offer the same addresses for the same surfaces where they
  can.

## Alternatives

**Keep ADR 069's default, a hostname per surface.** It fails R1, and it keeps the cluster's addresses
different from the bundle's (R6). It remains available, which is what R5 asks.

**One hostname, the surfaces told their prefix by hand.** A person would set the identity provider's path,
Grafana's root URL, the dashboards' root path and the edge's routes separately. It fails R4: the four must
agree, and nothing makes them.

**One hostname with the chart deriving every prefix** (the decision). The umbrella chart holds one path per
surface; it builds the edge's routes from them, and each component chart derives the same prefix from the same
values, as it already derives the hostnames. It meets R1 to R6. R2 holds because the sign-in path, like its
hostname, is chosen before the first install. R3 holds because the identity provider and Grafana scope their
cookies to their own paths. What a path cannot separate is named under Tradeoffs.

## Tradeoffs

- **Positive:** one DNS record and one certificate per install, and the least coordination with a customer
  who operates the DNS; the in-cluster DNS rule names one name; the cluster's addresses match the bundle's.
- **Negative:** the surfaces share one origin, so a browser treats them as one site. Path-scoped cookies keep
  their cookies apart, but the same-origin rule does not separate paths. A script-injection flaw in one
  surface, such as Grafana, can act in the product's origin with the person's session and reach what the
  product keeps in the browser. With a hostname per surface, that flaw stays in its own surface. This is the
  risk RFC 6265bis names, accepted because the surfaces belong to one product run by one operator. The
  sign-in address carries `/auth` for the life of the data, as ADR 069 warned.
- **Negative:** while both layouts are kept, every change that touches an address is made twice; the table
  below lists what differs. A new surface needs both a hostname and a path, a new browser client of the
  identity provider needs both kinds of registered address, and a new component needs the layout-aware
  issuer. A forgotten case shows only in the layout that was not tested. The chart tests cover both layouts,
  but no live test covers either, so in practice each layout is proven only by the installs that run it. The
  guides carry two address tables, two DNS setups and two in-cluster DNS rules.
- **Neutral / follow-ups:** an install moves from one layout to the other only by reinstalling, or by updating
  its identity provider's registered addresses. The issuer is in every token, so the move signs everyone out.
  The GKE overlay keeps hostnames per surface until it is validated with paths. In the paths layout, a
  content security policy per path at the edge, and keeping Grafana off the shared origin where it is not
  needed, would narrow the shared-origin risk; each is a later increment.

What differs between the layouts, per part of the system:

| Part                                   | A hostname per surface (ADR 069)                  | One hostname, paths (this record)                 |
| -------------------------------------- | ------------------------------------------------- | ------------------------------------------------- |
| The edge                               | One listener and certificate name per surface     | One listener and name; routes by path             |
| The identity provider                  | Served at the root of `auth.<domain>`             | Served under `/auth`, its health checks too       |
| Every component that checks a token    | Derives the issuer `https://auth.<domain>`        | Derives the issuer `https://<domain>/auth`        |
| The realm's registered addresses       | Each address is the surface's origin              | Redirect addresses carry the path; origins do not |
| Grafana                                | Its own hostname                                  | Served under `/observability`                     |
| The Atlas dashboards                   | Their own hostname, when turned on                | Served under `/atlas2`, the prefix removed        |
| The product's allowed origins          | The identity provider is another origin           | The identity provider shares the product's origin |
| The sign-in host's in-cluster DNS rule | `auth.<domain>` resolves to the identity provider | `<domain>` resolves to the identity provider      |
