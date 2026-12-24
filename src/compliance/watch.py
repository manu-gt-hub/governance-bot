"""Daily watcher of official legal sources (BOE, EDPB, AEPD, AESIA): new items -> issue body.

Corpus law texts are not compared here: `fetch-corpus` re-downloads them and the workflow
opens a PR when the consolidated text changed.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from common import feeds
from compliance import MODULE_DIR
from compliance.i18n import normalise

SOURCES = MODULE_DIR / "watch.yml"
STATE = MODULE_DIR / "watch-state.json"

TEXTS = {
    "es": {
        "title": "Vigilancia legal {date}",
        "intro": (
            "Novedades de fuentes oficiales que pueden afectar al corpus o a las checklists. "
            "Revisa cada una y marca la casilla cuando esté decidida: si crea o cambia una "
            "obligación, actualiza `modules/compliance/checklists/` (y `corpus/sources.yml` si "
            "hace falta citar un artículo nuevo) en un PR. Esto no es asesoramiento legal."
        ),
        "errors": "Fuentes que han fallado",
        "seeded": "Fuentes nuevas inicializadas sin informar (primera ejecución)",
    },
    "en": {
        "title": "Legal watch {date}",
        "intro": (
            "News from official sources that may affect the corpus or the checklists. Review "
            "each one and tick it when decided: if it creates or changes an obligation, update "
            "`modules/compliance/checklists/` (and `corpus/sources.yml` if a new article must "
            "be cited) in a PR. This is not legal advice."
        ),
        "errors": "Sources that failed",
        "seeded": "New sources seeded without reporting (first run)",
    },
}


def run(out: Path, language: str | None = None, today: dt.date | None = None, fetcher=None):
    today = today or dt.date.today()
    lang, _ = normalise(language)
    texts = TEXTS[lang]
    config = feeds.load_sources(SOURCES)
    results, state = feeds.run(
        config, feeds.load_state(STATE), today, fetcher=fetcher or feeds.fetch
    )
    changed = feeds.save_state(STATE, state)
    body = feeds.to_markdown(
        results, texts["title"].format(date=today.isoformat()), texts["intro"], texts
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / "watch.md").write_text(body, encoding="utf-8")
    (out / "title.txt").write_text(texts["title"].format(date=today.isoformat()), "utf-8")
    return results, changed
