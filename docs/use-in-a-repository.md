# Use governance-bot in a repository

From nothing to a review on every pull request, in about 15 minutes. No server and no API key.

Any repository can use it, public or private, yours or your company's.

## Steps

**1. Choose the modules.** Each one is independent.

| Module | What you get | Needs a profile | When it runs | Turns the check red |
|---|---|---|---|---|
| compliance | risks and obligations under Spanish and EU law | `compliance.yml` | every PR, weekly | only if the profile is not valid |
| architecture | patterns to consider or review | `architecture.yml` | weekly, not on PRs | only if the profile is not valid |
| vulnerabilities | published security flaws in what you use | no | every PR, weekly | if a flaw must be solved first |

**2. Add the workflow.** Copy [`templates/governance.yml`](../templates/governance.yml) to
`.github/workflows/governance.yml` and delete the jobs you do not want:

```yaml
name: Governance

on:
  pull_request:
  workflow_dispatch:
  schedule:
    - cron: "17 6 * * 1" # Mondays

permissions:
  contents: read
  pull-requests: write # the comment on the pull request
  issues: write # the report issue of the runs without a pull request

jobs:
  compliance:
    uses: manu-gt-hub/governance-bot/.github/workflows/evaluate-compliance.yml@v1
    with: { profile: compliance.yml, language: english }
  architecture:
    if: github.event_name != 'pull_request' # to reflect on, not a gate
    uses: manu-gt-hub/governance-bot/.github/workflows/evaluate-architecture.yml@v1
    with: { profile: architecture.yml, language: english }
  vulnerabilities:
    uses: manu-gt-hub/governance-bot/.github/workflows/evaluate-vulnerabilities.yml@v1
    with: { language: english }
```

**3. Fill in the profiles** of the modules that need one. Copy
[`compliance.yml`](../templates/compliance.yml) and
[`architecture.yml`](../templates/architecture.yml)
to the root of the repository and replace every `TODO`. They hold facts about the project (does
it process personal data? where is it hosted?), not law. If you do not know something, write
`unknown`: the report will ask about it. A wrong `false` hides an obligation.

**4. Open a pull request** with those files. In a minute or two each module writes one comment
and updates it on every push. Runs without a pull request update one issue per module. The full
report is also in the run, under *Artifacts*.

**5. To accept a vulnerability for a while,** add it to `security-exceptions.toml`:

```toml
[[vulnerability]]
id = "CVE-2026-0000"
reason = "Why it does not affect this project"
expires = 2027-01-31 # from the next day on, it blocks again
```

## API keys: none today

**No module uses an LLM, so there is no key to declare.** The rules are written down and
the same input gives the same report, at no cost beyond the GitHub Actions minutes of your
account. Publishing uses the token that GitHub creates for each run.

- Do not create a secret for governance-bot: nothing would read it.
- Do not add `secrets: inherit` to the workflow: it would hand over all your secrets for nothing.
- `send_to_llm` in `compliance.yml` has no effect yet. Leave it as `false`.

If an optional LLM step is added one day, each repository will use and pay for its own key, and
this section will give the name of the secret. It is not built, so there is nothing to prepare.

## What leaves your repository

The review runs in your own GitHub Actions. Only the vulnerabilities module sends something:
names and versions of dependencies, public images and actions, to [OSV.dev](https://osv.dev).
If you have private packages, their names are sent too when they are in the lock file.

## In a company

- If the organisation restricts external actions, an administrator allows
  `manu-gt-hub/governance-bot`, `astral-sh/setup-uv` and GitHub's own `actions/*`
  (*Settings › Actions › General*).
- `@v1` moves when the rules change, so results can change without touching the repository. A
  company that wants to decide when can keep its own copy: replace `manu-gt-hub/governance-bot`
  with the copy's name under `.github/`, create its `v1` tag and call the copy.
- The report lists risks. It is not legal advice nor a certificate of compliance.

## If something fails

| What you see | Why |
|---|---|
| `workflow was not found` | a typo in the `uses:` line, or the organisation does not allow it (previous section) |
| "the compliance profile is not valid" | the report says which field; fix it in the profile |
| Red, and no comment, in a pull request from a fork | GitHub gives forks a read-only token. The report is in the run's summary |

More cases: [troubleshooting](runbooks/troubleshooting.md).
