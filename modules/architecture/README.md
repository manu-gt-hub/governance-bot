# Module architecture: pattern catalog (radar)

A curated catalog of architecture patterns for my projects, in seven areas: `software`,
`data`, `ai`, `deployment`, `testing`, `security` and `models` (how to choose and compare models
for a purpose). Each project declares facts in `architecture.yml`; the evaluator lists the
patterns that may apply, which ones are already in use and which ones to reconsider.

The output is **recommendations to review**, never a verdict on the architecture.

## Files

| Path | What |
|---|---|
| `schema/profile.v1.json` | JSON Schema of `architecture.yml` (contract with project repos) |
| `catalog/<area>.yml` | Patterns of one area. Reviewed in a PR; never generated |
| `watch.yml` | Sources read every month by the watcher (feeds and pages) |
| `watch-state.json` | Not in `main`: items already seen per source, kept by the watcher workflow in the branch `watch-state` |

## A catalog entry

```yaml
- id: ai.llm-evals                # <area>.<slug>, stable
  ring: adopt                     # adopt | trial | assess | hold (hold = avoid for new work)
  title: {es: ..., en: ...}
  summary: {es: ..., en: ...}     # what it is and what problem it solves
  when_not: {es: ..., en: ...}    # when NOT to use it: every pattern has a cost
  applies_if: {field: ai.kinds, not_empty: true}   # condition over architecture.yml
  evidence:                       # signs the project ALREADY uses it
    paths: ['**/evals/**']
    patterns: ['promptfoo', 'deepeval']
  sources:                        # public, primary sources only
    - {title: "...", url: "https://..."}
  added: 2026-12-13
```

Conditions use the same operators as the compliance checklists (`is`, `in`, `contains`,
`in_any`, `not_empty`, `all`, `any`, `not`), with three-valued logic: a field set to `unknown`
gives "not enough data", never "no". Quote YAML texts that contain commas inside `{...}`:
`python -m radar check-catalog` rejects unexpected keys.

## Statuses in the report

| Status | Meaning |
|---|---|
| 🔁 Review | uses a `hold` pattern: worth a second look |
| 💡 Consider | applies, ring adopt/trial, no sign of use |
| 🔭 Explore | applies, ring assess, no sign of use |
| ❔ Not enough data | the profile does not say whether it applies |
| ✅ In use | applies and the code shows signs of it (not a quality judgement) |
| 👍 Avoided | a `hold` pattern that applies and is not used |
| ⚪ Not applicable | the profile says it does not apply |

The report shows **at most 5 patterns in full** (every "Review" first, then adopt before trial
before assess, security and AI before the other areas); the other open ones are listed in one
line each under a collapsed "lower priority" section (`MAX_DETAILED` in `src/radar/report.py`).
Conditions are deliberately narrow: governance patterns (ADR, C4, IaC, SAST, SBOM, test tooling)
need stage `mvp` or `production` and a project with real moving parts (an API, data, AI or
messaging), so a POC or a static site is not told to adopt the whole catalog.

## Monthly flow

1. `watch-architecture.yml` reads the sources in `watch.yml` on the 1st of each month and
   keeps only items that may change a decision: the title must match a decision keyword
   (architecture, pattern, migration, deprecation, security, evaluation, agents...) unless the
   source is low-volume and high-signal (`keywords: []`), and must not match an exclusion
   (webinars, events, hiring, recaps...). If anything passes, it opens one "Radar mensual" issue.
2. You read it. A pattern worth following becomes a catalog entry in a PR (ring, when it
   applies, when not, source). Nothing enters the catalog automatically.
3. After merge, the `v1` tag is moved; projects re-evaluate weekly, or on demand
   (`workflow_dispatch`).

Too noisy or too quiet? Tune `keywords` / `exclude_keywords` globally or per source in
`watch.yml`. Keyword filters cannot judge impact; an LLM relevance step is planned.
