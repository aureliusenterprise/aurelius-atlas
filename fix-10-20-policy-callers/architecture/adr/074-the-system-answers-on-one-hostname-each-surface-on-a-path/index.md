# 074\. The system answers on one hostname, each surface on a path

- **Status:** Proposed
- **Date:** 2026-12-04
- **Deciders:** Aurelius Enterprise

## Decision

**By default, a person reaches every browser-facing surface of a cluster install at one hostname, each surface on a path of its own.** The product answers at `/`, the sign-in surface at `/auth/`, the observability surface at `/observability/` and the vendor dashboards at `/atlas2/`. The agent front door stays at `/mcp`, where the product already serves it. A deployment that wants a hostname per surface keeps it: the layout of [ADR 069](<https://aureliusenterprise.github.io/fix-10-20-policy-callers/architecture/adr/069-each-browser-facing-surface-answers-on-its-own-hostname/index.md>) stays available as a setting, and the deployments validated with it keep it.

This changes the default of ADR 069, not its option. The chart decides each surface's path in one place and hands it to the surface, the way the single-machine bundle already serves the same surfaces under the same paths.

## Context

Each hostname of a cluster install is a DNS record a person creates by hand, a name on a certificate, and a name every in-cluster component must resolve to the right place. The first public install, on Azure, made that cost visible: three records at a registrar without an API, three names in every Let's Encrypt order, and an in-cluster DNS rule for the sign-in name. The single-machine bundle never had that cost, because it already serves the product, the sign-in surface and the dashboards under paths of one address, and it is the setup people use first.

ADR 069 weighed one host with paths and rejected it, mainly because each surface would have to know its own prefix and the sign-in address would carry a path forever. Since then the bundle has shown both are manageable: the identity provider and Grafana take their prefix as a setting, and the dashboards are served under a stripped prefix.

## Requirements

- R1 — A new cluster install needs one DNS record and one certificate name.
- R2 — The sign-in address is fixed when the system is first installed and stays valid for the life of the data.
- R3 — A cookie one surface sets is scoped to that surface's path, so it does not travel to the others.
- R4 — One place decides each surface's path. A surface gets its prefix from that place, never from a value a person must keep in step by hand.
- R5 — A deployment can keep a hostname per surface without a chart fork.
- R6 — The cluster and the single-machine bundle offer the same addresses for the same surfaces where they can.

## Alternatives

**Keep ADR 069's default, a hostname per surface.** It fails R1, and it keeps the cluster's addresses different from the bundle's (R6). It remains available, which is what R5 asks.

**One hostname, the surfaces told their prefix by hand.** A person would set the identity provider's path, Grafana's root URL, the dashboards' root path and the edge's routes separately. It fails R4: the four must agree, and nothing makes them.

**One hostname with the chart deriving every prefix** (the decision). The umbrella chart holds one path per surface; it builds the edge's routes from them, and each component chart derives the same prefix from the same values, as it already derives the hostnames. It meets R1 to R6. R2 holds because the sign-in path, like its hostname, is chosen before the first install. R3 holds because the identity provider and Grafana scope their cookies to their own paths.

## Tradeoffs

- **Positive:** one DNS record and one certificate per install; the in-cluster DNS rule names one name; the cluster's addresses match the bundle's.
- **Negative:** the surfaces share one origin, so a browser treats them as one site for its same-origin rules; each surface's isolation rests on its path-scoped cookies and on the edge's routes. The sign-in address carries `/auth` for the life of the data, as ADR 069 warned.
- **Neutral / follow-ups:** an install made with hostnames per surface moves to paths only by reinstalling or by updating its identity provider's registered addresses; the GKE overlay keeps hostnames per surface until it is validated with paths.
