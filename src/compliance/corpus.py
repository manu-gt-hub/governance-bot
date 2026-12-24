"""The legal corpus: corpus/<jurisdiction>/<id>.md with YAML front matter.

Citations are only valid if the cited article is in the corpus.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import yaml

from compliance import MODULE_DIR

CORPUS_DIR = MODULE_DIR / "corpus"
ARTICLE_HEADING = re.compile(r"^## Artículo (\S+)\. (.+)$", re.M)


@dataclass(frozen=True)
class Law:
    id: str
    title: str
    jurisdiction: str
    official_url: str
    consolidated_as_of: str
    path: Path
    articles: dict[str, str]  # number -> title

    def article_url(self, number: str) -> str:
        """Link to the article inside the corpus file of this repository."""
        return f"modules/compliance/corpus/{self.jurisdiction.lower()}/{self.id}.md#art-{number}"


def parse_law(path: Path) -> Law:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError(f"{path}: missing front matter")
    front = yaml.safe_load(m.group(1))
    return Law(
        id=front["id"],
        title=front["title"],
        jurisdiction=front["jurisdiction"],
        official_url=front["official_url"],
        consolidated_as_of=str(front["consolidated_as_of"]),
        path=path,
        articles={n: t for n, t in ARTICLE_HEADING.findall(text)},
    )


@cache
def load_corpus(directory: Path = CORPUS_DIR) -> dict[str, Law]:
    laws = [parse_law(p) for p in sorted(directory.glob("*/*.md"))]
    return {law.id: law for law in laws}


def citation_error(law_id: str, article: str, corpus: dict[str, Law]) -> str | None:
    if law_id not in corpus:
        return f"law '{law_id}' is not in the corpus"
    if str(article) not in corpus[law_id].articles:
        return f"article {article} of '{law_id}' is not in the corpus"
    return None
