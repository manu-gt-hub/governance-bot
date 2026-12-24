"""Report languages. Code and keys stay in English; what people read is translated.

The language comes from DEFAULT_LANGUAGE (a repository variable) or --language, and
accepts names or codes: "spanish", "español", "es", "english", "inglés", "en".
"""

from __future__ import annotations

from common.lang import ALIASES, DEFAULT, normalise  # noqa: F401 (re-exported)

STRINGS: dict[str, dict[str, str]] = {
    "es": {
        "title": "Informe de cumplimiento normativo: {name}",
        "issue_title": "Informe de cumplimiento normativo",
        "disclaimer": (
            "Lista de riesgos y obligaciones con su base legal. **No es un dictamen de "
            "cumplimiento**: la herramienta solo ve el perfil y los ficheros del repositorio, no "
            "contratos ni infraestructura real. «Evidencia encontrada» significa que hay "
            "documentación relacionada, no que sea suficiente. Los puntos «Para abogado» deben "
            "revisarse con un profesional."
        ),
        "invalid_title": "## ❌ El perfil no es válido",
        "invalid_text": "`{path}` tiene errores y no se ha evaluado:",
        "meta": (
            "**Perfil:** `{path}`, revisado el {reviewed} · **Módulos:** {modules} · "
            "**Ficheros leídos:** {files}"
        ),
        "meta2": "**Normas:** {laws} · **Reglas:** governance-bot `{ref}` · **Generado:** {at}",
        "consolidated": "consolidado",
        "summary": "## Resumen",
        "status_col": "Estado",
        "count_col": "Puntos",
        "incomplete": "## Perfil incompleto",
        "unfilled": "- **Sin rellenar (TODO):** {fields}",
        "unknown": "- **Marcados como `unknown`:** {fields}",
        "warning": "- **Aviso:** {text}",
        "unknown_note": (
            "Un campo desconocido nunca se trata como «no»: los puntos que dependen de él salen "
            "como «Falta evidencia»."
        ),
        "language_note": "- **Aviso:** idioma «{value}» no reconocido; se usa el inglés.",
        "signals": "## Señales en el código que el perfil no declara",
        "signal_line": "- 🔴 {message} ({files}), pero `{field}` es `{value}`. Revisar el perfil.",
        "to_review": "## Puntos a revisar",
        "not_applicable": "No aplican según el perfil ({n})",
        "item": "- **Punto:** `{id}` (gravedad {severity})",
        "legal": "- **Base legal:** {refs}",
        "situation": "- **Situación:** {reason}",
        "files": "- **Ficheros relacionados:** {files}",
        "advice": "- **Qué hacer:** {advice}",
        "art": "art.",
        "risk": "🔴 Riesgo",
        "needs-lawyer": "⚖️ Para abogado",
        "missing-evidence": "🟡 Falta evidencia",
        "ok": "✅ Evidencia encontrada",
        "not-applicable": "⚪ No aplica",
        "high": "alta",
        "medium": "media",
        "low": "baja",
        "reason.household": "uso doméstico",
        "household": (
            "ℹ️ **Uso doméstico declarado:** {n} puntos de protección de datos no aplican "
            "({ref}, apartado 2.c). Deja de valer si lo usa otra persona fuera de casa, un "
            "cliente o una empresa, o si se publica: entonces hay que poner "
            "`household_use: false`. Las demás normas y la seguridad se siguen revisando."
        ),
        "reason.unknown": "No se sabe si aplica: el perfil no lo dice ({fields}).",
        "reason.lawyer_with_docs": (
            "Requiere valoración de un abogado. Hay documentación relacionada."
        ),
        "reason.lawyer_without_docs": (
            "Requiere valoración de un abogado. No se ha encontrado documentación."
        ),
        "reason.evidence_found": "Se ha encontrado documentación relacionada.",
        "reason.no_evidence": "No se ha encontrado evidencia en los ficheros del proyecto.",
        "signal.ai": "El código usa una librería de IA o LLM",
        "signal.payments": "El código usa una pasarela de pago",
        "signal.trackers": "El código carga analítica o rastreadores",
        "signal.personal_data": "El código maneja campos que parecen datos personales",
        "run_link": "[Ejecución y artefacto con el informe completo]({url})",
        "truncated": "…(recortado: el informe completo está en el artefacto de la ejecución)",
    },
    "en": {
        "title": "Regulatory compliance report: {name}",
        "issue_title": "Compliance report",
        "disclaimer": (
            "List of risks and obligations with their legal basis. **This is not a compliance "
            "opinion**: the tool only sees the profile and the repository files, not contracts "
            'or real infrastructure. "Evidence found" means related documentation exists, not '
            'that it is sufficient. Items "For a lawyer" must be reviewed by a professional.'
        ),
        "invalid_title": "## ❌ The profile is not valid",
        "invalid_text": "`{path}` has errors and was not evaluated:",
        "meta": (
            "**Profile:** `{path}`, reviewed on {reviewed} · **Modules:** {modules} · "
            "**Files read:** {files}"
        ),
        "meta2": "**Laws:** {laws} · **Rules:** governance-bot `{ref}` · **Generated:** {at}",
        "consolidated": "consolidated",
        "summary": "## Summary",
        "status_col": "Status",
        "count_col": "Items",
        "incomplete": "## Incomplete profile",
        "unfilled": "- **Not filled in (TODO):** {fields}",
        "unknown": "- **Set to `unknown`:** {fields}",
        "warning": "- **Warning:** {text}",
        "unknown_note": (
            'An unknown field is never treated as "no": the items that depend on it show as '
            '"Missing evidence".'
        ),
        "language_note": '- **Warning:** language "{value}" not recognised; English is used.',
        "signals": "## Signals in the code that the profile does not declare",
        "signal_line": "- 🔴 {message} ({files}), but `{field}` is `{value}`. Review the profile.",
        "to_review": "## Items to review",
        "not_applicable": "Not applicable according to the profile ({n})",
        "item": "- **Item:** `{id}` (severity {severity})",
        "legal": "- **Legal basis:** {refs}",
        "situation": "- **Status:** {reason}",
        "files": "- **Related files:** {files}",
        "advice": "- **What to do:** {advice}",
        "art": "art.",
        "risk": "🔴 Risk",
        "needs-lawyer": "⚖️ For a lawyer",
        "missing-evidence": "🟡 Missing evidence",
        "ok": "✅ Evidence found",
        "not-applicable": "⚪ Not applicable",
        "high": "high",
        "medium": "medium",
        "low": "low",
        "reason.household": "household use",
        "household": (
            "ℹ️ **Household use declared:** {n} data protection items do not apply "
            "({ref}, paragraph 2.c). It stops being true if someone outside the household, a "
            "client or a company uses it, or if it is published: set `household_use: false` "
            "then. The other laws and security are still reviewed."
        ),
        "reason.unknown": "Unknown whether it applies: the profile does not say ({fields}).",
        "reason.lawyer_with_docs": "Needs a lawyer's assessment. Related documentation exists.",
        "reason.lawyer_without_docs": "Needs a lawyer's assessment. No documentation was found.",
        "reason.evidence_found": "Related documentation was found.",
        "reason.no_evidence": "No evidence was found in the project files.",
        "signal.ai": "The code uses an AI or LLM library",
        "signal.payments": "The code uses a payment gateway",
        "signal.trackers": "The code loads analytics or trackers",
        "signal.personal_data": "The code handles fields that look like personal data",
        "run_link": "[Run and artifact with the full report]({url})",
        "truncated": "…(truncated: the full report is in the run's artifact)",
    },
}
LAW_SHORT = {
    "es": {"gdpr": "RGPD", "lopdgdd": "LOPDGDD", "lssi": "LSSI"},
    "en": {"gdpr": "GDPR", "lopdgdd": "LOPDGDD", "lssi": "LSSI"},
}


def t(lang: str, key: str, **params) -> str:
    return STRINGS[lang][key].format(**params)
