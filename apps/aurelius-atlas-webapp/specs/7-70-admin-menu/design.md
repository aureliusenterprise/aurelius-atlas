# Design decisions

The `DD-NNN` entries of the increment specified in [`spec.md`](./spec.md). Their
[rules](../../../../docs/architecture/conversion/design-log.md#rules) still apply: an accepted entry is
never edited except its status line, and a changed decision is a new entry that supersedes the old one.

## Entries

### DD-1030. An Admin button left of the gear opens the admin pages, shown to whoever may use one

- **Status:** Proposed
- **Increment:** 7.70
- **Date:** 2026-12-18
- **Supersedes:** none (amends CLD-04 in place: the Classifications entry moves out of the account menu)

**Context.** The Classifications overview was reached from the account menu (CLD-04, DD-1007), mixed in with
the person's own items: their tenant, signing out, their account. The pages that manage the tenant need a
place of their own, and more will follow (export and import for `atlas-admin`).

**Decision.** An Admin button in the header's utility group, directly left of the settings gear, opens a menu
of the admin pages. Its first entry is Classifications, which leaves the account menu.

1. **Shown to whoever may use an entry.** The button shows when the person may use at least one entry of the
   menu, by the entry's own role check, so it never opens onto nothing and never offers a page the server
   refuses. Today that is CLD-03's `atlas-classifications` or `atlas-types`. Showing it to `atlas-admin`
   alone was rejected: that role grants export, import, purge and audits on the server, not classification
   management, so a classification manager would lose the page and an `atlas-admin` would see an entry the
   server refuses.
2. **In the utility group.** The group sits in the brand bar and never collapses into the burger menu, so the
   button is one click away on every screen width, as the gear and the bell are.
3. **A Bulma dropdown opened by click.** The navbar's hoverable dropdown belongs in the navbar menu; in the
   brand bar, Bulma's touch layout would print it inline. The click-toggled `dropdown` is the pattern the
   section filter already uses (UIC-42), with its outside-click and Escape handling.
4. **A disclosure, not an ARIA menu.** The button carries `aria-expanded` and `aria-controls`, and the panel
   holds plain links. An ARIA `menu` promises arrow-key navigation the panel does not provide.

**Alternatives.**

- Keep Classifications in the account menu and add an Admin heading there: the admin pages stay hidden behind
  the person's name, and the menu keeps mixing the two kinds.
- An Admin page with links instead of a menu: one more navigation before every admin task.
