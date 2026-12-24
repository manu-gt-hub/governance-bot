"""Report languages shared by every module: names or codes -> "es" | "en"."""

from __future__ import annotations

DEFAULT = "en"
ALIASES = {
    "es": "es",
    "spanish": "es",
    "español": "es",
    "espanol": "es",
    "castellano": "es",
    "en": "en",
    "english": "en",
    "inglés": "en",
    "ingles": "en",
}


def normalise(value: str | None) -> tuple[str, bool]:
    """(language code, recognised). Unknown or empty values fall back to English."""
    if not value or not value.strip():
        return DEFAULT, True
    code = ALIASES.get(value.strip().lower())
    return (code, True) if code else (DEFAULT, False)
