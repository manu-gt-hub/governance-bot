"""The architecture report (Markdown for people, JSON for tools), in the chosen language."""

from __future__ import annotations

import json
import os

from radar.catalog import AREAS
from radar.evaluate import STATUSES, Evaluation, Finding
from radar.i18n import normalise, t

MARKER = "<!-- governance-bot-architecture-report -->"  # finds the comment / issue to update
HUB_REF = os.environ.get("HUB_REF", "main")
OPEN = ("review", "consider", "explore", "unknown")  # need a look; the rest collapsed
# Only the most relevant open findings are shown in full: a radar that lists everything gets
# ignored. "review" (a hold pattern in use) always shows; then adopt before trial before
# assess, security and AI before the rest. Everything else open is listed in one line each.
MAX_DETAILED = 5
AREA_PRIORITY = ("security", "ai", "data", "models", "deployment", "testing", "software")
RING_PRIORITY = ("hold", "adopt", "trial", "assess")


def _priority(f: Finding) -> tuple:
    p = f.pattern
    return (
        f.status != "review",
        f.status == "unknown",
        RING_PRIORITY.index(p.ring) if p.ring in RING_PRIORITY else 9,
        AREA_PRIORITY.index(p.area) if p.area in AREA_PRIORITY else 9,
        p.id,
    )


def split_open(ev: Evaluation) -> tuple[list[Finding], list[Finding]]:
    """Open findings shown in full (at most MAX_DETAILED, plus every "review") and the rest."""
    ranked = sorted((f for f in ev.findings if f.status in OPEN), key=_priority)
    reviews = [f for f in ranked if f.status == "review"]
    others = [f for f in ranked if f.status in ("consider", "explore")]
    room = max(MAX_DETAILED - len(reviews), 0)
    detailed = reviews + others[:room]
    rest = [f for f in ranked if f not in detailed]
    return detailed, rest


def _finding_md(f: Finding, lang: str) -> list[str]:
    p = f.pattern
    links = " · ".join(f"[{s.title}]({s.url})" for s in p.sources)
    lines = [
        f"### {t(lang, f.status)} · {p.text('title', lang)}",
        "",
        t(lang, "ring", ring=t(lang, p.ring), area=p.area, id=p.id),
        t(lang, "why", text=p.text("summary", lang)),
        t(lang, "when_not", text=p.text("when_not", lang)),
    ]
    if f.unknown_fields:
        lines.append(t(lang, "unknown_line", fields=", ".join(f"`{x}`" for x in f.unknown_fields)))
    if f.evidence:
        lines.append(t(lang, "signals", files=", ".join(f"`{x}`" for x in f.evidence)))
    lines.append(t(lang, "sources", links=links))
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
    out += [
        t(
            lang,
            "meta",
            path=ev.profile_path,
            reviewed=p.get("reviewed"),
            areas=", ".join(ev.areas) or "-",
            files=ev.files_read,
        ),
        "",
        t(lang, "meta2", ref=HUB_REF, at=ev.generated_at),
        "",
    ]
    if ev.skipped_areas:
        out += [t(lang, "skipped_areas", areas=", ".join(ev.skipped_areas)), ""]
    out += [
        t(lang, "summary"),
        "",
        f"| {t(lang, 'status_col')} | {t(lang, 'count_col')} |",
        "|---|---|",
    ]
    out += [f"| {t(lang, s)} | {ev.count(s)} |" for s in STATUSES]
    out.append("")

    if p.unfilled or p.unknown or p.warnings or not recognised:
        out += [t(lang, "incomplete"), ""]
        if p.unfilled:
            out.append(t(lang, "unfilled", fields=", ".join(f"`{f}`" for f in p.unfilled)))
        if p.unknown:
            out.append(t(lang, "unknown_fields", fields=", ".join(f"`{f}`" for f in p.unknown)))
        out += [t(lang, "warning", text=w) for w in p.warnings]
        if not recognised:
            out.append(t(lang, "language_note", value=language))
        out.append("")

    detailed, rest = split_open(ev)
    if detailed:
        out += [t(lang, "to_review"), ""]
        for f in detailed:
            out += _finding_md(f, lang)
    if rest:
        label = t(lang, "more", n=len(rest))
        out += [f"<details><summary>{label}</summary>", ""]
        for f in rest:
            out.append(f"- {t(lang, f.status)} · `{f.pattern.id}`: {f.pattern.text('title', lang)}")
        out += ["", "</details>", ""]

    for status in ("in-use", "avoided", "not-applicable"):
        group = [f for f in ev.findings if f.status == status]
        if not group:
            continue
        label = t(lang, "collapsed", label=t(lang, status), n=len(group))
        out += [f"<details><summary>{label}</summary>", ""]
        for f in group:
            files = f" ({', '.join(f'`{x}`' for x in f.evidence)})" if f.evidence else ""
            out.append(f"- `{f.pattern.id}`: {f.pattern.text('title', lang)}{files}")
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
        "areas": ev.areas,
        "skipped_areas": ev.skipped_areas,
        "catalog_ref": HUB_REF,
        "generated_at": ev.generated_at,
        "summary": {s: ev.count(s) for s in STATUSES},
        "findings": [
            {
                "id": f.pattern.id,
                "area": f.pattern.area,
                "ring": f.pattern.ring,
                "status": f.status,
                "title": f.pattern.text("title", lang),
                "evidence": f.evidence,
                "unknown_fields": f.unknown_fields,
                "sources": [{"title": s.title, "url": s.url} for s in f.pattern.sources],
            }
            for f in ev.findings
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def publish_texts(language: str | None = None) -> dict[str, str]:
    """Texts the publish script needs: marker, issue title (and every language's)."""
    lang, _ = normalise(language)
    return {
        "lang": lang,
        "marker": MARKER,
        "issue_title": t(lang, "issue_title"),
        "issue_titles": "\n".join(t(code, "issue_title") for code in ("es", "en")),
        "run_link": t(lang, "run_link", url="RUN_URL"),
        "truncated": t(lang, "truncated"),
    }


__all__ = ["AREAS", "MARKER", "publish_texts", "to_json", "to_markdown"]
