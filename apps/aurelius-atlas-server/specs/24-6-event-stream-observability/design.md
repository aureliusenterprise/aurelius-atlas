# 24.6 Design decisions

## Entries

### DD-1094. Event logs record publication metadata only

- **Status:** Proposed
- **Increment:** 24.6
- **Date:** 2027-01-02
- **Relates to:** EVT-01, EVT-06

**Decision.** Successful Redis publications emit one structured INFO log with tenant, operation,
GUID count, and receiver count. Logs omit GUIDs, entity contents, users, channels, URLs, and credentials.

**Reason.** Operators need to see that a committed change reached Redis without copying private entity
data into Loki.

**Alternatives.** Logging full events would expose GUIDs and tenant data. Logging only failures would leave
successful publication invisible.

**Consequences.** Publication volume can create log volume during bulk imports. Sampling is a later
concern if imports make it excessive.

### DD-1095. Event metrics use a fixed operational label set

- **Status:** Proposed
- **Increment:** 24.6
- **Date:** 2027-01-02
- **Relates to:** EVT-02, EVT-03, EVT-06

**Decision.** Server and browser event counters use fixed operation and outcome labels only. Tenant,
GUID, user, channel, URL, and credential labels are forbidden. Browser telemetry uses the existing meter
provider and telemetry gate.

**Reason.** Counts show delivery health without creating unbounded metric cardinality or exposing private
values.

**Alternatives.** Tenant labels would support tenant drill-down but create high cardinality and expose tenancy.
Logging every browser event would expose invalidation data.

**Consequences.** Operators can measure aggregate health but cannot drill into one tenant or entity from
metrics.

### DD-1096. Redis exporter metrics use authenticated scrape wiring

- **Status:** Proposed
- **Increment:** 24.6
- **Date:** 2027-01-02
- **Relates to:** EVT-04, EVT-05

**Decision.** Development and cluster deployments add a Redis exporter and a metrics puller with the Redis
password supplied through environment or Secret wiring. The puller scrapes only the exporter and exports over
authenticated OTLP; Prometheus receives those metrics and never scrapes Redis. Network policy permits the puller
to reach the exporter and collector, and the exporter to reach Redis.

**Reason.** Redis health becomes visible without exposing Redis to Prometheus or disabling authentication.

**Alternatives.** Unauthenticated exporter access would violate the password requirement. Application-side
Redis queries would add server code and expose channel-level data.

**Consequences.** Redis exporter credentials must be preserved across upgrades and supplied through the
existing Secret conventions.
