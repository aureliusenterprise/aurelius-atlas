# 073\. Unreviewed code never reaches a secret

- **Status:** Proposed
- **Date:** 2026-12-01
- **Deciders:** Aurelius Enterprise

## Decision

**A secret is released to a build only after a human approved the code that build runs.** The pipeline may hold a secret, but it may not hand it to code that no person reviewed. On the self-hosted build pool, the jobs that receive a secret run behind a required reviewer: a pull request pauses until a maintainer approves that run, and only then does the secret reach the runner.

This does not replace the storage rule ([008](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/008-secrets-never-in-plaintext/index.md>)) or the owner rule ([028](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/028-operational-secret-handling-has-a-named-owner/index.md>)). It adds the boundary they both assume: who may hold a secret, and when. The checks that need no secret stay automatic. The boundary applies only to the jobs that hold one.

## Context

The pipeline builds and tests code on runners the organisation operates, because the work needs privileged containers and a warm toolchain cache ([self-hosted CI](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/self-hosted-ci/index.md>)). Those runners mount the whole repository and run with elevated permissions. To test and analyse, several of them decrypt the repository's configuration, using one key that opens every encrypted secret file.

That arrangement makes two different things share one trust boundary. Unreviewed code from a pull request runs on the same privileged runner that holds the key to every secret in the organisation. A fork is already blocked, and a mistake in that one block gives a pull request the key. The published images do not have this problem: they build elsewhere, on hosted runners, and never receive the key. The organisation separated the signing key from the build path. The configuration key was never given the same line.

This is a live finding (FND-014), due 2026-12-18, not a theoretical concern. The key was reachable from unreviewed code until now, so the decision that closes it also has to say what happens to the value that was exposed.

## Requirements

Any acceptable arrangement must deliver:

|  | Requirement |
| --- | --- |
| **R1** | **Unreviewed code cannot read a secret.** A pull request's build does not receive a secret until a person approved it. |
| **R2** | **The cheap loop stays automatic.** Checks that need no secret run on every change with no approval. |
| **R3** | **The boundary is auditable.** Every release of a secret to a build leaves a record naming who approved it. |
| **R4** | **Reviewers are the people who already own the secret.** The approval is not a new role. |
| **R5** | **A fork stays locked out.** No pull request from outside the repository reaches a runner or a secret. |
| **R6** | **The exposed value is burned.** The decision covers the key that was reachable, not only the future. |

## Alternatives

- **Do nothing more than the existing fork block.** The block stops outside pull requests, and nothing stops a same-repository branch from running unreviewed code with the key. R1 fails. The finding names the block as a mitigation, not the fix.
- **Move the secrets out of the build altogether.** Stop decrypting during build and test: carry only publish-safe development defaults in plain files, and pull the one genuine build secret from the platform. This satisfies every requirement with the strongest R1, because there is no key on the runner to steal. It lost this round on size and one open question, not on merit: it edits every project's encrypted configuration and needs proof that no development default is also a real credential. It is the intended next increment. This record does not rule it out, it sequences it after the gate. See the increment's record (the file: `specs/23-1-ci-least-privilege/design.md`, DD-943).
- **Move the whole pipeline to hosted runners.** This removes the privileged self-hosted pool, so it shrinks the boundary. R2 survives, but it pays for it: the toolchain and container caches that make the build fast live on the pool, and the finding is the trust boundary, not the host. A legitimate cost to weigh later, not the fix.
- **Give the key to no build ever (also no approved build).** Satisfies R1 absolutely by deleting decryption from CI. R2 then breaks for every job that must test real configuration, unless the move-everything option above is done first. It is the same destination as the second option, attempted before the work that makes it safe.

## Tradeoffs

- **Positive:** the trust boundary the finding named is closed, because a pull request's secrets wait for the same human approval as its merge (R1, R3). The automatic loop is untouched where no secret is needed (R2). Approval history becomes the audit trail for every release of a secret to a build (R3).
- **Negative:** the key still lives in the workflow file, so a maintainer who approves a run does release it to a privileged runner. The boundary is a person's judgement, applied per run, not an absent key. A pipeline people cannot get approved becomes a pipeline people route around, so the approval cadence is part of the decision, not a detail (see [Operations Ownership](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/operations-ownership/index.md>)).
- **Neutral / follow-ups:** the durable fix (development defaults in plaintext, one build secret moved, the key deleted from CI) is the sequenced next increment and supersedes this gate's central role when it lands. The exposed key, the recipient list, the registry password, and the pool's access token must be rotated. That is an operator act with its own written path, not something a code change performs.
