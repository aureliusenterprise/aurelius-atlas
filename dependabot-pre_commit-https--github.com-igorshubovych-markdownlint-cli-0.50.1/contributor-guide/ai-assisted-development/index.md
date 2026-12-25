# AI-Assisted Development

Automated agents write a routine share of the changes in this repository. Bot-authored dependency updates are routine for years. **An assistant is a generator, not a signatory.** It cannot approve, own, or operate what it wrote. The gate is the shared set of checks defined in [ADR 014](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/014-the-gate-is-defined-once-and-runs-everywhere/index.md>). The gate and the human signatures a change needs are the same as if a person had typed every line.

This page describes how we work with assistants under that rule. It covers what counts as done, who signs off, and where the guardrails live. It is written for people reading the system. The machine-facing instructions that agents read are a separate layer. This page stands without them.

## The premise: same discipline, faster generator

An assistant changes how quickly code appears, not the obligations that come with it. Every change passes the same gate, review, and release rules. The author can be a person or an assistant.

The reasoning behind that rule is recorded in [ADR 022](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/022-the-codebase-explains-itself-to-its-agents/index.md>). The gate is defined once and runs everywhere ([ADR 014](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/014-the-gate-is-defined-once-and-runs-everywhere/index.md>)). A change answers only for what it caused ([ADR 015](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/015-a-change-answers-for-what-it-caused/index.md>)).

Because the assistant cannot sign, the responsibility for a change rests with the person who asked for it. What that person is agreeing to is defined next.

## The guarantee

A merged change gives the same guarantee, whoever produced it. The gate runs the complete set of checks on every pull request. These checks include commit checks (formatting, lint, types, and secret scanning), unit tests, and end-to-end tests against real services. All of them must pass before the change is accepted.

This is the standard both signatures below are given against. It is stated here, before them, so that "I verified it" has a fixed meaning: it means the change meets this guarantee, not that its author liked the prompt.

## Two people sign off

Every change carries two human signatures before it merges:

1. **The task owner** is the person who triggered the assistant and who can explain the change line by line. Their signature means *I understand this and I verified it against the guarantee above*. In practice, verifying a generated diff means running the gate locally and reading the diff itself. The prompt is not evidence of anything.
2. **A reviewer** is a second person who confirms independent understanding and spreads knowledge of the area beyond its author.

The second signature is not new: the [version control guide](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/version-control/index.md#code-review>) has always required at least one other team member to review every pull request. What changes when code is generated quickly is how load-bearing that rule becomes. A diff you wrote yourself carries its understanding for free. A diff you prompted into existence does not. The review is where understanding is either built or silently skipped. The debt from skipping it has a name.

## Cognitive debt

Technical debt accrues in the code, and the tests feel it. **Cognitive debt** accrues in the team: code that works but that nobody but its author understands. It is felt later, at the next review, the next incident, or the next handover. The delay is what makes it debt.

Two habits keep it down, and both predate assistants:

- **The code explains itself.** Every project documents itself ([ADR 003](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/003-every-project-documents-itself/index.md>)), and ownership of shared data is a stated answer, never an absence ([ADR 042](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/adr/042-every-dataset-has-an-owner-who-answers-for-it/index.md>)). A reviewer or a new joiner who knows the stack must be able to read this repository without a local dialect.
- **Knowledge spreads through review.** The reviewer is chosen to be someone who must learn the area, not merely someone who is free.

Accountability is carried by the team and cannot be offloaded to a single person or an assistant. A team that cannot explain a change it shipped owns a change it does not have.
