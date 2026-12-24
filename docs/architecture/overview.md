# Overview

governance-bot is a library of three evaluators plus two watchers, run only from GitHub Actions
(or locally). It has no server and no database: the git repo is the store.

```mermaid
flowchart LR
  subgraph sources[Public sources]
    boe[BOE open data API]
    eu[EU Publications Office]
    dpa[EDPB · AEPD · AESIA]
    blogs[Engineering blogs and project feeds]
    vulns[OSV.dev · CISA KEV]
  end

  subgraph hub[governance-bot]
    wc[watch-compliance · daily]
    wa[watch-architecture · monthly]
    state[(modules/*/watch-state.json)]
    corpus[(modules/compliance/corpus + checklists)]
    catalog[(modules/architecture/catalog)]
    tag{{tag v1}}
    ec[evaluate-compliance.yml]
    ea[evaluate-architecture.yml]
    ev[evaluate-vulnerabilities.yml]
  end

  owner([Owner reviews issues and PRs])

  boe --> wc
  eu --> wc
  dpa --> wc
  blogs --> wa
  wc -- seen items, pushed to main --> state
  wa -- seen items, pushed to main --> state
  wc -- issue / corpus PR --> owner
  wa -- monthly radar issue --> owner
  owner -- reviewed PR --> corpus
  owner -- reviewed PR --> catalog
  corpus --> tag
  catalog --> tag
  owner -- moves v1 by hand --> tag
  tag --> ec
  tag --> ea
  tag --> ev
  vulns -- read on every PR --> ev

  subgraph project["Project repo"]
    cy[compliance.yml]
    ay[architecture.yml]
    files[code · docs · Mermaid · PPT]
  end

  cy --> ec
  ay --> ea
  files --> ec
  files --> ea
  files -- lock files --> ev
  ec -- PR comment / report issue --> project
  ea -- report issue --> project
  ev -- PR comment, fails the check --> project
```

## Four things that explain most surprises

1. **Merging is not releasing.** Projects call `…@v1`. A merged rule or pattern reaches them
   only after the `v1` tag is moved to the new `main`, and then on their next run: every PR
   and weekly (compliance), weekly (architecture), or *Run workflow* by hand. Nothing pushes
   the change to projects. Moving `v1` back is the universal undo.
2. **An organisation may restrict external actions.** Then its projects cannot call the bot until
   an administrator allows it.
3. **Every module is opt-in per project.** A project keeps in its workflow only the jobs it wants.
4. **Watchers write to `main`.** Each run commits its `watch-state.json` (items already seen)
   straight to `main`, rebasing first. A branch rule that blocks `github-actions[bot]` makes
   the last step fail. A new source is only seeded on its first run.

Data that leaves: only names and versions of packages, public images and actions, sent to OSV.dev by the vulnerabilities
module. Watchers only read public pages; evaluators run on the CI runner of the calling
project and write reports in that project.

Operating and repairing it by hand: [docs/runbooks/](../runbooks/README.md).
