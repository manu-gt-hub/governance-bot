"""External text (feeds, web pages, advisories) inside a comment or an issue."""

from __future__ import annotations

import re

SAFE_URL = re.compile(r"https://[\w./~%?=&#:+,;@-]+")


def plain(text: str, limit: int = 300) -> str:
    """As plain text: no links, mentions, HTML or table breaks."""
    text = " ".join(text.split())[:limit]
    return re.sub(r"([\\`*_\[\]()<>|#!~])", r"\\\1", text).replace("@", "@\u200b")


def safe_url(url: str) -> str:
    """The address if it can go in a link as it is; empty otherwise."""
    return url if SAFE_URL.fullmatch(url) else ""
