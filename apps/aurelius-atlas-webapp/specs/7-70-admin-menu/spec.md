# 7.70 The Admin menu

- **Status:** in review
- **Pull request:** [#557](https://github.com/aureliusenterprise/aurelius-atlas/pull/557)
- **Records:** DD-1030 (an Admin button left of the gear opens the admin pages, shown to whoever may use one;
  amends CLD-04 in place). Relies on CLD-03 and CLD-14 (who may manage classifications), CLD-22 (the overview
  opens in the `admin` outlet), SPL-01 and DD-166 (the settings gear and the utility group it sits in).

## Scope

The header gains an Admin button, directly left of the settings gear, that opens a menu of the pages that
manage the tenant. Its first entry is the Classifications overview, which moves there from the account menu.

What changes:

- **the button:** "Admin" with a wrench icon, in the header's always-visible utility group, left of the gear
  (ADN-01). It shows only to a person who may use at least one entry of its menu (ADN-02).
- **the menu:** a panel that opens and closes on the button, closes on a click outside, on Escape and when an
  entry is followed (ADN-04). Its one entry today is Classifications (ADN-03).
- **the account menu:** loses its Classifications entry, with tenancy on and off (ADN-03). Switch tenant,
  Dashboards, Account security and Logout stay.

This increment does not change:

- who may manage classifications, the overview, or its route guard (CLD-03, CLD-14),
- the server: the button reads the same roles the server checks,
- the Dashboards link, which stays in the account menu.

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADN-01 | The header shows the Admin button in its utility group, directly left of the settings gear: a native button labelled "Admin", led by a wrench icon hidden from assistive technology.                                                                                                                                                                                                                                                                           |
| ADN-02 | The button shows only while the person may use at least one entry of the menu; today that is the Classifications entry, so it shows for a token holding `atlas-classifications` or `atlas-types` in its tenant (with tenancy off, as client roles), CLD-03's reading. For anyone else the button and its menu are not in the page. An entry added later brings its own check.                                                                                  |
| ADN-03 | The menu's panel holds the entry "Classifications", a router link that opens the overview in the `admin` outlet over the current screen (CLD-22). The account menu no longer holds the entry: with tenancy on, Dashboards follows Switch tenant; with tenancy off, Account security leads the menu. **Superseded by 7.71 (APN-06, DD-1033):** the Admin link sits in the account menu and links to `/admin`; the header's utility group holds no Admin button. |
| ADN-04 | The button opens and closes the panel and marks the state in `aria-expanded`, naming the panel in `aria-controls`. A click outside the menu closes it, a click inside does not; Escape closes it and returns focus to the button; following an entry closes it. **Superseded by 7.71 (APN-06, DD-1033):** the dropdown menu is removed.                                                                                                                        |
| ADN-05 | The button's label is the dictionary key `shell.header.admin` ("Admin", "Beheer" in Dutch); the entry keeps `shell.header.classifications`.                                                                                                                                                                                                                                                                                                                    |

## Java origin

Not a port. Apache Atlas's dashboards have no Admin menu; the entry's earlier place, the account menu, was
Aurelius's own (CLD-04, DD-1007).

## Deviations

None against Apache Atlas.

## Acceptance

- `apps/aurelius-atlas-webapp/src/app/shell/header.component.spec.ts` asserts ADN-01 to ADN-05, with tenancy on
  and off. Run with `nx run aurelius-atlas-webapp:test -c ci`.
- `apps/aurelius-atlas-webapp/e2e/test__aurelius_atlas_webapp_classification_admin.py` reaches the overview
  through the Admin menu (ADN-01, ADN-03, ADN-04), and a reader sees no Admin button and no entry in the
  account menu (ADN-02, ADN-03).
