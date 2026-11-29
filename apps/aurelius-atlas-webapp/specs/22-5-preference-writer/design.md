# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). The
[rules](../../../../docs/architecture/conversion/design-log.md#rules) of the
design log apply: an accepted entry is never edited except its status line, and
a changed decision is a new entry that supersedes the old one.

## DD-927. The seam is guarded by a scan, not a change

- **Status:** Proposed
- **Increment:** 22.5
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** The persistence seam (`settings/user-preference.ts`) keeps its
shape. It already reads and writes every app preference, and no other file under
`apps/aurelius-atlas-webapp/src` calls `localStorage` or `sessionStorage`. This
increment adds a test that walks the source tree and names any file that breaks
that (THM-01). The plan's "wrap the library service" and "app-side theme owner"
do not land, because there is nothing left to wrap in the app (DD-928).

**Why.** The plan read the codebase before the increment and listed three
breaks. Re-reading it shows all three are one service in the UI library, not in
the app. The app already conforms to the seam's stated rule. A scan is the
cheapest guard that keeps it true, because the rule is a fact about the whole
tree, and a unit test over one owner cannot see the next file someone adds. The
scan matches `app.config.spec.ts`'s APC-07 guard (no hand-written `updateToken`),
the house pattern for a structural rule a unit test cannot express.

**Considered and rejected.** _Add the rule to `check-webapp-purity.sh`_ — the
plan's own scope rule states that no increment before 22.6 changes that gate, so
that gate stays for 22.6's naming work. A scan in a spec file enforces the seam
without touching it. _Leave the rule unguarded_ — the seam's comment states a
rule nothing proves. The finding is exactly such a comment, so an unguarded
comment repeats it.

## DD-928. The theme owner keeps its raw write in the UI library

- **Status:** Proposed
- **Increment:** 22.5
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `DarkModeService` stays in the UI library, keeps writing
`data-theme` itself, and keeps storing the bare word `dark` or `light`. The plan
offered two shapes, and this is the second: record the exemption. The seam's
comment names the theme owner as the one exception, and the library's
`AGENTS.md` names it with its reason (THM-02).

**Why.** `persisted()` stores JSON, so a wrapped theme write would store `"dark"`
with quotes. The pre-render in `index.html` reads the stored value before Angular
runs and compares it against the bare word `dark`. CSP allows that script only by
its hash (CHT-112), so the script cannot switch to `JSON.parse` without a hash
change in three pinned copies. A dark user would flash the light scheme on every
load. The cost the plan asked to weigh is a visible defect, so the wrap loses.
The exception belongs in the app, not in the library, because the library ships
the theme for any host and the raw key is a platform fact, not a UI fact.

**Considered and rejected.** _Wrap the library service in an app owner that
persists through `persisted()`_ — it stores JSON, and the pre-render reads the
raw word (above). It is the plan's first shape and it breaks SPL-04. _Move the
service into the app_ — the toggle and its stories ship from the UI library, and
the plan keeps the owner there. The move is larger and the raw write stays.
_Change the pre-render to `JSON.parse` and re-pin the CSP hash_ — it re-opens
the hash contract in three files and the chart, for no gain the exemption does
not already give.

## DD-929. The tenant key stays in the seam and is named a session fact

- **Status:** Proposed
- **Increment:** 22.5
- **Date:** 2026-11-29
- **Supersedes:** –

**Decision.** `TENANT_KEY` keeps its key `aurelius-atlas.session.tenant` and its
place beside the preferences in the seam. Its comment says it stores the tenant
the browser last signed in to, and that it is a session fact, not a preference
(THM-03).

**Why.** The plan states the tenant alias sits in the same channel and keeps it
there. A rename would churn the settings surface, and `tenancy.ts` reads and
writes it through the seam already, so the seam rule (THM-01) holds without
moving it. The finding is about who writes storage, not where a key is declared.
Naming it a session fact answers the reader who wonders why a setting file names
a session value.

**Considered and rejected.** _Move `TENANT_KEY` out of the seam_ — it would
either duplicate the storage read/write or add a second storage module, which is
what THM-01 forbids. _Rename it away from the settings prefix_ — the key already
carries the `.session.` segment, so the name states the fact, and a rename churns
the surface for nothing.
