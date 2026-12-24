"""Checklists (checklists/<module>.yml) and their validation against the corpus."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from common.conditions import ConditionError, evaluate
from compliance import MODULE_DIR
from compliance.corpus import Law, citation_error, load_corpus
from compliance.profile import Profile

CHECKLISTS_DIR = MODULE_DIR / "checklists"
SEVERITIES = {"high", "medium", "low"}
DATA_PROTECTION = {"gdpr", "lopdgdd"}  # the laws that leave household use out
LANGUAGES = ("es", "en")  # every text of a checklist exists in each of them


@dataclass(frozen=True)
class LegalRef:
    law: str
    article: str


@dataclass(frozen=True)
class Item:
    id: str
    module: str
    question: dict[str, str]  # language -> text
    applies_if: dict
    legal_refs: tuple[LegalRef, ...]
    paths: tuple[str, ...]
    patterns: tuple[str, ...]
    severity: str
    escalate_to_lawyer: bool
    advice: dict[str, str]
    household_exempt: bool = False

    def text(self, name: str, lang: str) -> str:
        texts = getattr(self, name)
        return texts.get(lang) or texts.get("es", "")


@dataclass
class Checklist:
    module: str
    title: str
    items: list[Item] = field(default_factory=list)
    applies_if: dict | None = None  # whole module; None = always


def _item(module: str, raw: dict) -> Item:
    evidence = raw.get("evidence") or {}
    return Item(
        id=raw["id"],
        module=module,
        question=raw["question"],
        applies_if=raw["applies_if"],
        legal_refs=tuple(LegalRef(r["law"], str(r["article"])) for r in raw["legal_refs"]),
        paths=tuple(evidence.get("paths", [])),
        patterns=tuple(evidence.get("patterns", [])),
        severity=raw["severity"],
        escalate_to_lawyer=bool(raw.get("escalate_to_lawyer", False)),
        advice=raw.get("advice") or {},
        household_exempt=bool(raw.get("household_exempt", False)),
    )


def load_checklists(directory: Path = CHECKLISTS_DIR) -> list[Checklist]:
    out = []
    for path in sorted(directory.glob("*.yml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        module = raw["module"]
        out.append(
            Checklist(
                module=module,
                title=raw["title"],
                items=[_item(module, i) for i in raw["items"]],
                applies_if=raw.get("applies_if"),
            )
        )
    return out


def validate_rules(checklists: list[Checklist], corpus: dict[str, Law] | None = None) -> list[str]:
    """Problems in the rules: unknown citations, bad conditions or patterns, duplicate ids."""
    corpus = load_corpus() if corpus is None else corpus
    problems: list[str] = []
    seen: set[str] = set()
    probe = Profile({})  # every field missing: conditions only need to be well formed
    for checklist in checklists:
        for item in checklist.items:
            where = f"{checklist.module}/{item.id}"
            if item.id in seen:
                problems.append(f"{where}: duplicate id")
            seen.add(item.id)
            if not item.id.startswith(f"{checklist.module}."):
                problems.append(f"{where}: id must start with '{checklist.module}.'")
            if item.severity not in SEVERITIES:
                problems.append(f"{where}: severity must be one of {sorted(SEVERITIES)}")
            if not item.legal_refs:
                problems.append(f"{where}: no legal_refs")
            if item.household_exempt and not {r.law for r in item.legal_refs} <= DATA_PROTECTION:
                problems.append(f"{where}: household_exempt is only for data protection law")
            for ref in item.legal_refs:
                error = citation_error(ref.law, ref.article, corpus)
                if error:
                    problems.append(f"{where}: {error}")
            for name in ("question", "advice"):
                texts = getattr(item, name)
                missing = [
                    lang for lang in LANGUAGES if not (isinstance(texts, dict) and texts.get(lang))
                ]
                if missing:
                    problems.append(f"{where}: {name} missing in {', '.join(missing)}")
            if not (item.paths or item.patterns):
                problems.append(f"{where}: no evidence paths or patterns")
            for pattern in item.patterns:
                try:
                    re.compile(pattern)
                except re.error as exc:
                    problems.append(f"{where}: bad pattern {pattern!r}: {exc}")
            try:
                evaluate(item.applies_if, probe)
            except (ConditionError, KeyError, TypeError) as exc:
                problems.append(f"{where}: bad applies_if: {exc}")
    return problems
