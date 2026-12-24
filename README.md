# governance-bot

Reviews a repository from GitHub Actions, on every pull request, in three independent modules:

- **compliance**: Spanish and EU law (official texts), checklists and a deterministic
  evaluator. Output: **risks and obligations with legal citations**, never a verdict that a
  project "complies".
- **architecture**: a curated catalog of patterns in seven areas (software, data, AI,
  deployment, testing, security, choice of models) and a deterministic evaluator. Output:
  **patterns to consider, explore or review**, never a verdict on the architecture.
- **vulnerabilities**: on every pull request, the published vulnerabilities of the project's
  exact dependency versions, and of the languages, servers (images) and GitHub Actions it uses,
  read at that moment from OSV.dev (GitHub advisories, PyPA, npm, Bitnami and malicious
  packages) and CISA KEV (exploited in real attacks). It **fails** if the PR brings one in, or
  if one is being exploited or is a malicious package.

## Use it in your repository

**[docs/use-in-a-repository.md](docs/use-in-a-repository.md)** has every step, for a person or for
an AI assistant. Give yours this link and ask it to connect your repository. In short, the
repository needs a workflow and two profiles, all in [templates/](templates/), and they already
come in [new-repo-template](https://github.com/manu-gt-hub/new-repo-template). No server, no LLM
and no API key.

## How it stays current

Both knowledge bases are kept current by **watchers** that open issues in this repository:
official legal sources daily (BOE, EDPB, AEPD, AESIA; plus a PR when a corpus law's
consolidated text changes) and, monthly, architecture news that may change a decision. A human reviews every change to
rules and catalog. Only the vulnerabilities module sends anything out: package names and
versions, to OSV.dev.

## Run it locally

```
uv sync
PYTHONPATH=src uv run python -m compliance evaluate --project ../my-project --out /tmp/compliance
PYTHONPATH=src uv run python -m radar evaluate --project ../my-project --out /tmp/radar
PYTHONPATH=src uv run python -m compliance watch --out /tmp/watch   # needs network
PYTHONPATH=src uv run python -m radar watch --out /tmp/watch
```

## Maintaining the knowledge bases

| Path | What |
|---|---|
| `modules/compliance/corpus/` | Law articles, generated from `corpus/sources.yml` by `python -m compliance fetch-corpus`. Do not edit by hand |
| `modules/compliance/checklists/` | Legal questions, conditions over `compliance.yml`, evidence, severity |
| `modules/compliance/watch.yml` | Official sources and keywords of the daily legal watch |
| `modules/architecture/catalog/` | Patterns per area: ring, when it applies, when not, evidence, sources ([format](modules/architecture/README.md)) |
| `modules/architecture/watch.yml` | Sources and keyword filters of the monthly architecture watch |

Every change to corpus, checklists or catalog goes through a reviewed PR; after merging, the
`v1` tag is moved so projects use the new rules. `bash scripts/check.sh` validates citations,
catalog, sources, lint and tests (also in CI).

## Workflows

| Workflow | What |
|---|---|
| `ci.yml` | `scripts/check.sh` on push and PR |
| `evaluate-compliance.yml`, `evaluate-architecture.yml`, `evaluate-vulnerabilities.yml` | Reusable, called by project repos (`@v1`) |
| `security.yml` | This repo's own security gate ([docs/security-rules.md](docs/security-rules.md)) |
| `watch-compliance.yml` | Daily legal watch: issue with news, PR with corpus changes |
| `watch-architecture.yml` | Monthly architecture watch, high-signal filter: "Monthly radar" issue |
| `governance.yml` | This repo evaluated by itself, with the same file any project uses |

Setup: Settings › Actions › General › "Allow GitHub Actions to create and approve pull
requests" (corpus PRs). The watchers keep what they have already seen in the branch
`watch-state`, so `main` can stay protected.

## When something fails

Step-by-step runbooks for operating and repairing the bot by hand, without an AI assistant
and mostly offline: [docs/runbooks/](docs/runbooks/README.md) (operations, troubleshooting,
maintenance, recovery).

## Development

```
uv sync
bash scripts/check.sh    # lint, format, rules, catalog, sources, tests
```

Rules for agents: [AGENTS.md](AGENTS.md). Context and decisions: [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md).

## Disclaimer

- **Not legal advice.** The reports help to find risks. They are not a certificate, and a green
  check does not mean that a project is legal or secure. For decisions that matter, ask a lawyer
  or a security professional.
- **Intended use.** It is meant for reviewing your own projects, or those you have permission to
  review. Do not use it to look for flaws to attack others, or to present a report as proof of
  compliance.
- **No warranty.** It is provided as is, under the [MIT license](LICENSE). Whoever uses it is
  responsible for how they use it and for what they decide with its reports.

## License

[MIT](LICENSE)
