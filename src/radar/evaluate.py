"""Deterministic evaluation: architecture profile + project files + catalog -> findings.

Statuses (recommendations, never a verdict on the architecture):
  review          uses a pattern the catalog marks as "hold": worth a second look
  consider        applies, ring adopt or trial, no sign it is used yet
  explore         applies, ring assess, not used yet
  unknown         the profile does not say enough to know whether it applies
  in-use          applies and there are signs it is already used
  avoided         a "hold" pattern that applies and is not used (good)
  not-applicable  the profile says it does not apply
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

from common.conditions import evaluate as evaluate_condition
from common.conditions import fields_in
from common.evidence import ProjectFiles, collect, find_evidence
from radar.catalog import Area, Pattern, load_catalog
from radar.profile import Profile, load_profile

STATUSES = ("review", "consider", "explore", "unknown", "in-use", "avoided", "not-applicable")


@dataclass
class Finding:
    pattern: Pattern
    status: str
    evidence: list[str]
    unknown_fields: list[str] = field(default_factory=list)


@dataclass
class Evaluation:
    profile: Profile
    profile_path: str
    findings: list[Finding] = field(default_factory=list)
    areas: list[str] = field(default_factory=list)  # reviewed
    skipped_areas: list[str] = field(default_factory=list)  # in the profile but not applicable
    files_read: int = 0
    generated_at: str = ""

    def count(self, status: str) -> int:
        return sum(f.status == status for f in self.findings)


def _finding(p: Pattern, profile: Profile, files: ProjectFiles) -> Finding:
    applies = evaluate_condition(p.applies_if, profile)
    if applies is False:
        return Finding(p, "not-applicable", [])
    evidence = find_evidence(files, p.paths, p.patterns)
    if applies is None:
        unknown = [f for f in fields_in(p.applies_if) if profile.get(f) in (None, "unknown")]
        return Finding(p, "unknown", evidence, unknown)
    if p.ring == "hold":
        return Finding(p, "review" if evidence else "avoided", evidence)
    if evidence:
        return Finding(p, "in-use", evidence)
    return Finding(p, "explore" if p.ring == "assess" else "consider", [])


def run(
    project_root: Path,
    profile_path: Path,
    catalog: list[Area] | None = None,
    today: dt.date | None = None,
) -> Evaluation:
    profile = load_profile(profile_path, today=today)
    result = Evaluation(
        profile=profile,
        profile_path=profile_path.name,
        generated_at=dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
    )
    if not profile.valid:
        return result
    ev = profile.data["evaluation"]
    files = collect(project_root, ev.get("include", []), ev.get("exclude", []))
    for profile_file in (profile_path.name, "compliance.yml"):  # facts, never evidence
        files.texts.pop(profile_file, None)
    result.files_read = len(files.texts)
    wanted = set(profile.data.get("areas", []))
    for area in catalog if catalog is not None else load_catalog():
        if area.area not in wanted:
            continue
        if area.applies_if and evaluate_condition(area.applies_if, profile) is False:
            result.skipped_areas.append(area.area)
            continue
        result.areas.append(area.area)
        result.findings += [_finding(p, profile, files) for p in area.items]
    rank = {"adopt": 0, "trial": 1, "assess": 2, "hold": 3}
    result.findings.sort(
        key=lambda f: (STATUSES.index(f.status), rank.get(f.pattern.ring, 9), f.pattern.id)
    )
    return result
