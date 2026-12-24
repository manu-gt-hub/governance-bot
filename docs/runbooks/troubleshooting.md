# Troubleshooting

Each entry: **symptom → likely causes, in order → fix**. Read the failing run's log first
(*Actions › the run › the red step*); the error line usually names the cause.

## In a project

### Project cannot call the bot

Symptom: the run fails at once with `workflow was not found`, `is not accessible` or
`Unable to resolve action manu-gt-hub/governance-bot/...`.

1. **The organisation restricts external actions.** An administrator allows
   `manu-gt-hub/governance-bot` in *Settings › Actions › General*.
2. **The tag does not exist.** `git ls-remote --tags https://github.com/manu-gt-hub/governance-bot v1`. Recreate it:
   [operations.md › Release](operations.md#release-make-projects-use-the-new-rules).
3. **Typo in the `uses:` line.** It must be exactly
   `manu-gt-hub/governance-bot/.github/workflows/evaluate-compliance.yml@v1` (or
   `evaluate-architecture.yml@v1`).

### Invalid profile

Symptom: `the compliance profile is not valid` / `the architecture profile is not valid`;
the report lists the errors.

```bash
# from governance-bot
PYTHONPATH=src uv run python -m compliance validate ../project/compliance.yml
PYTHONPATH=src uv run python -m radar validate ../project/architecture.yml
```

Common causes: a field still `TODO`; `reviewed:` not `YYYY-MM-DD`; a value outside the
allowed list (the comment next to each field lists them; the full contract is
`modules/*/schema/profile.v1.json`); a list written as a string (`kind: api` instead of
`kind: [api]`); tabs instead of spaces. If you do not know a yes/no value, write `unknown`.

### Report not published

Symptom: the evaluation is green but no PR comment / issue appears.

1. The caller workflow lacks permissions. It must have:
   ```yaml
   permissions: {contents: read, pull-requests: write, issues: write}
   ```
   Log shows `Resource not accessible by integration` (HTTP 403).
2. Issues are disabled in the project (*Settings › General › Features › Issues*).
3. PR from a fork: GitHub gives fork PRs a read-only token. Expected; read the artifact.
4. It *was* published: the comment/issue is updated in place, not recreated. Look for the
   existing "Informe de cumplimiento normativo" / "Radar de arquitectura" issue (English:
   "Compliance report" / "Architecture radar"), open or recently edited.

The full report is always in the run's artifact (`compliance-report` / `architecture-report`)
and in the run summary page.

### The report does not reflect a rule I just merged

`v1` still points to the old commit. Move it ([operations.md › Release](operations.md#release-make-projects-use-the-new-rules))
and re-run the project's workflow.

### The vulnerability review fails

Read its comment on the PR. Each ❌ row says why it blocks:

- *Brought by this PR* or *malicious package*: upgrade to the fixed version in the last column
  (`uv lock --upgrade-package <name>` or `npm audit fix`), or do not add the package.
- *Being exploited*: same, and it is urgent even if the PR did not bring it.
- *Rebuild the image* (does not block): the tag already has the fix, the image in use may not.
  Build it again with `--pull` and deploy it.
- No fixed version and it does not affect the project: accept it in `security-exceptions.toml`
  (`id`, `reason`, `expires`). That day it blocks again.
- *Not everything could be checked*: OSV.dev or CISA did not answer. Run the job again later.

## In the bot

### Hub CI fails

Run `bash scripts/check.sh` locally; it prints `[FAIL]` next to the failing step.

| Step | Fix |
|---|---|
| Lint | `uv run ruff check . --fix`, then fix by hand what remains |
| Format | `uv run ruff format .` |
| Rules › check-rules | a checklist cites a `{law, article}` missing from `modules/compliance/corpus/`. Fix the citation, or add the article to `corpus/sources.yml` and run `fetch-corpus` |
| Rules › check-catalog | a pattern lacks a field, has an unknown key, a bad `ring`, a duplicate `id`, or a YAML text with a comma inside `{...}` not quoted. The message names the entry |
| Rules › check-sources | a `watch.yml` source lacks `id`/`url`/`type`, or has a duplicate id |
| Tests | `uv run pytest -x -vv` shows the first failure with its diff |
| `uv sync --locked` fails in CI | `pyproject.toml` changed without updating `uv.lock`: run `uv lock`, commit `uv.lock` |

### A watcher fails

Open the run, find the red step:

| Red step | Cause | Fix |
|---|---|---|
| *Save the watch state* with `push rejected` three times | something else is pushing to the branch `watch-state` | *Re-run failed jobs*. If it repeats, see [recovery.md › Rebuild a watch state](recovery.md#rebuild-a-watch-state) |
| same step, `protected branch` / `GH013` | a rule covers the branch `watch-state` | leave that branch out of the rule; `main` keeps its protection |
| *Load the watch state* | GitHub did not answer | *Re-run failed jobs* |
| *Corpus texts* with `timed out` | the BOE does not answer that GitHub machine; others may reach it | nothing: the news of that run are already published and it retries daily. To try now, *Re-run failed jobs*, which uses another machine |
| *Corpus texts* with `HTTP Error 4xx/5xx` | an official site is down or moved a URL | wait a day (it retries daily). If it persists, open the URL from `corpus/sources.yml` in a browser and update it |
| *Corpus texts*, `pull request create failed` | Actions cannot create PRs | tick "Allow GitHub Actions to create and approve pull requests" |
| `uv sync --locked` | lockfile out of date | `uv lock` locally, PR |

A **source** that fails never fails the run: it is listed at the end of the issue under
"Fuentes que han fallado" / "Sources that failed", with the error. Fix its `url` /
`link_pattern` in `watch.yml`. If the failing source is `boe`, see [BOE API changed](#boe-api-changed).

### BOE API changed

The watcher reads `https://www.boe.es/datosabiertos/api/boe/sumario/YYYYMMDD` with header
`Accept: application/json` (code: `src/common/feeds.py`, `BOE_SUMMARY` and the function that
walks `data.sumario.diario`).

```bash
curl -s -H 'Accept: application/json' https://www.boe.es/datosabiertos/api/boe/sumario/20261211 | head -c 2000
```

Compare the structure with what the code expects, adjust the parsing, add a test with a saved
sample in `tests/`, PR. Documentation: boe.es › Datos abiertos › API sumario. Until fixed,
disable only that source by commenting it out in `modules/compliance/watch.yml`.

### Watcher too noisy or too quiet

- **Noisy** (the issue lists items that will never change a decision): add words to
  `exclude_keywords` (global or per source) in `modules/<module>/watch.yml`; for a source that
  is always noise, remove it. Matching is on the title, case and accents ignored, substring.
- **Quiet** (no "Radar mensual" for months): normal if nothing passed the filter. Check the
  last runs are green. To see what the filter is dropping, run the watcher locally on a copy
  of the state (it never touches GitHub):
  ```bash
  bash scripts/watch-state.sh load architecture   # do not `save` afterwards
  PYTHONPATH=src uv run python -m radar watch --out /tmp/w && cat /tmp/w/watch.md
  ```
  If a source never yields anything, the global `keywords` are too narrow for it: give it its
  own `keywords`.
- A new source never reports on its first run (it only seeds). Expected.

### A project's radar lists too many patterns

The report details at most 5 (`MAX_DETAILED` in `src/radar/report.py`) and collapses the rest.
If a pattern keeps appearing where it makes no sense, narrow its `applies_if` in
`modules/architecture/catalog/<area>.yml` (typical: require `project.stage` `mvp`/`production`,
or a real API / data / AI part) or add the evidence that shows it is already covered
(`evidence.paths` / `evidence.patterns`). Check with `python -m radar evaluate` on two or three
projects before the PR, then move `v1`. Also check the project's profile: a wrong `stage` or
`exposes_api` changes many results.

### The corpus PR only changes the header or `retrieved_on`

Not a law change: the generator header or the download date changed. Merge it (or close it and
delete the branch). If it repeats daily, the source page has volatile content (a timestamp);
make the extraction ignore it in `src/compliance/` and add a test.

### A watcher opened the same items twice

Saving the state failed on a previous run, so those items were "new" again. Check the red run
above it and fix the cause; the duplicates are harmless: close the older issue.

### Pre-commit hook blocks my commit

| Message | Meaning |
|---|---|
| `commits on 'main' are blocked` | create a branch: `git switch -c fix/whatever` |
| `secret files staged` / `possible secrets` | remove the file or value from the commit (`git restore --staged <file>`); if it was real, rotate the secret |
| `checks failed` | `bash scripts/check.sh` and fix |
| `commit-msg: not a Conventional Commit` | message must look like `fix(watch): handle empty feed` |

Never use `--no-verify`.
