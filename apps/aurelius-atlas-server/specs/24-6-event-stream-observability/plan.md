# Plan: 24.6 Event stream observability

Spec: `spec.md` · Design: `design.md` · Status: approved for implementation

The 24.6 specification and design records are the approved implementation inputs. The user explicitly
requested implementation after their creation. No additional design decision is required.

## Tasks

1. **Server logs and metrics.** Add the structured publication log and fixed-label OTel counters
   for publication, delivery, dropped streams, listener failures, and reconnects. Test log privacy
   and metric behavior (EVT-01, EVT-02, EVT-06).
2. **Browser telemetry.** Inject `AURELIUS_METER` optionally into `RealtimeService`. Count
   connections, valid events, reconnects, malformed events, and resynchronizations without entity or
   tenant labels. Preserve telemetry-off and teardown behavior. Test EVT-03 and EVT-06.
3. **Redis exporter and OTLP puller.** Add an authenticated exporter and metrics puller to development
   and Helm deployments. Share the existing Redis password through environment or Secret wiring.
   Export metrics to the collector over authenticated OTLP and add network-policy admits that do not open
   Redis itself. Test EVT-04, EVT-05, and EVT-06.
4. **Documentation and verification.** Update directly related project and observability documentation.
   Run focused tests, lint, typecheck, chart tests, and live development-stack checks.

## Acceptance

The increment is complete when server and browser counters appear in Prometheus after a write and stream reconnect,
Redis exporter metrics are visible, and all focused tests and chart checks pass. No entity contents, GUIDs, users,
tenant metric labels, channels, URLs, or credentials enter telemetry.
