# 16.9b The admin menu's Search ranking tab

- **Status:** planned
- **Pull request:** pending
- **Records:** relies on RNK-01 to RNK-07 and HYB-01 to HYB-05 (16.9a), DD-1068, DD-1070, APN-03 (7.71), and the
  admin tab pattern of 7.73 (TAL-02 to TAL-05)

## Scope

A new tab in the admin menu lets a tenant's administrator see and change the tenant's ranking factors
(16.9a), so they can tune what a hybrid search puts first.

| Carrier                                                                                     | What lands                                                              |
| ------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `libs/angular/aurelius-atlas-data-access` (`lib/aurelius/search-ranking.service.ts`)        | The client of `GET`, `PUT` and `DELETE /api/aurelius/v1/search/ranking` |
| `apps/aurelius-atlas-webapp/src/app/admin/` (`search-ranking-tab.component.*`, its store)   | The tab, its form and its store                                         |
| `apps/aurelius-atlas-webapp/src/app/atlas-roles.ts`, `routes.ts`, `admin-page.component.ts` | The gate, the route and the tab entry                                   |
| Unit specs next to each file; one Playwright interaction                                    | Each rule id below                                                      |

| Not delivered                                    | Where                                    |
| ------------------------------------------------ | ---------------------------------------- |
| The ranking itself and the routes                | 16.9a                                    |
| A preview of a query ranked with unsaved factors | A later increment, with its server route |

## Semantics

| Id     | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RKW-01 | The admin menu shows a **Search ranking** tab at `/admin/search-ranking` to a person whose token holds `atlas-admin`: with tenancy on, the tenant's `/atlas-admin` group, read as the other admin gates read tenant roles; an operator outside the operator organization does not see it. The route's guard sends anyone else to the search page. The Admin button and `/admin` count the tab among the tabs a person may use (`canUseAdmin`, APN-03); the `/admin` home opens it when it is the only one. |
| RKW-02 | The tab loads the factors with `GET /api/aurelius/v1/search/ranking` (RNK-03). It shows one section for the type tiers and one for the balance with meaning. A failed load shows the server's message and a retry action, and no form.                                                                                                                                                                                                                                                                     |
| RKW-03 | The tier section has one row per tier, 1 to 4. Each row shows the tier's multiplier as an editable number with a slider, and the type names RNK-03 lists for that tier, each by its display name (the type display the search page uses).                                                                                                                                                                                                                                                                  |
| RKW-04 | The balance section edits `textWeight`, `exactNameBonus`, `semanticWeight`, `semanticCandidates` and `semanticMinimum`. Each field has a short help text that says what the factor does in HYB-02 to HYB-05's terms.                                                                                                                                                                                                                                                                                       |
| RKW-05 | Each field shows its default from RNK-03's `defaults` next to it, and marks a value that differs from the default. Each field is checked against RNK-02's bounds as it is edited (`semanticCandidates` a whole number), and an out-of-bounds value is named at the field and disables saving.                                                                                                                                                                                                              |
| RKW-06 | **Save** sends the whole set with `PUT` (RNK-04) and is enabled only while the form differs from the stored factors and every field is valid. On success the form takes the answer's factors and a confirmation says that searches use them within 30 seconds (RNK-07). A refusal shows each of the server's messages and keeps the edits.                                                                                                                                                                 |
| RKW-07 | **Reset to defaults** asks for confirmation, then sends `DELETE` (RNK-05), and the form takes the answer's factors. **Discard changes** restores the stored factors without a request.                                                                                                                                                                                                                                                                                                                     |
| RKW-08 | Leaving the tab, or the admin menu, with unsaved changes asks for confirmation first: a `canDeactivate` guard on the route, and the browser's own prompt when the page is closed or reloaded.                                                                                                                                                                                                                                                                                                              |
| RKW-09 | The tab's texts are localized like the other admin tabs (`$localize`, ids under `admin.searchRanking.*`), and every field has a label that names it.                                                                                                                                                                                                                                                                                                                                                       |

## Java origin

Not a port. Apache Atlas 2.4.0 has no ranking settings; the admin menu is Aurelius's own (7.71).

## Deviations

None.

## Acceptance

- Vitest specs:
    - the gate and the home guard (RKW-01);
    - the load, failure and retry (RKW-02);
    - the tier rows (RKW-03);
    - the validation and the defaults (RKW-04, RKW-05);
    - save, refusal, reset and discard (RKW-06, RKW-07);
    - the leave guard (RKW-08);
    - the data-access service's three calls.
- One Playwright interaction in the webapp's e2e suite, against the real server: an administrator
  raises tier 2's multiplier, saves, reloads the tab and sees the saved value; then resets to the
  defaults.
- `nx test aurelius-atlas-webapp -c ci`, `nx test aurelius-atlas-data-access -c ci` and
  `nx e2e aurelius-atlas-webapp` pass.
