"""The project's files that the evaluation may read, and the evidence found in them.

Only files matched by `evaluation.include` and not by `evaluation.exclude` are read.
Nothing is sent anywhere: this runs on the CI runner (or locally) only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

MAX_BYTES = 2_000_000
ALWAYS_EXCLUDED = (
    ".git/**",
    "**/.git/**",
    "**/node_modules/**",
    "**/.venv/**",
    "**/__pycache__/**",
)


@cache
def glob_regex(pattern: str) -> re.Pattern:
    """Glob with ** (any depth), * and ? matched against a POSIX relative path."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out, re.I)


def matches(path: str, patterns) -> bool:
    return any(glob_regex(p).fullmatch(path) for p in patterns)


@dataclass
class ProjectFiles:
    root: Path
    texts: dict[str, str]  # relative POSIX path -> extracted text
    skipped: list[str]  # included but unreadable (binary, too large)


def _pptx_text(path: Path) -> str:
    from pptx import Presentation

    parts = []
    for slide in Presentation(str(path)).slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                parts.append(shape.text_frame.text)
        if slide.has_notes_slide:
            parts.append(slide.notes_slide.notes_text_frame.text)
    return "\n".join(parts)


def _read(path: Path) -> str | None:
    if path.stat().st_size > MAX_BYTES:
        return None
    if path.suffix.lower() == ".pptx":
        try:
            return _pptx_text(path)
        except Exception:
            return None
    data = path.read_bytes()
    if b"\x00" in data[:8192]:
        return None
    return data.decode("utf-8", errors="ignore")


def collect(root: Path, include: list[str], exclude: list[str]) -> ProjectFiles:
    texts, skipped = {}, []
    include = include or ["**"]
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        if matches(rel, ALWAYS_EXCLUDED) or matches(rel, exclude) or not matches(rel, include):
            continue
        text = _read(path)
        if text is None:
            skipped.append(rel)
        else:
            texts[rel] = text
    return ProjectFiles(root, texts, skipped)


def find_evidence(files: ProjectFiles, paths, patterns, limit: int = 5) -> list[str]:
    """Files whose path matches a glob or whose text matches a pattern (case-insensitive)."""
    compiled = [re.compile(p, re.I) for p in patterns]
    found = []
    for rel, text in files.texts.items():
        if matches(rel, paths) or any(c.search(text) for c in compiled):
            found.append(rel)
            if len(found) == limit:
                break
    return found
