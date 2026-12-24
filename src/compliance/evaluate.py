"""Deterministic evaluation: profile + project files + checklists -> findings.

Statuses (never "compliant"):
  ok                evidence found for an applicable item (not a legal verdict)
  risk              applicable, high severity, no evidence found
  missing-evidence  applicable without evidence, or applicability unknown from the profile
  needs-lawyer      the item always goes to a lawyer (with what was found)
  not-applicable    the profile says it does not apply
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

from common.conditions import evaluate as evaluate_condition
from common.conditions import fields_in
from common.evidence import ProjectFiles, collect, find_evidence
from compliance.checklists import Checklist, Item, load_checklists
from compliance.corpus import Law, load_corpus
from compliance.profile import Profile, household_use, load_profile

STATUSES = ("risk", "needs-lawyer", "missing-evidence", "ok", "not-applicable")


@dataclass
class Finding:
    item: Item
    status: str
    applies: bool | None
    evidence: list[str]
    reason: str  # message code, translated in the report (compliance.i18n)
    params: dict = field(default_factory=dict)


@dataclass
class Signal:
    """Something in the code that the profile does not declare."""

    code: str  # message code, translated in the report (compliance.i18n)
    field: str
    value: object
    files: list[str]


@dataclass
class Evaluation:
    profile: Profile
    profile_path: str
    findings: list[Finding] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    modules: list[str] = field(default_factory=list)
    corpus: dict[str, Law] = field(default_factory=dict)
    files_read: int = 0
    files_skipped: list[str] = field(default_factory=list)
    generated_at: str = ""

    def count(self, status: str) -> int:
        return sum(f.status == status for f in self.findings)


# (profile field, value that makes the signal irrelevant, pattern, message code)
CODE_SIGNALS = [
    (
        "ai.used",
        True,
        r"\b(openai|anthropic|langchain|llama_?index|transformers|generativeai|@google/genai|mistralai|bedrock|ollama)\b",
        "signal.ai",
    ),
    (
        "product.sells_online",
        True,
        r"\b(stripe|paypal|redsys|adyen|checkout_session)\b",
        "signal.payments",
    ),
    (
        "product.uses_cookies_or_trackers",
        True,
        r"googletagmanager|gtag\(|google-analytics|fbq\(|hotjar|mixpanel|segment\.(io|com)|posthog",
        "signal.trackers",
    ),
    (
        "personal_data.processed",
        True,
        r"\b(email|e_mail|phone|telefono|dni|nif|nie|iban|birth_?date|fecha_nacimiento|address|direccion)\b",
        "signal.personal_data",
    ),
]
CODE_SUFFIXES = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".java",
    ".kt",
    ".go",
    ".rb",
    ".php",
    ".cs",
    ".html",
    ".vue",
    ".svelte",
    ".sql",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
}


def _code_signals(profile: Profile, files: ProjectFiles) -> list[Signal]:
    code = {p: t for p, t in files.texts.items() if Path(p).suffix.lower() in CODE_SUFFIXES}
    out = []
    for field_path, ok_value, pattern, code_id in CODE_SIGNALS:
        value = profile.get(field_path)
        if value == ok_value:
            continue
        rx = re.compile(pattern, re.I)
        hits = [p for p, t in code.items() if rx.search(t)][:3]
        if hits:
            out.append(Signal(code_id, field_path, value, hits))
    return out


def _finding(item: Item, profile: Profile, files: ProjectFiles) -> Finding:
    applies = evaluate_condition(item.applies_if, profile)
    if applies is False:
        return Finding(item, "not-applicable", False, [], "")
    if item.household_exempt and household_use(profile):
        return Finding(item, "not-applicable", False, [], "reason.household")
    evidence = find_evidence(files, item.paths, item.patterns)
    if applies is None:
        unknown = [f for f in fields_in(item.applies_if) if profile.get(f) in (None, "unknown")]
        return Finding(
            item, "missing-evidence", None, evidence, "reason.unknown", {"fields": unknown}
        )
    if item.escalate_to_lawyer:
        code = "reason.lawyer_with_docs" if evidence else "reason.lawyer_without_docs"
        return Finding(item, "needs-lawyer", True, evidence, code)
    if evidence:
        return Finding(item, "ok", True, evidence, "reason.evidence_found")
    status = "risk" if item.severity == "high" else "missing-evidence"
    return Finding(item, status, True, [], "reason.no_evidence")


def run(
    project_root: Path,
    profile_path: Path,
    checklists: list[Checklist] | None = None,
    today: dt.date | None = None,
) -> Evaluation:
    profile = load_profile(profile_path, today=today)
    result = Evaluation(
        profile=profile,
        profile_path=profile_path.name,
        corpus=load_corpus(),
        generated_at=dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
    )
    if not profile.valid:
        return result
    ev = profile.data["evaluation"]
    files = collect(project_root, ev.get("include", []), ev.get("exclude", []))
    result.files_read, result.files_skipped = len(files.texts), files.skipped
    for checklist in checklists if checklists is not None else load_checklists():
        if checklist.applies_if and evaluate_condition(checklist.applies_if, profile) is False:
            continue
        result.modules.append(checklist.module)
        result.findings += [_finding(i, profile, files) for i in checklist.items]
    result.findings.sort(key=lambda f: (STATUSES.index(f.status), f.item.id))
    result.signals = _code_signals(profile, files)
    return result
