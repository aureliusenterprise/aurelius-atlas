# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one. The webapp's three
entries of this increment are DD-918 to DD-920, in
[its own design record](../../../../../apps/aurelius-atlas-webapp/specs/22-3-view-cache/design.md).

## DD-915. The view cache stays in the library and gains its own injectable

- **Status:** Proposed
- **Increment:** 22.3
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `EntityViewCache` lives in this library beside the read door that
uses it. It is its own root-scoped injectable, not a private field of
`ViewEntityService`. The service keeps its public `view(guid)` and `evict(guid)`
and holds no map. This settles the plan's decision D2 in favour of the smaller
move.

**Why.** The library's rule is that it is a typed client, and a cache inside a
client breaks it — that is the finding. The fix does not need a move across a
project boundary, only a name: an injectable with the map is a policy object that
a reader can find, test, and clear, and the webapp can reach it for the sign-out
call without owning the map. Moving the cache to the webapp would leave the read
door unable to answer from memory on its own, and every later Aurelius door with
a cache would repeat that split.

**Considered and rejected.** _Keep the map inside the service_ — the finding is
that nobody can name or clear the cache, and a private field gives the webapp no
way to reach it at sign-out. _Move the cache to the webapp_ — the door's memory
is part of the door's contract (VDR-07: a crumb opened again in the session paints
without a request), so a webapp owner makes the service incomplete and its own
spec unprovable here. It also widens the diff from one project to two for no gain.
_Give every Aurelius service a shared cache base_ — two doors cache today, and a
third would arrive with its own answer shape. The cap and the order would become
generic code before a rule asks for it. _Let the cache watch the session and clear
itself_ — it pulls the auth client into a package whose peer dependencies are
Angular alone, and it hides the rule the finding says is invisible. `clear()` is
public, one call, and the webapp's sign-out path makes it (DD-918).

## DD-916. The cache keys on the guid, with no tenant or user prefix

- **Status:** Proposed
- **Increment:** 22.3
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `EntityViewCache` keys on the entity guid alone. It adds no tenant,
organisation, or user prefix to the key, and no per-person section to the map. The
sign-out clear (CCH-04) is what keeps one person's answers away from the next
person.

**Why.** The finding is stale answers across a session boundary, and the clear
closes it. A prefix would instead keep every person's rows for the life of the
page, because nothing would drop them. It would also make the fifty-view cap per
person, so a person who switches tenants three times holds one hundred and fifty
views under a rule that still says fifty (TNW-06, DD-635 makes a tenant switch a
sign-in, and today that navigation is the whole page).

**Considered and rejected.** _Key by tenant and guid_ — it answers a leak the
clear already answers, and leaves a bound nobody stated. _Namespace by user and
evict the old namespace at sign-out_ — that is the clear with an extra map to keep
in step. _Do nothing_ — it leaves CCH-04 unowned, which is the finding.

## DD-917. One tenancy client carries both Aurelius tenancy reads

- **Status:** Proposed
- **Increment:** 22.3
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The two reads of the server's tenancy routes (`routes/tenancy.py`)
live in one file of this library, `src/lib/aurelius/tenancy.service.ts`, with their
wire shapes in `atlas-tenancy.ts`. `TenancyService.readDashboards()` is the
injectable method for the read behind the guard (TDL-08). The read that runs before
sign-in is the library function `loadTenancyAnswer()` (TNW-02, DD-919). The webapp
keeps the meaning of the answer: its own `parseTenancy`, token, and start-up rule
stay in `tenancy.ts`.

**Why.** Both routes are one feature of the server, so one client file matches one
contract, the way `GlossaryService` covers all of `GlossaryREST`. The difference
between the two reads — one carries a bearer token and one must not — belongs to
the caller and the interceptor, not to the route. Keeping the validation in the
webapp keeps this a typed client: it composes the URL and sends the `GET`.

**Considered and rejected.** _Put both reads on `AdminService`_ — that service is
the twin of Atlas's `AdminREST` (ADM, AAC), and these are Aurelius routes under
`/aurelius/v1`, which this library keeps in its own folder. _Put them on
`ViewTypesService`_ — the view family is ADR 064's read doors for entities and
types, and a tenancy answer is a deployment fact, not an entity view. _Move the
validation here too_ — the library would export the webapp's policy type and token
for one caller, and a start failure would name a library error where the message
belongs to the bootstrap (TNW-02, SHL-02).
