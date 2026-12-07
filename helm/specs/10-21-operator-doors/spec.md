# 10.21 Operator doors

- **Status:** in review
- **Pull request:** (this PR)
- **Records:** CHT-161..CHT-171 (adds), DD-975..DD-984 (adds). Relies on 10.3
  (CHT-29/30), 10.13 (DD-643/645/653), 10.15 (CHT-135), 10.19 (CHT-153..157),
  10.20 (CHT-160), and ADR 075 (R10). Supersedes DD-285's no-path-rule half for
  the auth listener, extends CHT-135's host set with `admin`, and retargets
  CHT-135's o11y edge peer when the door is on.

## Scope

ADR 075 says an operator address answers only through an identity-aware proxy,
and the proxy's identity source stays separate from the tokens Keycloak mints
for customers. The atlas-dev cluster proved the shape with hand-applied
manifests (2026-12): oauth2-proxy in classic reverse-proxy mode in front of
Grafana and in front of Keycloak's admin console, Entra ID as the identity
source, a group gate, and `KC_HOSTNAME_ADMIN` on a dedicated console host.
This increment moves that shape into the charts so a normal install can enable
it with values. It is a deployment-plane increment (no Atlas behaviour, no
REST surface).

The identity provider itself (an Entra ID app registration with redirect URIs
and an operator group) stays outside the cluster: the chart consumes its
client id, client secret, and group id, exactly like it consumes an
operator-supplied database URL. The public DNS record for the console name and
the Entra registration are runbook prerequisites, not chart resources.

This increment delivers:

- An `operatorDoor` workload in the umbrella: one Deployment, two oauth2-proxy
  containers (the observability door and the console door), one Service, two
  ports, gated by the new `global.hosts.admin` host entry (CHT-161).
- One more edge listener, `admin` on `admin.<domain>`, terminated from the
  shared browser leaf and routed to the console door (CHT-162, CHT-165).
- A path split on the sign-in host: `/admin` and `/oauth2` answer from the
  console door, `/` keeps Keycloak (CHT-163, DD-977).
- The observability host served through the observability door when the door
  is on, with the door's own readiness path (CHT-164).
- Door credentials: an operator-provided client secret and a generated,
  preserved cookie secret, both mounted by file (CHT-169, DD-980).
- Network policies for the door legs: edge to door, door to Grafana, door to
  Keycloak (CHT-167, DD-981).
- Keycloak chart support for a separate console host
  (`KC_HOSTNAME_ADMIN`, DD-982) behind a `hostnameAdmin` value (CHT-170), and
  brute force on the master realm asset (CHT-171, DD-983).

This increment does not deliver: the Entra app registration or its group
membership (out-of-band, runbook), the public DNS record for
`admin.<domain>` (outside the cluster, runbook), Helm-native management of a
customer IdP other than Keycloak, or a door in front of the product surface.
When the door is off, every render stays byte-identical to 10.20.

## Semantics

The edge model is 10.3's and 10.15's: one Gateway, one HTTPS listener per
enabled browser host, the `aurelius-atlas.edge.listeners` helper as the single
derivation, one coarse HTTPRoute per listener. The door adds a backend kind
between the listener and the vendored surface: a plaintext proxy that admits
only company identities. The namespace contract (10.6, 10.19) is unchanged:
the umbrella carries the denies, component charts carry purely additive
allows, peers join by pod labels behind rename keys.

| Id      | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CHT-161 | While `global.hosts.admin.enabled`, the umbrella renders the operator door: one Deployment (two containers, `observability-door` on 4180 and `console-door` on 4181, each with `/ping` readiness and liveness) and one ClusterIP Service carrying both ports. The image carries repository, tag, and digest values like every other chart image (CHT-92) and rides `global.image.pullSecrets`. The `admin` host entry joins `global.hosts` with default host `admin.<domain>` and an explicit `host` override (CHT-135's pattern), ships disabled, and gates the whole door.                                                                                                                                                                                                                                            |
| CHT-162 | The edge listener set gains an `admin` entry (`admin.<domain>`, overridable per the hosts pattern) while `global.hosts.admin.enabled` and keycloak are enabled. Its backend is the door Service on 4181, plaintext, so it gets no BackendTLSPolicy. Its termination Secret is the shared browser leaf.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| CHT-163 | While the door is on, the auth listener's HTTPRoute carries three rules in order: `/admin` and `/oauth2` (prefix) to the door Service on 4181, then `/` to Keycloak. The keycloak BackendTLSPolicy stands. Without the door the route keeps the single coarse rule (DD-977).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| CHT-164 | While the host is enabled and observability is on, the o11y listener's backend is the door Service on `operatorDoor.ports.observability` (4180) instead of the Grafana Service, and `paths.o11y` keeps its meaning only for the direct backend. A door-backed Service gets one HealthCheckPolicy of the chart's own making — HTTP on `/ping`, no fixed port, so each door container answers on its own — and the per-listener loop skips any listener whose backend is the door Service (one check per backend service; DD-978).                                                                                                                                                                                                                                                                                        |
| CHT-165 | While the door is on, the umbrella edge Certificate's dnsNames gain `admin.<domain>`. The keycloak companion leaf (DD-643) is unchanged.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| CHT-166 | The door containers serve the flag set the atlas-dev prototype proved: provider (`entra-id` default) pinned to the tenant, `--allowed-group`, `--email-domain`, `--scope`, S256 PKCE, `--reverse-proxy`, `--skip-provider-button`, no basic-auth pass-through, cookie expiry, and the upstream per container. `operatorDoor.{provider,issuerUrl,tenant,clientId,allowedGroups,emailDomains,scope,cookieExpire}` carry them (DD-984). The render fails when the host is enabled and any of `issuerUrl`, `clientId`, or `allowedGroups` is empty, when `secrets.operatorDoor.clientSecret` is empty, when the gateway is off (the door answers only through the edge), or when the door would start without the backend-CA ConfigMap it mounts (CHT-168).                                                                 |
| CHT-167 | The door's network legs are policies, not exemptions. The per-listener edge allows ride 10.6's `$peers` map: `admin` admits the gateway peers and `gatewaySourceRanges` to the door pods on 4181, and while the host is enabled `o11y` retargets to the door pods on 4180. The umbrella renders one companion allow for the door's dial of Grafana (Grafana pods, door pods, the Grafana port — the leg 10.3b left on the umbrella's edge policy) and one door egress allow (TCP 443 to public space, the CHT-159 shape; DNS and same-namespace dials ride the blanket). The keycloak chart's 8443 ingress allow admits the door pods behind a `networkPolicy.peers.operatorDoor` rename key (CHT-160's pattern). The door pods carry `app.kubernetes.io/component: operator-door` under the umbrella's own name label. |
| CHT-168 | Both door containers mount the `<release>-backend-ca` ConfigMap and start with `--provider-ca-file` plus `--use-system-trust-store=true`, so one pod trusts the private serving certificates and the public IdP at once (DD-979). The mount renders only when the gateway renders that ConfigMap.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| CHT-169 | The door Secret (`<release>-operator-door`) carries `client-secret` from `secrets.operatorDoor.clientSecret` (the render fails when the door is on and it is empty) and `cookie-secret` by the preserve-on-upgrade rule (lookup first, values override, `randAlphaNum 32` fresh). The Secret is consumed by file, never by env.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| CHT-170 | The keycloak chart gains `hostnameAdmin` ("" takes `global.hosts.admin.host`, then `admin.<global.domain>`) and the `admin` entry in its `global.hosts` contract. When `global.hosts.admin.enabled` and the resolved console host is not the sign-in host, the StatefulSet renders `KC_HOSTNAME` and `KC_HOSTNAME_ADMIN` as full `https://` URLs, the issuer stays the sign-in host, and the 8443 ingress allow admits the door pods behind the rename key. When disabled, every env and peer renders exactly as before (DD-982).                                                                                                                                                                                                                                                                                       |
| CHT-171 | The master realm import asset (`infra/keycloak/import/master.json` and the chart's byte-copy) carries brute force on: failure factor 5, a 900-second first wait, a 3600-second maximum, quick-login wait 300 seconds, no permanent lockout. The customer realm is unchanged.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |

## Java origin

None. This increment ports no Apache Atlas behaviour. The reference is the
verified atlas-dev prototype of 2026-12 and ADR 075 (R10).

## Deviations

vs. the hand-applied prototype: the admin listener terminates from the shared
edge leaf instead of a dedicated certificate (CHT-165, DD-976), and the
browser door keeps its two upstreams in one pod under chart names instead of
the prototype's free-standing names. vs. Java Atlas: none, the console door
guards a vendored surface.

## Acceptance

The chart-contract suite (`uv run pytest tests/test__charts_edge.py
tests/test__charts_keycloak.py tests/test__charts_observability.py
tests/test__charts_umbrella.py`):

- Door off: every 10.20 assertion stands, and the door renders nothing
  (CHT-161, CHT-162).
- Door on: the admin listener and SAN, the door-service backends (CHT-162,
  CHT-164, CHT-165), the auth path split rules in order (CHT-163), the door
  Deployment/Service/Secret shapes and flags (CHT-161, CHT-166, CHT-168,
  CHT-169), the one door `/ping` HealthCheckPolicy and the skipped listener
  loop (CHT-164), and the netpol legs — retargeted edge allows, the Grafana
  dial, the door egress, the keycloak peer (CHT-167).
- The render fails without client id, issuer URL, groups, client secret, or a
  gateway, and without the trust Bundle (CHT-166, CHT-169).
- The keycloak chart renders the URL env pair with `hostnameAdmin` and the
  bare host without it (CHT-170), and the master realm asset carries brute
  force and stays a byte-copy (CHT-171).
