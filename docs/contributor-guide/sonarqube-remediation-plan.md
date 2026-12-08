# SonarQube remediation plan

This plan lists every open SonarQube issue across the 27 bound projects and groups them into a small
number of fixes. It reads the current SonarQube Cloud data, so a future run must refresh the counts. The
work is mostly mechanical: four rules carry 72 percent of the total. A reader can pick one work package,
finish it, and move to the next without touching the others.

!!! NOTE

    The data comes from SonarQube Cloud for the organization `aureliusenterprise` on 2026-12-08, branch
    `main`. Counts move as CI runs. Re-run the collection steps in "How to refresh" before each planning
    pass.

## What the audit found

The org holds 363 open issues, 0 open security hotspots, and 0 dependency risks. Every project passes its
quality gate, so nothing blocks a merge today. The 363 break down as follows.

| Category      | Count | Shape of the work                                 |
| ------------- | ----- | ------------------------------------------------- |
| Code smell    | 360   | Small, mechanical edits in tests and service code |
| Vulnerability | 3     | One stale package in three images (see WP-1)      |

By severity: 5 BLOCKER, 50 CRITICAL, 195 MAJOR, 113 MINOR. By language: Python carries 325, TypeScript 24,
CSS 7, HTML 4, and the 3 vulnerability findings come from an external tool (Trivy). Seven projects
(db-scanner, kafka-scanner, mcp, observability, parity, quality, quality-scanner) are already at zero.

## The four big buckets

Four rules account for 261 of the 363 issues. Fix these four and the backlog drops to 102. Each has one
repeated edit shape, so a single contributor can clear a bucket in one sitting.

| Rule           | Count | Fix in one sentence                                                           |
| -------------- | ----- | ----------------------------------------------------------------------------- |
| `python:S5778` | 134   | Keep exactly one call that can throw inside each `pytest.raises` block        |
| `python:S7503` | 68    | Remove the `async` keyword from a function that never awaits                  |
| `S3776`        | 37    | Split a complex function into named private helpers (33 Python, 4 TypeScript) |
| `python:S6353` | 22    | Write `\d` instead of `[0-9]` in a regular expression                         |

### `python:S5778` (134 issues)

The rule fires when the body of a `with pytest.raises(...)` block holds more than one call that can throw.
Any of those calls could satisfy the `raises` check, so the test can pass without exercising the call it
means to test. The message reads "Refactor this exception test to have only one invocation possibly throwing
an exception."

Before, in `apps/aurelius-atlas-server/tests/test__aurelius_atlas_server_tenant_people.py:424`:

```python
    with pytest.raises(ProvisioningError, match="names no password for jane"):
        await command("user", "acme", "add", "jane", "--passwords-from", passwords_file(tmp_path, {}))
```

Two calls can throw inside the block: `command(...)` and the `passwords_file(...)` that builds its argument.
The fix builds the argument before the block, so only the call under test stays inside:

```python
    path = passwords_file(tmp_path, {})
    with pytest.raises(ProvisioningError, match="names no password for jane"):
        await command("user", "acme", "add", "jane", "--passwords-from", path)
```

The same shape repeats across all 134 sites: a helper call or a constructor sits in the block's one
statement, next to the call under test (`query(...)` beside `read_params(...)`, a constructor beside a method
call). Move the support call above the `with` line. The work concentrates in `aurelius-atlas-core` (53),
`aurelius-atlas-server-client` (22), and `aurelius-atlas-model` (20).

### `python:S7503` (68 issues)

The rule flags a function declared `async def` that contains no `await`. Remove the `async` keyword, then make
sure that every caller drops its `await`. Most sites sit in `aurelius-atlas-core` (44) and
`aurelius-atlas-store-es` (22), which are test helpers and fakes.

!!! WARNING

    Removing `async` changes a caller's contract. Run that project's tests after each change. A test that
    calls the helper with `await` fails once the keyword is gone.

### `S3776` cognitive complexity (37 issues: 33 Python, 4 TypeScript)

The rule flags a function whose cognitive complexity passes 15. The house fix extracts named private helpers
until each piece falls under the limit. Do not add a `# noqa` or `NOSONAR` to hide it. The worst cases need
real decomposition: `aurelius-atlas-core/tag_propagation.py:206` sits at 30, and the webapp's
`audit-details.ts:207` sits at 36. The four TypeScript cases all sit in the webapp.

### `python:S6353` (22 issues)

The rule asks for the concise character class in a regular expression: `[0-9]` becomes `\d`. All 22 sit in
compiled patterns that port Java parsers, in `aurelius-atlas-typesystem` (21: `java.py`, `date_type.py`,
`classification_type.py`) and `aurelius-atlas-dsl/atlas_dsl.py` (1).

!!! WARNING

    `\d` matches Unicode digits while `[0-9]` matches ASCII only, and these patterns must keep Java's
    ASCII-only behaviour. Pair each swap with the `re.ASCII` flag so the accepted input stays identical.

## Work packages

The seven packages cover all 363 issues. Each is one pull request that stays under the increment size limit.
They run independent of each other, so pick by priority, not sequence. WP-6 and WP-7 each split by project so
no single pull request crosses the limit.

| Package | Scope                                             | Issues | Priority |
| ------- | ------------------------------------------------- | ------ | -------- |
| WP-1    | Fix the stale certifi package in three images     | 3      | Highest  |
| WP-2    | Fix the BLOCKER issues                            | 5      | High     |
| WP-3    | Clear `python:S5778` across the Python libs       | 134    | High     |
| WP-4    | Clear `python:S7503` (async with no await)        | 68     | Medium   |
| WP-5    | Reduce `S3776` complexity, Python then TypeScript | 37     | Medium   |
| WP-6    | Clear `python:S6353` (regex character classes)    | 22     | Medium   |
| WP-7    | Clear the small rules, one judgement per site     | 94     | Low      |

### WP-1: the certifi vulnerability (3 criticals)

Three images (data2model, lineage-model, validate-entity) ship `certifi` 2026.7.22, which carries the
advisory GHSA-6q48-6c7w-9gw2: the bundle includes emSign root certificates whose intermediate keys leaked.
The patched release is 2026.10.18.

The fix is a rebuild, not a code change. The lockfile `uv.lock` already pins certifi 2026.10.23, which is
newer than 2026.10.18. Each image builds its virtual environment with
`pip install --only-binary :all: --target=./ ./*.whl` inside the Dockerfile, so a stale base layer or an old
transitive pin can leave the old copy in place. Rebuild the three images and make sure that the scan reads
the fresh one. If the old version survives the rebuild, add a certifi floor to the app constraints and run
`uv lock --upgrade-package certifi`.

### WP-2: the BLOCKER issues (5)

Four are quick; one needs a decision.

| Rule               | Count | Fix                                          |
| ------------------ | ----- | -------------------------------------------- |
| `typescript:S2699` | 4     | Add a real assertion to a test that has none |
| `python:S1845`     | 1     | Close as a false positive (see the callout)  |

The four `S2699` cases are tests with no assertion at all, all in the webapp: two in
`history-tab.component.spec.ts` and two in `details.component.spec.ts`. Open each file, read what the test
sets up, and add the assertion the name promises.

!!! WARNING

    `S2699` is BLOCKER and blocks the pull-request check. A test with no assertion proves nothing. Make sure
    the new assertion fails against broken code before you keep it.

The one `python:S1845` case is a false positive. In `libs/python/aurelius-atlas-model/aurelius_atlas_model/typedef.py:360`,
the `category` property mirrors the `CATEGORY` class variable on purpose. The property is a `@computed_field`
and sets the `category` key on the wire, which Atlas requires (TDM-04). Renaming it breaks the contract.
Close it as **Won't Fix** with a comment that names the wire key, or add a `# NOSONAR` on that line.

### WP-3 to WP-7: the mechanical buckets

Run one project at a time so the diff and the test run stay small. For each package, fix the whole rule in
one project, run `uv run pytest <project>`, then commit. The per-project table in the next section tells you
where to start.

## Where the issues sit

The 17 projects that hold issues, ordered by count, with the top three rules each.

| Project (under `aureliusenterprise_`) | Total | Top rules                               |
| ------------------------------------- | ----- | --------------------------------------- |
| aurelius-atlas-core                   | 153   | S5778 (53), S7503 (44), S3776 (25)      |
| aurelius-atlas-store-es               | 37    | S7503 (22), S5778 (8), S3776 (2)        |
| aurelius-atlas-typesystem             | 35    | S6353 (21), S3776 (4), S1172 (4)        |
| aurelius-atlas-model                  | 25    | S5778 (20), S3415 (2), S8997 (1)        |
| aurelius-atlas-server-client          | 23    | S5778 (22), S7632 (1)                   |
| aurelius-atlas-webapp                 | 20    | S3776 (4), S2699 (4), S7778 (2)         |
| aurelius-atlas-server                 | 13    | S5778 (8), S7503 (2), S3415 (2)         |
| aurelius-atlas-data2model-client      | 11    | S5778 (8), S3776 (1), S125 (1)          |
| aurelius-atlas-ui                     | 10    | css:S4667 (3), S7761 (2), Web:S6819 (2) |
| aurelius-atlas-validate-entity-client | 7     | S5778 (7)                               |
| aurelius-atlas-lineage-model-client   | 7     | S5778 (7)                               |
| aurelius-atlas-data2model             | 5     | S1192 (3), S3776 (1), certifi (1)       |
| aurelius-atlas-data-access            | 4     | S6551 (2), S6582 (1), S4782 (1)         |
| aurelius-atlas-otel                   | 3     | S5713 (3)                               |
| aurelius-atlas-lineage-model          | 3     | S7632 (1), S1192 (1), certifi (1)       |
| aurelius-atlas-dsl                    | 2     | S6353 (1), S3415 (1)                    |
| aurelius-atlas-auth                   | 2     | S108 (2)                                |
| aurelius-atlas-validate-entity        | 1     | certifi (1)                             |
| aurelius-atlas-trace                  | 1     | S3358 (1)                               |
| aurelius-atlas-brand                  | 1     | css:S4666 (1)                           |

The remaining seven projects hold zero issues: db-scanner, kafka-scanner, mcp, observability, parity,
quality, and quality-scanner.

## The small rules (WP-7)

After the six packages above, 94 issues remain in rules with 13 or fewer each. These need a judgement per
site, not a sweep. Three subgroups make most of them.

- **Delete dead code (18):** `python:S1172` unused parameters (7), `css:S4667` empty stylesheets (3),
  `python:S108` empty blocks (2), `css:S1874` deprecated CSS (2), `python:S125` commented-out code (1),
  `css:S4666` empty rule (2, one in brand and one in ui), `Web:AvoidCommentedOutCodeCheck` (1).
- **Name a constant (8):** `python:S1192` duplicated string literals, concentrated in
  `aurelius-atlas-data2model/extract.py` and `aurelius-atlas-core/testing/entity_samples.py`.
- **Read and decide (68):** the rest, led by `python:S3358` nested ternaries (13), `python:S3415` mixed
  assertion styles (7), `python:S5713` test imports (6), `python:S7504` (4), and `python:S8997` and
  `S5869` at (3) each, down to the single-instance rules.

Do not batch these blind. Read each one, then either fix it or record why it stays.

## How to refresh

The audit used the SonarQube REST API with a user token. The token lives in each project's decrypted
`.env`. To repeat:

1. Run `npx nx decrypt <project>` to write the plaintext `.env` from `.env.enc`. The `.env` file is gitignored.
2. Read `SONAR_TOKEN` from that `.env` into a shell variable. Do not print the token.
3. Call `https://sonarcloud.io/api/issues/search` and `api/hotspots/search` per project key, then aggregate
   the JSON with `jq`.

The project keys follow the pattern `aureliusenterprise_<directory-name>`. The `.sonar-config.json` file at
the repository root lists the same 27 keys and paths.

## Definition of done

A package is done when the project's SonarQube issue count drops by the package's count and its tests pass.
Run `npx nx test <project> -c ci` for Python, and `npx nx test <project>` for TypeScript, before opening the
pull request. The quality gate stays green throughout, so no package blocks the team while it is in review.
