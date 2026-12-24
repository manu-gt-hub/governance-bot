# AGENTS.md

**Here to connect another repository to the bot?** These rules are not for you: follow [docs/use-in-a-repository.md](docs/use-in-a-repository.md).

Rules for any AI agent (Claude Code, Cursor, Copilot, Codex…) working in this repository. Read it fully before acting.

## Before anything

If [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) still contains `TODO`, the project is not set up yet. Tell the user and offer to fill it by asking them short questions. Do not build features until it is filled.

## Golden rules

1. **Do only what the user asked.** No unrequested refactors, features, dependencies, renames or reformatting.
2. **Ask before doing anything extra**, and ask when a requirement is ambiguous or conflicts with PROJECT_CONTEXT.
3. **Run `bash scripts/check.sh` before every commit.** Never bypass git hooks (`--no-verify`).
4. **Follow [docs/security-rules.md](docs/security-rules.md)** in every commit and deploy. The hooks and CI block what a script can check; the rest is your judgement. Never commit secrets (`.env`, keys, tokens, real personal data).
5. **Never push to `main` directly, force-push or rewrite shared history** unless the user explicitly asks.
6. **Confirm destructive or outward-facing actions** (deleting files/branches/data, deploying, publishing, creating issues or PRs).
7. **Never fabricate results.** If a check fails or a step was skipped, say so with the real output.
8. **Keep [compliance.yml](compliance.yml) and [architecture.yml](architecture.yml) true.** If a change adds or alters personal data, special categories (health, biometrics…), AI features, payments, trackers, hosting regions or third parties, update `compliance.yml` in the same PR and say so in the PR description. Likewise, if it adds or changes a component, data store, AI feature, deployment target or test type, update `architecture.yml`. Never send real personal data or client code to external services unless `evaluation.send_to_llm` is `true`.
9. **Write everything in the repo in English** (code, docs, commits), even if the user chats in another language, unless PROJECT_CONTEXT says otherwise.
10. **Keep [docs/runbooks/](docs/runbooks/README.md) true.** When a command, workflow, setting, file layout or failure mode changes, update the runbook in the same PR. Runbooks are for a person working without an AI assistant: exact commands and steps, never "ask the agent".

## Workflow

1. **Start:** read [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) and the latest entry of [docs/PROGRESS.md](docs/PROGRESS.md). Confirm with the user what to work on.
2. **Branch:** `<type>/<short-slug>` (e.g. `feat/user-login`); add the issue number if there is one (`feat/42-user-login`).
3. **Plan:** for anything non-trivial, share a short plan (files, approach, tests) and wait for approval.
4. **Build:** add or update tests with the code. Keep docs in sync when behaviour or decisions change.
5. **Commit:** run `bash scripts/check.sh`; use [Conventional Commits](https://www.conventionalcommits.org) (`feat(auth): add login form (#42)`).
6. **End of session:** add an entry at the top of [docs/PROGRESS.md](docs/PROGRESS.md).

## Map

```
AGENTS.md                 rules for agents (this file); CLAUDE.md imports it
docs/PROJECT_CONTEXT.md   what we build, contract with project repos, design, decisions
docs/PROGRESS.md          session log + current state (newest first)
docs/runbooks/            operate, troubleshoot and recover by hand, without AI
docs/architecture/        architecture as Markdown + Mermaid (source of truth); slides/ for decks
templates/                what a project copies: workflow and profiles
compliance.yml            this repo's compliance profile (also the canonical example)
architecture.yml          this repo's architecture profile (also the canonical example)
modules/compliance/       corpus/ (generated law texts), checklists/, schema/, watch.yml
modules/architecture/     catalog/ (patterns per area), schema/, watch.yml, README.md
src/common/               profile, conditions, evidence, feeds (watchers), lang
src/compliance/           legal evaluator, corpus fetcher, legal watcher (python -m compliance)
src/vulnerabilities/      published vulnerabilities (packages, languages, images, actions), on every PR (python -m vulnerabilities)
src/radar/                architecture evaluator, catalog, watcher (python -m radar)
tests/                    pytest suite (common_tests, compliance_tests, radar_tests, vulnerabilities_tests)
scripts/check.sh          lint / format / rules / catalog / sources / tests (pre-commit and CI)
scripts/watch-state.sh    reads and saves the items the watchers have seen, in the branch watch-state
scripts/publish-report.sh posts a report as PR comment or single issue (both modules)
docs/security-rules.md    what to review before every commit and deploy
scripts/security_check.py secrets, personal data, vulnerable dependencies, insecure code (hooks and CI)
.github/CODEOWNERS        who has to approve every change
.githooks/                pre-commit (security gate + check.sh), pre-push (security gate), commit-msg (Conventional Commits)
.github/workflows/        ci, security, evaluate-{compliance,architecture,vulnerabilities} (reusable, @v1), watch-{compliance,architecture}, governance (self-evaluation)
.github/actions/          composite actions compliance/, architecture/ and vulnerabilities/ used by the reusable workflows
```

## Project-specific rules

- **Never state or imply that a project "complies" or that its architecture is "right".** Compliance reports list risks, obligations, missing evidence and items for a lawyer; architecture reports list patterns to consider, explore or review.
- **Cite only the corpus.** Every legal reference must exist in `modules/compliance/corpus/`; never cite law from memory. If something is not in the corpus, say so.
- **Legal text comes only from official sources** (BOE, EUR-Lex, AEPD, EDPB, AESIA) with its URL and version date in the front matter.
- **Catalog entries need public primary sources** (the project's or publisher's own site, standards bodies, papers) and must say when NOT to use the pattern. Never add a pattern without a source, and never rank AI vendors.
- **Corpus, checklist and catalog changes go through a PR the owner reviews.** No auto-merge, ever. Watchers only open issues and PRs.
- **Do not break the contract** in PROJECT_CONTEXT (`compliance.yml` and `architecture.yml` schema v1, reusable workflow inputs, report markers and issue titles) without a `v2` plan agreed with the owner.
