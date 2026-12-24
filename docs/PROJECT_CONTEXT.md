# Project context

> Read at the start of every session. While any to-do placeholder remains, the project is not set up.

## What

- **Name:** governance-bot
- **Purpose / problem:** Keep software projects reviewed against (1) **Spanish and EU law**, (2) **current architecture practice** (software, data, AI, deployment, testing, security, choice of models) and (3) **published security flaws**, with the knowledge kept up to date from public sources.
- **What it produces:**
  - **Compliance:** a risk and obligations report with legal citations, never a verdict that a project "complies".
  - **Architecture:** a radar of catalog patterns that may apply to a project (consider / explore / in use / review / avoided), with sources, never a verdict on the architecture.
  - **Vulnerabilities:** on every PR, the published vulnerabilities of the dependencies, languages, servers and GitHub Actions, which ones the PR brings, and a failed check when one must be solved first.
  - **Watchers:** issues in this repo with news from official legal sources (daily) and architecture sources filtered to decision-relevant items (monthly), and PRs when the consolidated text of a corpus law changes. A human decides every change to rules and catalog.
- **Users:** any repository on GitHub that adds the workflow. The owner maintains the rules.
- **In scope (first version):**
  1. Module `compliance` (schema v1, corpus, `core` checklist, evaluator, reusable workflow).
  2. Legal watcher: BOE daily summary, EDPB, AEPD, AESIA (issue) and corpus consolidated texts (PR).
  3. Module `architecture`: profile schema v1 (`architecture.yml`), catalog in 7 areas, deterministic evaluator, reusable workflow.
  4. Architecture watcher: engineering blogs and project feeds (issue).
- **Out of scope:** legal advice or certification; storing or processing real personal data; analysing anything not in the project repo; ranking AI vendors (rankings change monthly: the catalog records how to choose, and points to public leaderboards); an LLM step (later, see open questions).

## Contract with project repos (do not break without a v2)

- `compliance.yml` at the root, **schema v1** (yes/no fields accept `true | false | unknown`; `unknown` is never treated as `false`). Schema: [modules/compliance/schema/profile.v1.json](../modules/compliance/schema/profile.v1.json).
- `architecture.yml` at the root, **schema v1**. Schema: [modules/architecture/schema/profile.v1.json](../modules/architecture/schema/profile.v1.json).
- One workflow, [templates/governance.yml](../templates/governance.yml), that calls `evaluate-compliance.yml`, `evaluate-architecture.yml` and `evaluate-vulnerabilities.yml` at `@v1`. Inputs: `profile`, `language`. No secrets.
- `security-exceptions.toml` (optional): accepted vulnerabilities with `id`, `reason` and `expires`.
- The callers grant `contents: read`, `pull-requests: write`, `issues: write`. Reports are written only in the calling repo: a PR comment, one issue updated in place per module, and a workflow artifact.

Versioning: rule, corpus and catalog updates move the `v1` tag; a breaking change to a profile schema or workflow inputs means `v2`.

## Design

```
modules/compliance/    corpus/ (law texts, generated), checklists/, schema/, watch.yml
modules/architecture/  catalog/ (patterns per area), schema/, watch.yml
src/common/            profile loading, conditions (three-valued), evidence search, feeds, languages
src/compliance/        legal evaluator, corpus fetcher, legal watcher   (python -m compliance ...)
src/vulnerabilities/   vulnerability review of a PR   (python -m vulnerabilities ...)
src/radar/             architecture evaluator, catalog, watcher         (python -m radar ...)
scripts/publish-report.sh   posts a report as PR comment or single issue (both modules)
```

- **Shared core:** both modules read a YAML profile validated by JSON Schema, evaluate conditions with three-valued logic and look for evidence by path globs and regex over the project's `include`/`exclude` files. Profile files are never counted as evidence.
- **Compliance evaluator:** see the checklists format in `modules/compliance/checklists/core.yml`.
- **Architecture evaluator:** areas listed in `architecture.yml` → patterns whose `applies_if` holds → evidence of use. Statuses: review, consider, explore, unknown, in-use, avoided, not-applicable. Catalog format: [modules/architecture/README.md](../modules/architecture/README.md).
- **Watchers (`src/common/feeds.py`):** RSS/Atom feeds, links of web pages (for sites without feeds: AEPD, AESIA, Anthropic, OWASP GenAI) and the BOE open data summary API. A new source is seeded silently on its first run; failing sources are listed in the issue; the state is saved in the branch `watch-state`, only when it changes. Legal watcher filters by keywords; architecture watcher reports every item of curated sources.
- **Corpus updates:** `fetch-corpus` (BOE consolidated legislation API, EU Publications Office) runs in the daily legal watch; a changed text becomes a PR. Never auto-merged.

## Operating flow

1. **Daily (legal watch):** corpus texts re-downloaded → PR if changed; BOE/EDPB/AEPD/AESIA news → one issue if anything new. Owner reviews; checklists change only through a reviewed PR.
2. **Monthly (architecture watch):** curated sources, filtered by decision keywords and exclusions → one "Monthly radar" issue only if something passes. Owner reads and, for patterns worth following, adds catalog entries in a PR.
3. **On merge to `main`:** move the `v1` tag (manual for now). Projects get it on their next run.
4. **In each project:** compliance on every PR + weekly; architecture too, as a comment that never blocks. Reports only in that project.

Expected owner load: a few legal items per month, one architecture issue per month.

## Stack

- **Languages / frameworks:** Python 3.12 managed with uv (pyyaml, jsonschema, python-pptx; ruff and pytest) + GitHub Actions + bash.
- **Data storage / hosting:** the git repo itself (git history = change log of law, rules and catalog). No database.
- **External services:** BOE, EUR-Lex/Publications Office, EDPB, AEPD, AESIA websites; public engineering blogs and project feeds (listed in `modules/architecture/watch.yml`). No LLM API in v1.

## Constraints

- **Security / secrets handling:** only `GITHUB_TOKEN` in v1. A dispatch token (GitHub App or fine-grained PAT) and any LLM key would be Actions secrets only.
- **Access control:** anyone can read and call it; only the owner writes.
- **Cost limits:** free GitHub Actions minutes; watchers are small daily/monthly jobs.
- **Compliance:** see [compliance.yml](../compliance.yml). The only data that leaves a project are names and versions, to OSV.dev.
- **Other:** reports in English by default, by decision of the owner (`DEFAULT_LANGUAGE`); code, keys and metadata in English; corpus texts in Spanish (official). Actions `schedule` is not punctual; repository setting "Allow GitHub Actions to create and approve pull requests" is needed for the corpus PR; the watchers keep their state in the branch `watch-state`, never in `main`, so its protection needs no exception.

## Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-13 | Architecture v1 deterministic, no LLM: curated catalog + watcher issue | Free, reproducible, reviewable |
| 2026-12-13 | Catalog rings adopt / trial / assess / hold, each entry with "when not" and primary sources | Avoids hype: every pattern states its cost and where it comes from |
| 2026-12-13 | Catalog does not rank AI vendors; area `models` records how to choose (own evals, task-specific benchmarks) | Rankings change monthly and would make the catalog stale |
| 2026-12-24 | Optional field `personal_data.household_use` (default no) | The GDPR leaves purely personal use out (art. 2.2.c), and reds that do not apply teach people to ignore the report. It turns off only the items that rest on data protection law, never security or other laws, and it is ignored if the profile contradicts it |
| 2026-12-24 | Architecture evaluation also on pull requests, never blocking | The owner wants to see it while deciding, not a week later. It is one comment, updated in place (replaces the 2026-12-13 decision of leaving it out of pull requests) |
| 2026-12-13 | Watchers seed new sources silently and report failing sources in the issue | Adding a source never floods an issue; broken feeds are visible |
| 2026-12-13 | Architecture watch monthly and high-signal: 10 low-volume sources, decision keywords, exclusion keywords (events, hiring, recaps) | The owner wants only decisions with impact; a weekly unfiltered digest was noise. An LLM relevance step is the next improvement |
| 2026-12-24 | The watchers save what they have seen in the branch `watch-state`, with only two JSON files, and not in `main` | `main` changes only through a pull request with its checks green. An exception for `github-actions[bot]` would open that door to every workflow. |
| 2026-12-24 | Module `vulnerabilities` reads its sources live on every PR (no watcher, no stored copy) and blocks only what the PR brings, what is being exploited and malicious packages | A stored copy would be stale; blocking old flaws on every PR would teach the owner to ignore it. |
| 2026-12-24 | OSV.dev + CISA KEV as the only vulnerability sources | OSV already gathers GitHub advisories, PyPA, npm and malicious packages, each linking to its disclosure; KEV says what is really being exploited. Cost: package names and versions go to OSV.dev |
| 2026-12-24 | Moving image tags (`php:8.4`) are asked for as their newest release: pending flaws are one row and do not block, exploited ones do, and a flaw exploited in the last 90 days that the tag already fixes asks to rebuild the image | Most Dockerfiles use moving tags; treating them as `8.4.0` would list dozens of flaws already fixed. |

## Open questions

- LLM step (both modules): provider, EU data residency, no-training terms; first candidate task: summarising watcher items into draft catalog entries for review.
- Release workflow that moves `v1`.
- Vulnerabilities module: system packages inside the images (apt) and images outside `platforms.IMAGES` are not reviewed (the report lists the latter). A scanner such as Trivy would cover them, at the cost of downloading every image.
