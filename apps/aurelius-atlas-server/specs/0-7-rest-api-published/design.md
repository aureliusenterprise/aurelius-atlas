# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1029. The docs site carries a committed OpenAPI document, checked against the routes

- **Status:** Proposed
- **Increment:** 0.7
- **Date:** 2026-12-16
- **Supersedes:** none

**Context.** The server's routes already declare their bodies and answers (DD-556), but the document is
served only in development (SRV-08, DD-363). A reader of an installation, or someone writing a client
for one, has no list of the endpoints without starting a dev server.

**Decision.** The document is generated from the server's routers into
`docs/api-reference/apps/` and committed, with Markdown tables of its operations that the REST API page
includes. A unit test compares both with what the routes give.

1. **Committed, not built at publish.** The three publish workflows and CI's strict docs build would each
   need the server's environment to build it. A committed file is reviewed in the pull request that
   changes a route, and the test names the command that refreshes it.
2. **Compared by content.** Prettier sorts the JSON's keys and aligns the tables, so the test compares the
   parsed document and the table cells, not the bytes.
3. **Version 2.4.0.** The document states the Apache Atlas REST API it keeps. The package version would
   change at every release without a route changing, and leave the committed copy stale.
4. **Servers and sign-in in the published copy only.** The dev spec is unchanged; the published one adds
   the servers and the bearer scheme a client of an installation needs.
5. **No viewer on the site.** Swagger UI or Redoc would load a third-party script on the docs site. The
   page links the file, which any OpenAPI viewer opens.

**Alternatives.**

- Serve the spec in production behind sign-in: it reopens the surface SRV-08 closed, for a reference that
  does not depend on an installation.
- Generate the document in the publish workflows: no file to keep current, but nothing reviewable and three
  workflows to change.
- A docs plugin that renders the spec: one more build dependency, and a script on every page.
