# Progress

Session log, **newest entry first**. Never delete past entries. The top entry is the handoff for the next session.

Entry format:

```markdown
## YYYY-MM-DD — <topic or issue #N>
**Done:** what changed
**Verified:** commands run and their real result
**Next / open questions:** what the next session should do or ask
```

---

## 2026-12-24 — The legal watch publishes the news first
**Done:** The download of the laws is now the last step of *Legal watch*. When the BOE did not answer, it stopped the run and the news of every source were lost with it. Both watchers are enabled here and disabled in the previous repository.
**Verified:** from three GitHub machines at once, one reached www.boe.es and two timed out, also on its home page: it is the connection, not the request. *Architecture watch* ran well.
**Next / open questions:** if the BOE fails often, try again from another machine automatically.

## 2026-12-24 — Nobody merges without the owner
**Done:** `.github/CODEOWNERS` and the ruleset *Owner approval*, next to *Protect main*, which does not change.
**Verified:** both rulesets are active on `main` and none covers `watch-state`, where the watchers push.
**Next / open questions:** check it on the first corpus PR.

## 2026-12-24 — The watchers no longer write to main
**Done:** What the watchers have already seen moves from `main` to the branch `watch-state` (`scripts/watch-state.sh`, with tests), so they can run with *Protect main* as it is. Runbooks updated.
**Verified:** the script against a local bare repository (first run, reload, two watchers at once, unreachable remote); the rest of the checks in CI.
**Next / open questions:** after the merge, tick "Allow GitHub Actions to create and approve pull requests", enable both watchers and run each once by hand.

## 2026-12-24 — First version
**Done:** Three modules (compliance, architecture, vulnerabilities), two watchers, the guide to use it in any repository, by hand or with an AI assistant ([use-in-a-repository.md](use-in-a-repository.md)), with its [templates](../templates/), runbooks and the security gate.
**Verified:** `bash scripts/check.sh` and the security gate.
`main` and `v1` are protected with rulesets.
**Next / open questions:** the two watchers are disabled; see [operations.md](runbooks/operations.md#required-github-settings-one-off-check-them-if-something-stops-working) before enabling them.
