# Recovery

For when something is badly broken. Prefer the smallest step that restores service.

## Roll back the rules

A change in checklists, catalog or evaluator broke or flooded many projects.

```bash
git fetch --tags
git log --oneline -10 main            # find the last good commit, e.g. 0a750c6
git tag -f v1 <good-sha> && git push -f origin v1
```

Projects use the old rules from their next run; re-run the important ones by hand. Then fix
`main` calmly with a `git revert <bad-sha>` in a PR, and move `v1` forward again when green.

## Rebuild a watch state

`compliance.json` or `architecture.json`, in the branch `watch-state`, is corrupt, or you want to
restart.

Option A, restore the last good version:

```bash
git fetch origin watch-state && git log --oneline FETCH_HEAD -- architecture.json
git show <sha>:architecture.json > modules/architecture/watch-state.json
bash scripts/watch-state.sh save architecture
```

Option B, start from scratch: `echo '{}' > modules/architecture/watch-state.json` and save it with
the same script. The next run **seeds** every source again: no issue that run, so nothing old
floods you.

The script pushes one commit to `watch-state`. Nothing goes through `main`.

## Run everything locally

GitHub Actions is down, out of minutes, or a project cannot call the bot. All
evaluations work **offline** from a local clone.

```bash
cd governance-bot
PYTHONPATH=src uv run python -m compliance evaluate --project ../project --out ../project/compliance-report
PYTHONPATH=src uv run python -m radar evaluate --project ../project --out ../project/architecture-report
```

Read `report.md` in each output folder (both folders are git-ignored in projects made from the
template). Watchers need the internet but not GitHub:

```bash
for m in compliance architecture; do bash scripts/watch-state.sh load $m; done   # needs GitHub
PYTHONPATH=src uv run python -m compliance watch --out /tmp/legal && cat /tmp/legal/watch.md
PYTHONPATH=src uv run python -m radar watch --out /tmp/radar && cat /tmp/radar/watch.md
```

They update `modules/*/watch-state.json`, which git ignores. If you want GitHub to skip what you
have already seen, save it: `bash scripts/watch-state.sh save compliance` (or `architecture`).
Without the `load`, the first run only seeds.

No uv and no internet: a venv with `jsonschema`, `pyyaml` and `python-pptx` installed from a
local wheel cache is enough for `validate` and `evaluate` (see operations.md › Local setup).

## The bot repository is lost or unreachable

Projects keep working only while GitHub serves the bot. To recover:

1. Any local clone is a full copy: `git push` it to a new `manu-gt-hub/governance-bot`
   (same name keeps every project's `uses:` line valid), push tags (`git push origin --tags`).
2. Redo the one-off settings in operations.md › Required GitHub settings.
3. If the name must change, update the `uses:` line in each project's
   `.github/workflows/governance.yml`.

## Stop everything

- One project: *Actions › Governance › ⋯ › Disable workflow* in that project.
- Watchers: *Actions › Legal watch / Architecture watch › ⋯ › Disable workflow*.
- All projects at once: there is no global switch. Point `v1` at a known-good commit
  (above) or disable per project.
