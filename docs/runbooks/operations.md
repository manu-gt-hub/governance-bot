# Operations

## What runs, when, and where to look

| Workflow (`.github/workflows/`) | When | What it produces | Where to look |
|---|---|---|---|
| `ci.yml` | every push to `main` and every PR | `scripts/check.sh`: lint, format, rules, catalog, sources, tests | Actions tab, PR checks |
| `watch-compliance.yml` (**Legal watch**) | daily 05:23 UTC (GitHub may delay it) + manual | issue with new items from BOE / EDPB / AEPD / AESIA; PR `watch/corpus-YYYYMMDD` if a consolidated law text changed; saves the seen items in the branch `watch-state` | Issues, Pull requests |
| `watch-architecture.yml` (**Architecture watch**) | monthly, 1st at 05:41 UTC + manual | one "Monthly radar YYYY-MM" issue if a high-signal item appeared; saves the seen items in the branch `watch-state` | Issues |
| `evaluate-compliance.yml` | called by projects (`@v1`) | compliance report in the **project**: PR comment, or one issue updated in place, plus artifact `compliance-report` | the project's PR / Issues / run artifacts |
| `evaluate-architecture.yml` | called by projects (`@v1`), every PR and weekly | architecture report in the **project**, same channels, artifact `architecture-report` | the project's Issues / run artifacts |
| `evaluate-vulnerabilities.yml` | called by projects (`@v1`), every PR and weekly | PR comment in the **project** (or one issue updated in place), artifact `vulnerability-report`; the check fails if something must be solved before merging | the project's PR / Issues |
| `security.yml` | every PR, push to `main` and Mondays | `scripts/security_check.py` and gitleaks on this repo | PR checks |
| `governance.yml` | this repo evaluated as a project | same as any project | this repo |

A watcher's **first run on a new source only seeds** the state file: nothing is reported for it.

## Routine (human)

| How often | Task | Time |
|---|---|---|
| When an issue arrives | **Legal watch** issue: open each item, decide if an obligation changes. If yes, change a checklist ([maintenance.md](maintenance.md#add-or-change-a-checklist-item)). Close the issue with a one-line decision. | 5–20 min |
| When a PR arrives | **Corpus PR** (`watch/corpus-…`): read the diff article by article. Only header/date changes: merge. Real text change: update the checklists in the same PR, then merge and move `v1`. | 10–30 min |
| Monthly | **Monthly radar** issue: for each item, "new pattern / deprecation / nothing". New pattern → catalog PR ([maintenance.md](maintenance.md#add-or-change-a-pattern)). Close the issue. | 15–30 min |
| Monthly | Glance at the Actions tab: every scheduled run green in the last month? | 2 min |
| Every 6 months | Check that each project's `compliance.yml` / `architecture.yml` still describe reality (`reviewed:` date). | 10 min per project |

## Local setup

Prerequisites: git, Python **3.12** (exactly: `requires-python = ">=3.12,<3.13"`), and
[uv](https://docs.astral.sh/uv/) (recommended).

```bash
git clone https://github.com/manu-gt-hub/governance-bot.git
cd governance-bot
git config core.hooksPath .githooks      # once per clone: pre-commit + commit-msg hooks
uv sync                                  # creates .venv with runtime + dev dependencies
bash scripts/check.sh                    # everything CI checks
```

Without uv (plain pip, works offline if the wheels are cached):

```bash
python3.12 -m venv .venv
. .venv/bin/activate                     # Windows: .venv\Scripts\activate
pip install jsonschema pyyaml python-pptx pytest ruff
```

With plain pip, run commands as `PYTHONPATH=src python -m …` instead of `uv run python -m …`,
and `ruff` / `pytest` directly instead of through `scripts/check.sh` (which calls `uv run`).

## Everyday commands

All from the repository root. Prefix with `PYTHONPATH=src uv run` (or `PYTHONPATH=src` inside
an activated venv).

| Command | Network | What |
|---|---|---|
| `python -m compliance validate path/to/compliance.yml` | no | is a compliance profile valid? |
| `python -m radar validate path/to/architecture.yml` | no | is an architecture profile valid? |
| `python -m compliance evaluate --project ../repo --out /tmp/c` | no | compliance report of a project: `/tmp/c/report.md` |
| `python -m vulnerabilities evaluate --project ../repo --out /tmp/v` (with `PYTHONPATH=src:scripts`) | yes | published vulnerabilities of a project: `/tmp/v/report.md` |
| `python -m radar evaluate --project ../repo --out /tmp/r` | no | architecture report of a project: `/tmp/r/report.md` |
| `python -m compliance check-rules` | no | every checklist citation exists in the corpus |
| `python -m radar check-catalog` | no | the catalog is well formed |
| `python -m compliance check-sources` / `python -m radar check-sources` | no | the `watch.yml` files are well formed |
| `python -m compliance fetch-corpus` | **yes** | download the law texts again into `modules/compliance/corpus/` |
| `python -m compliance watch --out /tmp/w` | **yes** | what the Legal watch would report now (first `bash scripts/watch-state.sh load compliance`; without it, everything counts as new source and nothing is listed) |
| `python -m radar watch --out /tmp/w` | **yes** | same for the Architecture watch |
| `bash scripts/check.sh` | no | lint, format, rules, catalog, sources and tests |

Add `--language spanish` to `evaluate` / `watch` for Spanish reports (default English).

## Release: make projects use the new rules

Projects call `…@v1`. After merging changes to corpus, checklists, catalog, evaluators or the
reusable workflows, move the tag to the new `main`:

```bash
git switch main && git pull
bash scripts/check.sh                       # never move v1 onto a red main
git tag -f v1 && git push -f origin v1      # only this tag is ever force-pushed
```

Or on github.com: *Releases › v1 › Edit* is **not** enough (it does not move the tag); use the
commands above. Then projects pick it up on their next run (PR or weekly) or immediately
with *Actions › Governance › Run workflow* in each project.

**Breaking change** (a profile field removed or renamed, an input of the reusable workflows
changed, the report format changed in a way scripts depend on): do not move `v1`. Tag `v2`,
then migrate projects one by one to `@v2`.

## Enable / disable a project

The guide for whoever adds it to a repository: [use-in-a-repository.md](../use-in-a-repository.md).

| Action | How |
|---|---|
| Enable a module | keep its job in `.github/workflows/governance.yml` and, for compliance and architecture, fill in its profile |
| Disable a module | delete its job |
| Report language | input `language` of each job: `english` or `spanish` |

## Required GitHub settings (one-off; check them if something stops working)

In **governance-bot**:

- *Settings › Actions › General › Workflow permissions*: "Allow GitHub Actions to create and
  approve pull requests" ticked (corpus PRs).
- *Settings › Rules › Rulesets*: **Owner approval** (nobody merges into `main` without the approval
  of the owner in `.github/CODEOWNERS`, and a new push cancels the approval). GitHub does not let
  anyone approve their own pull request, so administrators may merge theirs without it: *Merge
  without waiting for requirements to be met*. The exception covers only this rule: the checks of
  *Protect main* have to be green for everybody.
- A corpus PR is opened by `github-actions[bot]`, so the owner approves it like any other. An
  approval from the bot itself does not count, because it is not the code owner.
- *Settings › Rules › Rulesets*: **Protect main** (changes only through a pull request with its
  checks green, no force-push, no deletion) and **Protect v1** (only the owner moves a version tag).
- The branch `watch-state` holds what the watchers have already seen. Do not delete it, and do
  not protect it with a rule that stops `github-actions[bot]` from pushing.
- The checks of a corpus PR do not start by themselves, because GitHub does not run workflows for
  what `github-actions[bot]` opens: close it and open it again, and they run.
- In a public repository GitHub disables scheduled workflows after 60 days without activity, and
  sends an email first. If the watchers stop: *Actions › the watcher › Enable workflow*.
