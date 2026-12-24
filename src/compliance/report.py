"""The report (Markdown for people, JSON for tools), in the chosen language (compliance.i18n)."""

from __future__ import annotations

import json
import os

from compliance.evaluate import STATUSES, Evaluation, Finding
from compliance.i18n import LAW_SHORT, normalise, t

MARKER = "<!-- governance-bot-compliance-report -->"  # finds the PR comment / issue to update
HUB_URL = os.environ.get("HUB_REPO_URL", "https://github.com/manu-gt-hub/governance-bot")
HUB_REF = os.environ.get("HUB_REF", "main")


def _ref_link(ev: Evaluation, lang: str, law_id: str, article: str) -> str:
    law = ev.corpus[law_id]
    name = LAW_SHORT[lang].get(law_id, law_id.upper())
    url = f"{HUB_URL}/blob/{HUB_REF}/{law.article_url(article)}"
    return f"[{name} {t(lang, 'art')} {article}]({url})"


def reason_text(f: Finding, lang: str) -> str:
    if not f.reason:
        return ""
    params = {k: ", ".join(v) if isinstance(v, list) else v for k, v in f.params.items()}
    return t(lang, f.reason, **params)


def _finding_md(ev: Evaluation, f: Finding, lang: str) -> list[str]:
    item = f.item
    refs = " · ".join(_ref_link(ev, lang, r.law, r.article) for r in item.legal_refs)
    lines = [
        f"### {t(lang, f.status)} · {item.text('question', lang)}",
        "",
        t(lang, "item", id=item.id, severity=t(lang, item.severity)),
        t(lang, "legal", refs=refs),
        t(lang, "situation", reason=reason_text(f, lang)),
    ]
    if f.evidence:
        lines.append(t(lang, "files", files=", ".join(f"`{p}`" for p in f.evidence)))
    advice = item.text("advice", lang)
    if f.status in ("risk", "missing-evidence", "needs-lawyer") and advice:
        lines.append(t(lang, "advice", advice=advice))
    return lines + [""]


def to_markdown(ev: Evaluation, language: str | None = None) -> str:
    lang, recognised = normalise(language)
    p = ev.profile
    name = p.get("project.name") or "-"
    out = [MARKER, f"# {t(lang, 'title', name=name)}", "", f"> {t(lang, 'disclaimer')}", ""]
    if not p.valid:
        out += [t(lang, "invalid_title"), "", t(lang, "invalid_text", path=ev.profile_path), ""]
        out += [f"- {e}" for e in p.errors] + [""]
        return "\n".join(out)

    laws = ", ".join(
        f"{LAW_SHORT[lang].get(i, i)} ({t(lang, 'consolidated')} {law.consolidated_as_of})"
        for i, law in ev.corpus.items()
    )
    out += [
        t(
            lang,
            "meta",
            path=ev.profile_path,
            reviewed=p.get("reviewed"),
            modules=", ".join(ev.modules),
            files=ev.files_read,
        ),
        "",
        t(lang, "meta2", laws=laws, ref=HUB_REF, at=ev.generated_at),
        "",
        t(lang, "summary"),
        "",
        f"| {t(lang, 'status_col')} | {t(lang, 'count_col')} |",
        "|---|---|",
    ]
    out += [f"| {t(lang, s)} | {ev.count(s)} |" for s in STATUSES]
    out.append("")

    household = sum(f.reason == "reason.household" for f in ev.findings)
    if household:
        out += [t(lang, "household", n=household, ref=_ref_link(ev, lang, "gdpr", "2")), ""]

    if p.unfilled or p.unknown or p.warnings or not recognised:
        out += [t(lang, "incomplete"), ""]
        if p.unfilled:
            out.append(t(lang, "unfilled", fields=", ".join(f"`{f}`" for f in p.unfilled)))
        if p.unknown:
            out.append(t(lang, "unknown", fields=", ".join(f"`{f}`" for f in p.unknown)))
        out += [t(lang, "warning", text=w) for w in p.warnings]
        if not recognised:
            out.append(t(lang, "language_note", value=language))
        out += ["", t(lang, "unknown_note"), ""]

    if ev.signals:
        out += [t(lang, "signals"), ""]
        for s in ev.signals:
            out.append(
                t(
                    lang,
                    "signal_line",
                    message=t(lang, s.code),
                    files=", ".join(f"`{f}`" for f in s.files),
                    field=s.field,
                    value=s.value,
                )
            )
        out.append("")

    applicable = [f for f in ev.findings if f.status != "not-applicable"]
    if applicable:
        out += [t(lang, "to_review"), ""]
        for f in applicable:
            out += _finding_md(ev, f, lang)

    skipped = [f for f in ev.findings if f.status == "not-applicable"]
    if skipped:
        out += [f"<details><summary>{t(lang, 'not_applicable', n=len(skipped))}</summary>", ""]
        for f in skipped:
            why = f" ({reason_text(f, lang)})" if f.reason else ""
            out.append(f"- `{f.item.id}`: {f.item.text('question', lang)}{why}")
        out += ["", "</details>", ""]
    return "\n".join(out)


def to_json(ev: Evaluation, language: str | None = None) -> str:
    lang, _ = normalise(language)
    p = ev.profile
    data = {
        "language": lang,
        "profile": {
            "path": ev.profile_path,
            "valid": p.valid,
            "errors": p.errors,
            "unfilled": p.unfilled,
            "unknown": p.unknown,
            "warnings": p.warnings,
        },
        "modules": ev.modules,
        "generated_at": ev.generated_at,
        "rules_ref": HUB_REF,
        "corpus": {i: law.consolidated_as_of for i, law in ev.corpus.items()},
        "summary": {s: ev.count(s) for s in STATUSES},
        "findings": [
            {
                "id": f.item.id,
                "status": f.status,
                "severity": f.item.severity,
                "applies": f.applies,
                "question": f.item.text("question", lang),
                "legal_refs": [{"law": r.law, "article": r.article} for r in f.item.legal_refs],
                "evidence": f.evidence,
                "reason": f.reason,
                "reason_text": reason_text(f, lang),
            }
            for f in ev.findings
        ],
        "signals": [
            {
                "code": s.code,
                "message": t(lang, s.code),
                "field": s.field,
                "value": s.value,
                "files": s.files,
            }
            for s in ev.signals
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def publish_texts(language: str | None = None) -> dict[str, str]:
    """Texts the publish script needs: issue title (and every language's, to find it)."""
    lang, _ = normalise(language)
    return {
        "lang": lang,
        "marker": MARKER,
        "issue_title": t(lang, "issue_title"),
        "issue_titles": "\n".join(t(code, "issue_title") for code in ("es", "en")),
        "run_link": t(lang, "run_link", url="RUN_URL"),
        "truncated": t(lang, "truncated"),
    }
