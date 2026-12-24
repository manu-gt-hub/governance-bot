# Maintenance: changing the knowledge

Every change goes in a branch and a PR, passes `bash scripts/check.sh`, is merged by a human,
and reaches projects only after moving `v1` ([operations.md › Release](operations.md#release-make-projects-use-the-new-rules)).

```bash
git switch main && git pull && git switch -c feat/<what>
# ... edit ...
bash scripts/check.sh
git add -A && git commit -m "feat(compliance): <what>"   # Conventional Commits
git push -u origin feat/<what>                            # then open the PR on github.com
```

## Add or change a law in the corpus

1. Edit `modules/compliance/corpus/sources.yml`. For a Spanish law: `source: boe` and its
   `boe_id` (`BOE-A-YYYY-NNNNN`, in the URL of the consolidated text on boe.es). For an EU act:
   `source: eurlex` and its `celex` (e.g. `32016R0679`, on eur-lex.europa.eu). List only the
   `articles` checklists will cite.
2. `PYTHONPATH=src uv run python -m compliance fetch-corpus` (needs network). It rewrites
   `corpus/<es|eu>/<id>.md`. **Never edit those files by hand**: the next fetch overwrites them.
3. Read the generated file: are the articles there and complete?
4. `bash scripts/check.sh`, PR.

No network? Leave steps 2–3 to the next daily Legal watch run: it proposes the corpus PR.

## Add or change a checklist item

File: `modules/compliance/checklists/core.yml`. The header of the file documents every key.

- `id`: `core.<slug>`, never reuse or rename an existing id (issues and reports refer to it).
- `question` and `advice`: both `es` and `en`.
- `applies_if`: condition over `compliance.yml` (operators: `is`, `in`, `contains`,
  `in_any`, `not_empty`, `all`, `any`, `not`; code: `src/common/conditions.py`).
- `legal_refs`: each `{law, article}` must exist in the corpus (check-rules enforces it).
- `evidence`: path globs and/or case-insensitive regexes that show the project handles it.
- `severity`: `high | medium | low`; `escalate_to_lawyer: true` if a person must judge it.

Test it against a real project before the PR:

```bash
PYTHONPATH=src uv run python -m compliance evaluate --project ../some-project --out /tmp/c
less /tmp/c/report.md
```

The bot reports risks and obligations with citations. It must never say a project "complies".

## Add or change a pattern

Files: `modules/architecture/catalog/<area>.yml`; format in
[modules/architecture/README.md](../../modules/architecture/README.md#a-catalog-entry).

Checklist for a good entry:

- Primary public source (vendor docs, paper, well-known author), not a blog summary.
- `when_not` is honest: every pattern has a cost.
- `ring`: `adopt` (default choice), `trial` (use where it fits, proven), `assess` (watch),
  `hold` (avoid for new work).
- `applies_if` narrow enough that it does not appear in every project.
- `evidence` patterns specific enough not to match unrelated words.
- `added: YYYY-MM-DD`.

`PYTHONPATH=src uv run python -m radar check-catalog`, then evaluate one or two projects to see
how it shows up.

Retiring a pattern: change its `ring` to `hold` with a `when_not` explaining why, rather than
deleting it; projects still using it then get "Review".

## Add, change or remove a watched source

Files: `modules/compliance/watch.yml` (legal, daily) and `modules/architecture/watch.yml`
(architecture, monthly). Each file's header explains the filter.

| `type` | Needs |
|---|---|
| `feed` | `url` of an RSS or Atom feed |
| `page` | `url` of an HTML listing page and `link_pattern`: regex matching the URL path of the article links |
| `boe-summary` | `days`: how many recent daily summaries to read (legal watch only) |

Before committing a `page` source, try it: open the page, view the source, copy two article
links and check your `link_pattern` matches them and not the menu. Then run
`python -m compliance check-sources` / `python -m radar check-sources`.

The first run after adding a source only seeds its state (no issue). Removing a source: delete
its block; its leftovers in `watch-state.json` are harmless.

## Change a profile schema

`modules/*/schema/profile.v1.json` is a contract with every project.

- **Compatible** (new optional field, new allowed value): edit the schema, update the
  comments of `templates/compliance.yml` and `templates/architecture.yml`, PR, move `v1`.
- **Incompatible** (field removed, renamed, made required, value removed): create
  `profile.v2.json`, accept both versions in the code, release `v2`, migrate projects one by
  one. Never break `v1` in place.

## Update dependencies

```bash
uv lock --upgrade && uv sync && bash scripts/check.sh
```

Commit `uv.lock` in its own PR (`build(deps): …`). Actions versions (`actions/checkout@v4`,
`astral-sh/setup-uv@v6`, …) are updated by editing the workflows; check the action's release
notes for breaking changes first.
