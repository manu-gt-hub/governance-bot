# Runbooks

How to operate, maintain and repair governance-bot **by hand, without an AI assistant and,
where possible, without network**. Written for a person with a terminal, git and a browser.

| Runbook | Use it when |
|---|---|
| [operations.md](operations.md) | You want to know what runs when, the routine checks, and the everyday commands |
| [troubleshooting.md](troubleshooting.md) | Something failed: a workflow is red, a report is missing, a watcher is noisy |
| [maintenance.md](maintenance.md) | You change the knowledge: a law, a checklist item, a pattern, a watched source |
| [recovery.md](recovery.md) | Something is badly broken: roll back the rules, rebuild a state file, run everything locally |

## Principles that make repairs safe

- **Nothing changes itself.** Watchers only open issues and PRs; a human merges. No rule,
  checklist or catalog entry enters `main` without a reviewed PR.
- **Projects pin `@v1`.** What projects run is whatever commit the `v1` tag points to. Moving
  the tag back is the universal undo (see [recovery.md](recovery.md#roll-back-the-rules)).
- **Evaluations never call an LLM.** Compliance and architecture are also offline: same inputs,
  same report. Vulnerabilities asks OSV.dev and CISA on every run, so its report changes when a
  flaw is published. The watchers and `fetch-corpus` need the internet too.
- **`unknown` is never `false`.** If a profile field is `unknown`, the item is reported as
  "not enough data"; it is never hidden.
- **The bot never blocks a project's merge** except when its profile is invalid
  or the vulnerabilities module finds something to solve first.

## Thirty-second triage

| Symptom | Go to |
|---|---|
| A project's workflow says `workflow was not found` / `not accessible` | [troubleshooting › Project cannot call the bot](troubleshooting.md#project-cannot-call-the-bot) |
| A project's evaluation fails with "profile is not valid" | [troubleshooting › Invalid profile](troubleshooting.md#invalid-profile) |
| No PR comment / issue appears in a project | [troubleshooting › Report not published](troubleshooting.md#report-not-published) |
| `CI` is red in the bot | [troubleshooting › Hub CI fails](troubleshooting.md#hub-ci-fails) |
| `Legal watch` or `Architecture watch` is red | [troubleshooting › Watcher fails](troubleshooting.md#a-watcher-fails) |
| The watchers open useless issues, or none for months | [troubleshooting › Too noisy / too quiet](troubleshooting.md#watcher-too-noisy-or-too-quiet) |
| A rule change broke many projects | [recovery › Roll back the rules](recovery.md#roll-back-the-rules) |
| GitHub Actions is down or out of minutes | [recovery › Run everything locally](recovery.md#run-everything-locally) |

Keep these runbooks true: when you change a workflow, a command or a file layout, update the
runbook in the same PR.
