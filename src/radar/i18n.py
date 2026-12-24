"""Texts of the architecture report. Code and keys stay in English."""

from __future__ import annotations

from common.lang import normalise  # noqa: F401 (re-exported)

STRINGS: dict[str, dict[str, str]] = {
    "es": {
        "title": "Radar de arquitectura: {name}",
        "issue_title": "Radar de arquitectura",
        "disclaimer": (
            "Patrones del catálogo que podrían aplicar a este proyecto según su perfil. Son "
            "**recomendaciones para revisar**, no un veredicto sobre la arquitectura: la "
            "herramienta solo ve `architecture.yml` y los ficheros del repositorio. «En uso» "
            "significa que hay señales en el código, no que esté bien implementado."
        ),
        "invalid_title": "## ❌ El perfil no es válido",
        "invalid_text": "`{path}` tiene errores y no se ha evaluado:",
        "meta": (
            "**Perfil:** `{path}`, revisado el {reviewed} · **Áreas:** {areas} · "
            "**Ficheros leídos:** {files}"
        ),
        "meta2": "**Catálogo:** governance-bot `{ref}` · **Generado:** {at}",
        "skipped_areas": "**Áreas sin aplicar según el perfil:** {areas}",
        "summary": "## Resumen",
        "status_col": "Estado",
        "count_col": "Patrones",
        "incomplete": "## Perfil incompleto",
        "unfilled": "- **Sin rellenar (TODO):** {fields}",
        "unknown_fields": "- **Marcados como `unknown`:** {fields}",
        "warning": "- **Aviso:** {text}",
        "language_note": "- **Aviso:** idioma «{value}» no reconocido; se usa el inglés.",
        "to_review": "## Para revisar",
        "more": "Otros patrones que podrían aplicar, de menor prioridad ({n})",
        "collapsed": "{label} ({n})",
        "ring": "- **Anillo:** {ring} · **Área:** {area} · `{id}`",
        "why": "- **Qué aporta:** {text}",
        "when_not": "- **Cuándo no:** {text}",
        "signals": "- **Señales en:** {files}",
        "unknown_line": "- **Falta en el perfil:** {fields}",
        "sources": "- **Fuentes:** {links}",
        "review": "🔁 Revisar (desaconsejado)",
        "consider": "💡 Considerar",
        "explore": "🔭 Explorar",
        "unknown": "❔ Sin datos",
        "in-use": "✅ En uso",
        "avoided": "👍 Evitado",
        "not-applicable": "⚪ No aplica",
        "adopt": "adoptar",
        "trial": "probar",
        "assess": "evaluar",
        "hold": "evitar",
        "run_link": "[Ejecución y artefacto con el informe completo]({url})",
        "truncated": "…(recortado: el informe completo está en el artefacto de la ejecución)",
    },
    "en": {
        "title": "Architecture radar: {name}",
        "issue_title": "Architecture radar",
        "disclaimer": (
            "Catalog patterns that may apply to this project according to its profile. They "
            "are **recommendations to review**, not a verdict on the architecture: the tool "
            'only sees `architecture.yml` and the repository files. "In use" means there are '
            "signs in the code, not that it is well implemented."
        ),
        "invalid_title": "## ❌ The profile is not valid",
        "invalid_text": "`{path}` has errors and was not evaluated:",
        "meta": (
            "**Profile:** `{path}`, reviewed on {reviewed} · **Areas:** {areas} · "
            "**Files read:** {files}"
        ),
        "meta2": "**Catalog:** governance-bot `{ref}` · **Generated:** {at}",
        "skipped_areas": "**Areas not applicable according to the profile:** {areas}",
        "summary": "## Summary",
        "status_col": "Status",
        "count_col": "Patterns",
        "incomplete": "## Incomplete profile",
        "unfilled": "- **Not filled in (TODO):** {fields}",
        "unknown_fields": "- **Set to `unknown`:** {fields}",
        "warning": "- **Warning:** {text}",
        "language_note": '- **Warning:** language "{value}" not recognised; English is used.',
        "to_review": "## To review",
        "more": "Other patterns that may apply, lower priority ({n})",
        "collapsed": "{label} ({n})",
        "ring": "- **Ring:** {ring} · **Area:** {area} · `{id}`",
        "why": "- **What it brings:** {text}",
        "when_not": "- **When not:** {text}",
        "signals": "- **Signs in:** {files}",
        "unknown_line": "- **Missing in the profile:** {fields}",
        "sources": "- **Sources:** {links}",
        "review": "🔁 Review (on hold)",
        "consider": "💡 Consider",
        "explore": "🔭 Explore",
        "unknown": "❔ Not enough data",
        "in-use": "✅ In use",
        "avoided": "👍 Avoided",
        "not-applicable": "⚪ Not applicable",
        "adopt": "adopt",
        "trial": "trial",
        "assess": "assess",
        "hold": "hold",
        "run_link": "[Run and artifact with the full report]({url})",
        "truncated": "…(truncated: the full report is in the run's artifact)",
    },
}


def t(lang: str, key: str, **params) -> str:
    return STRINGS[lang][key].format(**params)
