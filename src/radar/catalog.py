"""The pattern catalog (modules/architecture/catalog/<area>.yml) and its validation.

Rings (Technology Radar style): adopt (default choice), trial (use it where it fits),
assess (explore it), hold (avoid it for new work).
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from common.conditions import ConditionError, evaluate
from common.profile import Profile
from radar import MODULE_DIR

CATALOG_DIR = MODULE_DIR / "catalog"
AREAS = ("software", "data", "ai", "deployment", "testing", "security", "models")
RINGS = ("adopt", "trial", "assess", "hold")
LANGUAGES = ("es", "en")


@dataclass(frozen=True)
class Source:
    title: str
    url: str


@dataclass(frozen=True)
class Pattern:
    id: str
    area: str
    ring: str
    title: dict[str, str]
    summary: dict[str, str]
    when_not: dict[str, str]
    applies_if: dict
    paths: tuple[str, ...]
    patterns: tuple[str, ...]
    sources: tuple[Source, ...]
    added: str

    def text(self, name: str, lang: str) -> str:
        texts = getattr(self, name)
        return texts.get(lang) or texts.get("es", "")


@dataclass
class Area:
    area: str
    title: dict[str, str]
    items: list[Pattern] = field(default_factory=list)
    applies_if: dict | None = None  # whole area; None = always


def _pattern(area: str, raw: dict) -> Pattern:
    evidence = raw.get("evidence") or {}
    return Pattern(
        id=raw["id"],
        area=area,
        ring=raw["ring"],
        title=raw["title"],
        summary=raw["summary"],
        when_not=raw.get("when_not") or {},
        applies_if=raw["applies_if"],
        paths=tuple(evidence.get("paths", [])),
        patterns=tuple(evidence.get("patterns", [])),
        sources=tuple(Source(s["title"], s["url"]) for s in raw.get("sources", [])),
        added=str(raw.get("added", "")),
    )


def load_catalog(directory: Path = CATALOG_DIR) -> list[Area]:
    out = []
    for path in sorted(directory.glob("*.yml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        area = raw["area"]
        out.append(
            Area(
                area=area,
                title=raw["title"],
                items=[_pattern(area, i) for i in raw["items"]],
                applies_if=raw.get("applies_if"),
            )
        )
    out.sort(key=lambda a: AREAS.index(a.area) if a.area in AREAS else len(AREAS))
    return out


def _texts_missing(texts) -> list[str]:
    """Languages without text; an unexpected key (e.g. a YAML comma split) counts as a problem."""
    if not isinstance(texts, dict):
        return list(LANGUAGES)
    extra = [f"unexpected key {k!r}" for k in texts if k not in LANGUAGES]
    return [lang for lang in LANGUAGES if not texts.get(lang)] + extra


def validate_catalog(areas: list[Area]) -> list[str]:
    """Problems: unknown area or ring, missing texts or sources, bad conditions or patterns."""
    problems: list[str] = []
    seen: set[str] = set()
    probe = Profile({})
    for area in areas:
        if area.area not in AREAS:
            problems.append(f"{area.area}: area must be one of {list(AREAS)}")
        if _texts_missing(area.title):
            problems.append(
                f"{area.area}: title missing in {', '.join(_texts_missing(area.title))}"
            )
        if area.applies_if:
            try:
                evaluate(area.applies_if, probe)
            except (ConditionError, KeyError, TypeError) as exc:
                problems.append(f"{area.area}: bad applies_if: {exc}")
        for p in area.items:
            where = f"{area.area}/{p.id}"
            if p.id in seen:
                problems.append(f"{where}: duplicate id")
            seen.add(p.id)
            if not p.id.startswith(f"{area.area}."):
                problems.append(f"{where}: id must start with '{area.area}.'")
            if p.ring not in RINGS:
                problems.append(f"{where}: ring must be one of {list(RINGS)}")
            for name in ("title", "summary", "when_not"):
                missing = _texts_missing(getattr(p, name))
                if missing:
                    problems.append(f"{where}: {name} missing in {', '.join(missing)}")
            if not p.sources:
                problems.append(f"{where}: no sources")
            for s in p.sources:
                if not s.url.startswith("https://") or not s.title:
                    problems.append(f"{where}: source needs a title and an https url")
            try:
                dt.date.fromisoformat(p.added)
            except ValueError:
                problems.append(f"{where}: added must be YYYY-MM-DD")
            if not (p.paths or p.patterns):
                problems.append(f"{where}: no evidence paths or patterns")
            for pattern in p.patterns:
                try:
                    re.compile(pattern)
                except re.error as exc:
                    problems.append(f"{where}: bad pattern {pattern!r}: {exc}")
            try:
                evaluate(p.applies_if, probe)
            except (ConditionError, KeyError, TypeError) as exc:
                problems.append(f"{where}: bad applies_if: {exc}")
    return problems
