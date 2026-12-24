"""The review as a pull request comment. Advisory texts come from outside: they are escaped."""

from __future__ import annotations

import re
from itertools import groupby

from common.lang import normalise
from common.markdown import plain, safe_url
from vulnerabilities.platforms import LATEST

MARKER = "<!-- governance-bot-vulnerability-report -->"  # finds the comment / issue to update
MAX_LINKS = 3

TEXTS = {
    "es": {
        "title": "Vulnerabilidades publicadas",
        "blocked": "❌ **Hay que resolver algo antes de fusionar.**",
        "ok": "✅ **Nada que impida fusionar.**",
        "summary": "Revisado el {date} en OSV.dev y CISA KEV: {packages} librerías y "
        "{n_platforms} lenguajes, servidores y acciones de GitHub.",
        "platforms": "Lenguajes, servidores y acciones",
        "unknown": "Sin revisar (no se reconoce la imagen o la versión)",
        "rebuild": "⚠️ **Reconstruir la imagen de `{name}` {version}:** {id} se está explotando "
        "desde hace poco. La etiqueta ya trae el arreglo, pero una imagen construida antes no.",
        "group": "{n} fallos conocidos, sin arreglo todavía en esa rama",
        "added": "Esta PR añade o cambia {added}.",
        "none": "No hay vulnerabilidades publicadas para esas versiones. No significa que no "
        "haya ninguna: solo que nadie la ha publicado todavía.",
        "errors": "No se ha podido comprobar todo",
        "table": "| Paquete | Fallo | Por qué importa | Arreglo | Dónde se publicó |",
        "new": "la trae esta PR",
        "exploited": "**se está explotando**",
        "malicious": "**paquete malicioso**",
        "accepted": "aceptado: {reason}",
        "old": "ya estaba",
        "fixed": "subir a {versions}",
        "nofix": "sin versión corregida",
        "how": "Para aceptar una por un tiempo, añádela a `security-exceptions.toml` con motivo "
        "y fecha de caducidad.",
        "run_link": "[Ejecución e informe completo]({url})",
        "truncated": "…(recortado: el informe completo está en el artefacto de la ejecución)",
    },
    "en": {
        "title": "Published vulnerabilities",
        "blocked": "❌ **Something must be solved before merging.**",
        "ok": "✅ **Nothing prevents merging.**",
        "summary": "Checked on {date} against OSV.dev and CISA KEV: {packages} libraries and "
        "{n_platforms} languages, servers and GitHub Actions.",
        "platforms": "Languages, servers and actions",
        "unknown": "Not reviewed (image or version not recognised)",
        "rebuild": "⚠️ **Rebuild the image of `{name}` {version}:** {id} started being exploited "
        "recently. The tag already has the fix, but an image built before does not.",
        "group": "{n} known flaws, not fixed yet in that branch",
        "added": "This PR adds or changes {added}.",
        "none": "No published vulnerabilities for those versions. It does not mean there are "
        "none: only that nobody has published one yet.",
        "errors": "Not everything could be checked",
        "table": "| Package | Flaw | Why it matters | Fix | Where it was disclosed |",
        "new": "brought by this PR",
        "exploited": "**being exploited**",
        "malicious": "**malicious package**",
        "accepted": "accepted: {reason}",
        "old": "already there",
        "fixed": "upgrade to {versions}",
        "nofix": "no fixed version",
        "how": "To accept one for a while, add it to `security-exceptions.toml` with a reason "
        "and an expiry date.",
        "run_link": "[Run and full report]({url})",
        "truncated": "…(truncated: the full report is in the run's artifact)",
    },
}


def _row(f: dict, t: dict) -> str:
    why = [t[k] for k in ("malicious", "exploited", "new") if f[k]] or [t["old"]]
    if f["severity"]:
        why.append(plain(f["severity"].lower()))
    if f["accepted"]:
        why.append(t["accepted"].format(reason=plain(f["accepted"])))
    fix = t["fixed"].format(versions=plain(", ".join(f["fixed"]))) if f["fixed"] else t["nofix"]
    urls = [f"https://osv.dev/vulnerability/{f['id']}", *f["links"]]
    safe = [u for u in urls if safe_url(u)]
    links = " · ".join(f"[{i}]({u})" for i, u in enumerate(safe[: MAX_LINKS + 1], 1))
    mark = "❌ " if f["blocks"] else ""
    flaw = f"{f['id']}: {plain(f['summary'], 140)}"
    what = f"{mark}`{f['name']}` {_shown(f['version'])}"
    return f"| {what} | {flaw} | {', '.join(why)} | {fix} | {links} |"


def _shown(version: str) -> str:
    return version.replace(f".{LATEST}", "")


def _rows(findings: list[dict], t: dict) -> list[str]:
    """One row per flaw, but a single one for the pending flaws of a moving language image."""
    single, pending = [], []
    for f in findings:
        moving = f["ecosystem"] == "Bitnami" and f["version"].endswith(LATEST)
        (pending if moving and not f["blocks"] and not f["accepted"] else single).append(f)
    rows = [_row(f, t) for f in single]
    pending.sort(key=lambda f: (f["name"], f["version"]))
    for (name, version), group in groupby(pending, key=lambda f: (f["name"], f["version"])):
        flaws = list(group)
        links = " · ".join(
            f"[{f['id']}](https://osv.dev/vulnerability/{f['id']})" for f in flaws[:MAX_LINKS]
        )
        text = t["group"].format(n=len(flaws))
        rows.append(
            f"| `{name}` {_shown(version)} | {text} | {t['old']} | {t['nofix']} | {links} |"
        )
    return rows


def to_markdown(result: dict, language: str | None = None) -> str:
    t = TEXTS[normalise(language)[0]]
    summary = t["summary"].format(**result, n_platforms=len(result["platforms"]))
    if result["added"] is not None:
        summary += " " + t["added"].format(**result)
    verdict = t["blocked"] if result["blocked"] else t["ok"]
    out = [MARKER, f"# {t['title']}", "", verdict, "", summary, ""]
    if result["errors"]:
        out += [f"**{t['errors']}**", "", *(f"- {plain(e)}" for e in result["errors"]), ""]
    for f in result["rebuild"]:
        out += [t["rebuild"].format(**f | {"version": _shown(f["version"])}), ""]
    if result["findings"]:
        out += [t["table"], "|---|---|---|---|---|", *_rows(result["findings"], t)]
        out += ["", t["how"]]
    elif not result["errors"]:
        out.append(t["none"])
    for key in ("platforms", "unknown"):
        if result[key]:
            names = ", ".join(f"`{re.sub(r'[^ -_a-z~]|`', '', _shown(n))}`" for n in result[key])
            out += ["", f"{t[key]}: {names}"]
    return "\n".join(out) + "\n"


def publish_texts(language: str | None = None) -> dict[str, str]:
    """What scripts/publish-report.sh needs."""
    t = TEXTS[normalise(language)[0]]
    return {
        "marker": MARKER,
        "issue_title": t["title"],
        "issue_titles": "\n".join(x["title"] for x in TEXTS.values()),
        "run_link": t["run_link"].format(url="RUN_URL"),
        "truncated": t["truncated"],
    }
