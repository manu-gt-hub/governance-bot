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

## 2026-12-24 — First version
**Done:** Three modules (compliance, architecture, vulnerabilities), two watchers, the guide to use it in any repository, by hand or with an AI assistant ([use-in-a-repository.md](use-in-a-repository.md)), with its [templates](../templates/), runbooks and the security gate.
**Verified:** `bash scripts/check.sh` and the security gate.
`main` and `v1` are protected with rulesets.
**Next / open questions:** the two watchers are disabled; see [operations.md](runbooks/operations.md#required-github-settings-one-off-check-them-if-something-stops-working) before enabling them.
