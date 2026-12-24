"""Which published vulnerabilities affect a project, and which of them stop the pull request.

Sources, read at the time of the review (never from memory):
  - OSV.dev: gathers the GitHub Advisory Database, PyPA, npm, and OpenSSF malicious packages
    (ids starting with MAL-, i.e. compromised releases). Each entry links to where the flaw
    was disclosed. Also the flaws of languages, servers and GitHub Actions (platforms.py).
    Only names and versions are sent.
  - CISA KEV: vulnerabilities known to be exploited in real attacks.

What stops a pull request: a vulnerability that the PR itself brings in, or one that is being
exploited or is a malicious package, whoever brought it. The rest is listed, not blocked.
A moving tag (`python:3.12`) already means its newest release, so what it still has cannot be
fixed by the PR: it blocks only if it is being exploited. And if a flaw started being exploited
recently and that tag has the fix, the report asks to rebuild the image.
`security-exceptions.toml` in the project accepts one with a reason and an expiry date.
"""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

import security_check as gate  # scripts/security_check.py, the gate every project has
from vulnerabilities.platforms import ACTIONS, LATEST, action_advisories, oldest, platforms

RECENT = dt.timedelta(days=90)
KEV = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def _used(project: Path) -> tuple[set, set, set]:
    files = gate.read_files(False, project)
    on, unknown = platforms(files, os.environ.get("GITHUB_REPOSITORY_OWNER", ""))
    return gate.packages(files), on, unknown


def review(project: Path, base: Path | None = None, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    deps, on, unknown = _used(project)
    before = set().union(*_used(base)[:2]) if base else None
    accepted, errors = gate.load_exceptions(today, project / gate.EXCEPTIONS.name)
    found, kev, rebuild = [], {}, []
    servers = {p for p in on if p[0] != ACTIONS}
    moving = {(e, n, oldest(v)): v for e, n, v in servers if v.endswith(LATEST)}
    try:
        if deps or servers:
            found = gate.advisories(sorted(deps | servers))
        found += action_advisories(sorted(on - servers))
        if found or moving:
            kev = {v["cveID"]: v["dateAdded"] for v in gate.fetch(KEV)["vulnerabilities"]}
        since = (today - RECENT).isoformat()
        recent = {cve for cve, added in kev.items() if added >= since}
        still = {(a["name"], a["version"], i) for a in found for i in a["ids"]}
        for a in gate.advisories(sorted(moving)) if moving and recent else []:
            version = moving[a["ecosystem"], a["name"], a["version"]]
            for cve in sorted(recent & set(a["ids"])):
                if (a["name"], version, cve) not in still:
                    rebuild.append(a | {"version": version, "id": cve})
    except (OSError, ValueError, KeyError) as e:  # not checked is not the same as clean
        errors.append(f"{type(e).__name__}: {e}")
    findings = []
    for a in found:
        ids = set(a["ids"])
        urgent = bool(ids & kev.keys())
        malicious = any(i.startswith("MAL-") for i in ids)
        new = before is not None and (a["ecosystem"], a["name"], a["version"]) not in before
        reason = next((accepted[i] for i in sorted(ids & accepted.keys())), "")
        fixable = a["ecosystem"] != "Bitnami" or not a["version"].endswith(LATEST)
        blocks = ((new and fixable) or urgent or malicious) and not reason
        findings.append(
            a
            | {"new": new, "exploited": urgent, "malicious": malicious}
            | {"accepted": reason, "blocks": blocks}
        )
    findings.sort(key=lambda f: (not f["blocks"], bool(f["accepted"]), f["name"], f["id"]))
    return {
        "date": today.isoformat(),
        "packages": len(deps),
        "platforms": sorted(f"{n} {v}" for _, n, v in on),
        "unknown": sorted(unknown),
        "added": len((deps | on) - before) if before is not None else None,
        "rebuild": rebuild,
        "findings": findings,
        "errors": errors,
        "blocked": bool(errors) or any(f["blocks"] for f in findings),
    }
