# Use governance-bot in a repository

From nothing to a review on every pull request, in about 15 minutes. No server and no API key.
Any repository can use it, public or private, yours or your company's.

You can do it by hand, or give your AI assistant the link to this repository and ask it:

> Read https://github.com/manu-gt-hub/governance-bot and connect my repository to it.

**If you are that AI assistant,** follow the steps in order, in the user's repository, not in this
one. Do not guess what step 3 tells you to ask. You need nothing else from here: the files to
copy are linked below, and every one can be read without an account at
`https://raw.githubusercontent.com/manu-gt-hub/governance-bot/main/<path>`.

## What the repository needs

| File | What for | Where it comes from |
|---|---|---|
| `.github/workflows/governance.yml` | calls the bot | copy [`templates/governance.yml`](../templates/governance.yml) as it is |
| `compliance.yml` | facts for the legal review: data, hosting, AI | [`templates/compliance.yml`](../templates/compliance.yml), filled in |
| `architecture.yml` | facts for the architecture review: how it is built | [`templates/architecture.yml`](../templates/architecture.yml), filled in |
| a lock file, committed | exact versions, to look for published vulnerabilities | your package manager (step 4) |
| `security-exceptions.toml` | optional: vulnerabilities accepted for a while | [see below](#accept-a-vulnerability-for-a-while) |

A repository created from
[new-repo-template](https://github.com/manu-gt-hub/new-repo-template) already has the first three:
the workflow is ready and the two profiles only need filling in.

| Module | What you get | When it runs | Turns the check red |
|---|---|---|---|
| compliance | risks and obligations under Spanish and EU law | every PR, weekly | only if `compliance.yml` is not valid |
| architecture | patterns to consider or review | every PR, weekly | only if `architecture.yml` is not valid |
| vulnerabilities | published security flaws in what you use | every PR, weekly | if a flaw must be solved first |

## Steps

**1. Look at what is there.** Work on a new branch. For each file of the first table: if it is
missing, copy it; if it exists, keep what is filled in and complete the rest. Never overwrite a
filled profile with the template.

**2. Check the workflow.** `.github/workflows/governance.yml` must be:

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
    uses: manu-gt-hub/governance-bot/.github/workflows/evaluate-architecture.yml@v1
    with: { profile: architecture.yml, language: english }
  vulnerabilities:
    uses: manu-gt-hub/governance-bot/.github/workflows/evaluate-vulnerabilities.yml@v1
    with: { language: english }
```

The modules are independent: to leave one out, delete its job. Delete also any older workflow
that calls the same modules, or every report will come out twice.

**3. Fill in the profiles.** They hold facts about the project, not law. Replace every `TODO`,
use only the values listed in each comment, and set `reviewed` to today's date.

*What the repository tells you.* Read the README, the docs, the dependencies, the code and the
deployment files, and fill in:

| Fields | Where to look |
|---|---|
| `project.name`, `project.kind`, `software`, `data` | README, folders, dependencies, database clients |
| `ai` (both files) | model libraries and names, prompts, embeddings |
| `deployment`, `testing`, `security` | Dockerfile, manifests, workflows, tests, login code, environment variables |
| `product.uses_cookies_or_trackers`, `product.sells_online` | analytics scripts, payment libraries |
| `areas` | keep the four of the template; add `data`, `ai` and `models` if they apply |
| `evaluation.include` | the folders that really exist: the review only reads these |

*What only a person knows.* An AI assistant must ask, in one message, and wait for the answer:

1. Who commissions the project, and who decides why and how the data is used? (`project.client`,
   `roles.controller`)
2. In which sector and countries are its users? Is it a prototype, a first version or in
   production? (`project.sector`, `project.countries`, `project.stage`)
3. What real personal data will it handle, and whose? Any about health, biometrics, religion,
   ideology, sex life, union membership or crimes? Is it a large volume? Does it decide things
   about people automatically? (`personal_data`)
4. Is it only for one person's private life at home, with nobody else, no client and no company
   using it? (`personal_data.household_use`) Only a clear yes makes it `true`: the GDPR does not
   cover that use (art. 2.2.c), so its items stop applying. Otherwise leave
   `false`.
5. Where will it be hosted, and which companies receive data (cloud, AI models, email)? Does any
   data leave the European Economic Area? (`hosting`, `roles.processors`)
6. Can its data be sent to external AI services, or must it stay in-house?
   (`ai.data_must_stay_local`)
7. Will the software be sold as a product? Is the company an essential or important entity under
   NIS2? (`product`)

Say what the code suggests in each question, so the person only has to confirm. If they do not
know, write `unknown`: the report will remind them. **Never write `false` because nobody
answered:** a wrong `false` hides an obligation. Leave `send_to_llm: false`.

Do not write people's names, clients' names or personal data in the profiles of a public
repository: `own` or `client` is enough.

**4. Check the versions can be read.** The vulnerabilities module reads `uv.lock`,
`package-lock.json` and `requirements*.txt` with exact versions (`==`), the images in Dockerfiles,
Compose and Kubernetes files, `.python-version`, and the actions in `.github/workflows/`.

**It does not read other lock files** (`poetry.lock`, `yarn.lock`, `pnpm-lock.yaml`, `go.sum`,
`composer.lock`…). With one of those, a green check says nothing about your libraries: tell the
person, and use another tool for them, such as Dependabot.

**5. Validate before pushing** (optional; the pull request checks the same). With
[uv](https://docs.astral.sh/uv/), from the root of your repository:

```bash
git clone --depth 1 https://github.com/manu-gt-hub/governance-bot ../governance-bot
export PYTHONPATH=../governance-bot/src
uv run --project ../governance-bot python -m compliance validate compliance.yml
uv run --project ../governance-bot python -m radar validate architecture.yml
```

Both must end with `profile is valid`, with no `unfilled:` line.

To see the whole reports before pushing, `git add` your files first: the vulnerabilities module
only reads what git tracks.

```bash
export PYTHONPATH=../governance-bot/src:../governance-bot/scripts
for module in compliance radar vulnerabilities; do
  uv run --project ../governance-bot python -m $module evaluate --project . --out /tmp/$module
done
```

**6. Open a pull request.** In a minute or two each module writes one comment, updated on every
push. Runs without a pull request update one issue per module. The full report is also in the
run, under *Artifacts*.

**7. Check it is finished:**

- [ ] The three comments are in the pull request.
- [ ] The compliance report has no "Incomplete profile" section, or only fields that are honestly
      `unknown`.
- [ ] The *Published vulnerabilities* comment names the languages and images the project uses.
- [ ] The person has read both profiles and agrees with them.

**8. Make red stop the merge** (an administrator, once): *Settings › Rules › Rulesets*, a rule for
the default branch that requires the check `vulnerabilities / review`. Without it, a red check is
only a warning. In private repositories it needs a paid GitHub plan.

From then on, update the profiles in the same pull request that changes the facts: new data, a new
provider, an AI feature, another place to deploy.

## Accept a vulnerability for a while

Add it to `security-exceptions.toml`:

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
| No comment and no run | Actions are disabled (*Settings › Actions › General*), or the file is not in `.github/workflows/` |
| `workflow was not found` | a typo in the `uses:` line, or the organisation does not allow it (previous section) |
| "the compliance profile is not valid" | the report says which field; fix it in the profile |
| Red, and no comment, in a pull request from a fork | GitHub gives forks a read-only token. The report is in the run's summary |

More cases: [troubleshooting](runbooks/troubleshooting.md).
