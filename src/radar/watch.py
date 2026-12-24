"""Monthly watcher of architecture sources, filtered to items that may change a decision.

New items go to one issue in this repository; a human decides which ones become catalog
patterns (a PR to modules/architecture/catalog/). Nothing is added to the catalog by itself.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from common import feeds
from common.lang import normalise
from radar import MODULE_DIR

SOURCES = MODULE_DIR / "watch.yml"
STATE = MODULE_DIR / "watch-state.json"

TEXTS = {
    "es": {
        "title": "Radar mensual {month}",
        "intro": (
            "Novedades del mes que pueden cambiar una decisión de arquitectura (filtradas por "
            "`modules/architecture/watch.yml`). Si algo es un patrón que quieres seguir, "
            "añádelo como ficha a `modules/architecture/catalog/` en un PR (con su anillo, "
            "cuándo aplica, cuándo no y la fuente). Marca la casilla al decidir y cierra el "
            "issue al terminar."
        ),
        "errors": "Fuentes que han fallado",
        "seeded": "Fuentes nuevas inicializadas sin informar (primera ejecución)",
        "software": "Arquitectura de software",
        "data": "Arquitectura de datos",
        "ai": "Arquitectura de IA",
        "deployment": "Despliegues",
        "testing": "Pruebas",
        "security": "Seguridad",
        "models": "Modelos",
    },
    "en": {
        "title": "Monthly radar {month}",
        "intro": (
            "This month's news that may change an architecture decision (filtered by "
            "`modules/architecture/watch.yml`). If something is a pattern you want to follow, "
            "add it as an entry to `modules/architecture/catalog/` in a PR (with its ring, "
            "when it applies, when not, and the source). Tick each item when decided and "
            "close the issue when done."
        ),
        "errors": "Sources that failed",
        "seeded": "New sources seeded without reporting (first run)",
        "software": "Software architecture",
        "data": "Data architecture",
        "ai": "AI architecture",
        "deployment": "Deployment",
        "testing": "Testing",
        "security": "Security",
        "models": "Models",
    },
}


def run(out: Path, language: str | None = None, today: dt.date | None = None, fetcher=None):
    today = today or dt.date.today()
    lang, _ = normalise(language)
    texts = TEXTS[lang]
    title = texts["title"].format(month=f"{today:%Y-%m}")
    config = feeds.load_sources(SOURCES)
    results, state = feeds.run(
        config, feeds.load_state(STATE), today, fetcher=fetcher or feeds.fetch
    )
    changed = feeds.save_state(STATE, state)
    body = feeds.to_markdown(results, title, texts["intro"], texts)
    out.mkdir(parents=True, exist_ok=True)
    (out / "watch.md").write_text(body, encoding="utf-8")
    (out / "title.txt").write_text(title, encoding="utf-8")
    return results, changed
