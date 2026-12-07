# Design record: 10.21 Operator doors

The `DD-NNN` entries of increment 10.21, next to its
[spec](./spec.md). Numbers continue the sequence in
[design-log.md](../../../docs/architecture/conversion/design-log.md) (the
archive of what came before, never appended to).

## Decisions

### DD-975. Operator doors ride the umbrella chart, not a component chart

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** The oauth2-proxy workload is an umbrella template set, gated by
`global.hosts.admin.enabled`, and never a component chart of its own.

**Reason.** The door is edge furniture: its listener, its route rules, its
certificates, its edge netpol, and its health path all hang off the listeners
the umbrella already derives (CHT-29/30, DD-643/653). A component chart would
re-derive that set or fight it, and its `enabled` flag could drift from the
listener's.

**Alternatives.** A standalone chart beside the scanners (they ride no edge).
It loses because the door is only reachable through the edge the umbrella owns.

**Consequences.** The door's pods carry the umbrella's own component labels
(name `aurelius-atlas`, component `operator-door`), so the keycloak and
observability charts can admit it by label the way 10.20 admits the MCP
server.

### DD-976. The admin listener terminates from the shared browser leaf

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** `admin.<domain>` joins the umbrella edge Certificate's dnsNames
instead of carrying its own Certificate, superseding the prototype's
dedicated `atlas-keycloak-edge-tls-admin`.

**Reason.** The door, not Keycloak, terminates the admin host: no issuer pin
and no Service-name SAN is involved, so the leaf that already carries the
other browser names fits, and one ACME order serves four names. The prototype
needed its own certificate only because the hand-applied shape predated the
chart's edge-issuer split.

**Alternatives.** A companion certificate like the keycloak one (DD-643). It
loses: that companion exists because Keycloak's leaf must carry private SANs
the public CA cannot mint. Nothing here needs a second root.

**Consequences.** Let's Encrypt counts names, and four precise names stay
inside the current limit. Turning the door off shrinks the order again.

### DD-977. The auth host answers its operator paths from the door

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** While the door is on, the auth HTTPRoute grows two prefix rules
(`/admin`, `/oauth2`) in front of the coarse `/` rule. This supersedes DD-285's
"the gateway deliberately does not duplicate path rules" for this listener
only, and extends CHT-30's per-listener route (one route, now three rules).

**Reason.** Keycloak's console URLs point at `admin.<domain>` (DD-982), yet
its OIDC endpoints must stay reachable on the sign-in host for customer
logins. Measured on atlas-dev: `hostname-admin` does not close `/admin/*` or
`/realms/master` on the frontend host, so the frontend needs its own gate for
the console paths. The door's own callback lives on `/oauth2` on every host.

**Alternatives.** Serve the console paths on the sign-in host unguarded (what
Java Atlas and 10.20 do). It loses R10. A second HTTPRoute for the same
listener works in GKE but breaks the CHT-30 route-per-listener contract and
the route tests' join.

**Consequences.** The route is no longer coarse for this one listener, and
`test__one_route_per_listener_with_one_backend` pins the door-off shape while
a door-on test pins the rule order. GKE merges prefix rules by specificity
(longest prefix first), and the chart emits the door rules before the catch-all
so the order matches on any implementation.

### DD-978. The door carries one health check, not two listener checks

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** When the door serves the o11y and admin listeners, the
per-listener HealthCheckPolicy loop skips both, and the door template renders
one HTTP `/ping` policy for the door Service (no fixed port, so each container
answers on its own). `global.gateway.healthCheck.paths` keeps its five user
keys; `paths.admin` is not a key a stock render needs.

**Reason.** DD-653's rule is "the LB declares a backend healthy exactly when
its own pod is", and a HealthCheckPolicy targets a Service. Behind the door the
backend pod is the proxy: Grafana's `/api/health` is unreachable through an
authenticated proxy, and `/ping` is the proxy's own unauthenticated readiness
answer. One Service carries both door ports, so one check covers both
listeners; two listener checks with identical config would double the probe
load on one pod for no extra signal.

**Alternatives.** Keep the loop and give it `paths.admin` plus a port override
— it renders two identical policies. Make the user change `paths.o11y` when
enabling the door — two coupled knobs that must move together is the mistake
charts exist to prevent.

**Consequences.** The healthchecks template gains one skip condition (backend
is the door Service) and one rendered policy. A deployment that swaps only one
listener's backend (door off, o11y on) still gets its listener check — the skip
is by backend, not by flag.

### DD-979. One proxy pod trusts both roots

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** Both door containers mount `<release>-backend-ca` and start with
`--provider-ca-file=/etc/oauth2-ca/ca.crt` and
`--use-system-trust-store=true`.

**Reason.** The console door dials Keycloak over its private-CA serving
certificate; both doors dial Entra over a public certificate. Verified on
atlas-dev: with only the file the public leg fails, with only the system store
the Keycloak leg depends on container-bundled trust, and the flag pair gives
both explicitly. `provider-ca-file` applies to the OIDC issuer leg, and
`use-system-trust-store` keeps the public roots in play.

**Alternatives.** `--ssl-upstream-insecure-skip-verify`. It loses: it disables
verification of the backend hop entirely, which is exactly the credential-
adjacent hop worth verifying.

**Consequences.** The mount renders only when the gateway renders that
ConfigMap (DD-652). A BYO-CA deployment that names its own ConfigMap sets the
existing `global.gateway.backendCA.configMapName` value, and the door follows
it for free.

### DD-980. The door's cookie secret is generated and preserved

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** `<release>-operator-door` carries `client-secret` only from
values (fail when empty) and `cookie-secret` by the lookup-first /
values-override / `randAlphaNum 32` rule of `secret-elasticsearch.yaml`. Both
are mounted as files and consumed via `--*-secret-file`.

**Reason.** The client secret is an Entra credential the chart cannot mint
(same posture as `secrets.adminClient` when operators BYO). The cookie secret
signs the proxy's session cookie and nothing else: operators do not need to
supply it, and a fresh value on every upgrade would log every operator out and
invalidate in-flight callbacks (the DD-287 preserve rule exists for exactly
this).

**Alternatives.** Require both (loses to operator effort for no trust gain).
Store the cookie secret in the same Secret the door's client secret comes from
(loses: one value key would then mean "provide both or neither").

**Consequences.** `helm template` (no cluster) renders a fresh random cookie
secret each time; the contract tests assert the key exists, not its value.

### DD-981. The door dials its IdP over public 443 with its own egress allow

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** The door pods get one chart-rendered egress allow: TCP 443 to
`0.0.0.0/0` except private and link-local ranges — CHT-159's Grafana
plugin-catalog shape, door pods only. DNS and same-namespace egress ride the
namespace blanket (CHT-154/155).

**Reason.** 10.19's deny-all-egress (CHT-153) drops the door's token exchange
and discovery calls to `login.microsoftonline.com` the moment a CNI enforces
policies. The prototype carried this in a hand policy; a chart that shipped
the door without it would render a door that works only where policies are
off.

**Alternatives.** Widen `networkPolicy.egress.allowExternal` per deployment.
It loses: it is a user knob, and a door that needs it is a door whose default
install is broken.

**Consequences.** The door is the second chart-owned public egress leg (after
Grafana's plugin catalog). Both are named in the runbook's egress section.

### DD-982. `KC_HOSTNAME_ADMIN` becomes a chart value, and `KC_HOSTNAME` becomes a URL

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** The keycloak chart gains `hostnameAdmin` (default "" →
`admin.<global.domain>` when the umbrella passes a gateway-managed host, else
off). When it resolves and differs from the sign-in host, the StatefulSet
renders `KC_HOSTNAME=https://<host>` and
`KC_HOSTNAME_ADMIN=https://<hostnameAdmin>`. When it stays empty, `KC_HOSTNAME`
renders the bare host exactly as before (CHT-170).

**Reason.** Verified on atlas-dev: Keycloak 26.7 requires `KC_HOSTNAME` as a
full URL when `KC_HOSTNAME_ADMIN` is set, and the issuer keeps reading
`https://auth.<domain>` — the console URLs, not the tokens, move to the admin
name. Rendering the URL form only in the admin pair keeps every existing
deployment's env byte-identical.

**Alternatives.** The proxy rewrites `X-Forwarded-Host` per path on the sign-in
host (no Keycloak change). It loses: the console's own absolute URLs (the
callback, the base href) follow the host header, and rewriting it per path
inside one listener is the same routing the door already does — with more
moving parts.

**Consequences.** The umbrella passes `atlas-keycloak.hostnameAdmin` from
`global.hosts.admin.host`. Operators who enable the host later must know the
Keycloak issuer does not change but its console URLs do (runbook). The
realm's client redirect URIs are unaffected — they pin the sign-in host.

### DD-983. Brute force moves into the master realm asset

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** `infra/keycloak/import/master.json` (and the chart's byte-copy,
CHT's contract test) carries `bruteForceProtected: true`, `failureFactor: 5`,
`waitIncrementSeconds: 900`, `maxFailureWaitSeconds: 3600`,
`minimumQuickLoginWaitSeconds: 300`, `permanentLockout: false`.

**Reason.** The master realm signs operators into the console. The door checks
a company identity, but a company identity whose password is brute-forceable
is one lock (an operator's own), so the vendored surface keeps its own rate
limiter. Applied to atlas-dev through the admin REST (2026-12-19); the asset
edit makes it survive a rebuild — re-import does not overwrite a live realm
(IGNORE_EXISTING), so this only lands on fresh installs.

**Alternatives.** Rely on Entra's own lockout. It loses: the Keycloak master
login is a second password nobody rate-limits, and it is the one that reaches
realm management.

**Consequences.** Existing clusters keep whatever they have until an operator
applies it (runbook note). The customer realm already carries the setting from
its import.

### DD-984. Entra is the default identity source, values keep the door generic

- **Status:** Proposed
- **Increment:** 10.21
- **Date:** 2026-12-19

**Decision.** `operatorDoor.provider` defaults to `entra-id` with the tenant
pinned, and the provider-specific flags the prototype proved (group gate by
object id, email-domain allow-list, `User.Read` scope, S256) are values. The
chart ships no Keycloak-based door anymore (the prototype's Keycloak client
and group are retired on atlas-dev).

**Reason.** R10 requires the door's identity source to stay separate from the
tokens Keycloak mints for customers. A door that authenticates against the
surface it guards fails that requirement the moment the console leaks. Entra
is what the platform team runs, and its group claim is the org's source of
truth for "operator".

**Alternatives.** Keep Keycloak as the door's provider (what the first
prototype did). It loses R10 and puts a customer-credential outage in front of
the operator console. Generic oauth2-proxy values without defaults: it loses
to the runbook's job of a working default.

**Consequences.** The Entra app registration (redirect URIs per host, group,
delegated `User.Read` + `GroupMember.Read.All`, user-consent on first login)
is a runbook prerequisite; the chart cannot create it. A deployment that
prefers another OIDC provider sets the values and drops the group-object-id
assumption by supplying its own `allowedGroups` claim values.
