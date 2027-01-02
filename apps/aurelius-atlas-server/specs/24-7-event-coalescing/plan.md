# Plan: 24.7 Event coalescing

Spec: `../24-6-event-stream-observability/spec.md` · Design: `../24-6-event-stream-observability/design.md`

The user requested server-side coalescing with a configurable interval.
The pragmatic default is **100 ms**.

## Tasks

1. Add `AURELIUS_ATLAS_SERVER_EVENTS_COALESCE_MS` with a 100 ms default and validation that
   allows `0` to disable coalescing.
2. Buffer entity changes per tenant in `EventPublisher`, merging GUIDs into unique lists and
   preserving operation semantics.
3. Flush buffered events after the configured interval, on shutdown, and without blocking
   API writes or Redis failures.
4. Add focused tests for batching, operation merging, shutdown, disabled coalescing, and
   telemetry behavior.
5. Update the event specification, deployment documentation, and chart/environment examples
   as needed.

## Acceptance

Repeated updates within the interval produce one event per tenant with unique GUIDs. Delete and purge remain distinct.
A zero interval publishes immediately. Shutdown flushes pending events. Tests and lint/typecheck pass.
