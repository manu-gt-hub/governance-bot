"""Download law texts from official sources and render them as corpus Markdown.

Only official sources are used: the BOE open data API (consolidated Spanish legislation)
and the EU Publications Office (Cellar) for consolidated EU acts. Text is copied
verbatim; only whitespace and editorial markers (corrigenda arrows) are removed.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

import yaml

from compliance import MODULE_DIR

USER_AGENT = "governance-bot-corpus-fetcher/0.1"
BOE_API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/{id}/{part}"
CELLAR = "http://publications.europa.eu/resource/celex/{celex}"
SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
SOURCES = MODULE_DIR / "corpus" / "sources.yml"


@dataclass
class Article:
    number: str
    title: str
    paragraphs: list[str]
    version_date: str | None = None  # date this wording is in force (BOE only)


@dataclass
class LawText:
    meta: dict
    consolidated_as_of: str
    source_url: str
    articles: list[Article]


def _get(url: str, accept: str, params: dict | None = None) -> bytes:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    headers = {"User-Agent": USER_AGENT, "Accept": accept, "Accept-Language": "spa"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read()


def load_sources() -> list[dict]:
    return yaml.safe_load(SOURCES.read_text(encoding="utf-8"))["laws"]


# -- BOE ---------------------------------------------------------------------------------


def boe_metadata(xml: bytes) -> dict:
    meta = ET.fromstring(xml).find("data/metadatos")  # noqa: S314 - official BOE XML
    return {child.tag: (child.text or "").strip() for child in meta} if meta is not None else {}


def parse_boe_articles(xml: bytes, wanted: list[str], today: dt.date) -> list[Article]:
    """Articles from the consolidated text: for each one, the wording in force today."""
    root = ET.fromstring(xml)  # noqa: S314 - official BOE XML
    blocks = {b.get("titulo"): b for b in root.iter("bloque") if b.get("tipo") == "precepto"}
    out = []
    for number in wanted:
        block = blocks.get(f"Artículo {number}")
        if block is None:
            raise ValueError(f"article {number} not found in the BOE text")
        versions = [
            v for v in block.findall("version") if v.get("fecha_vigencia", "") <= f"{today:%Y%m%d}"
        ]
        version = versions[-1]
        title, paragraphs = "", []
        for p in version.findall("p"):
            text = " ".join("".join(p.itertext()).split())
            if not text:
                continue
            if p.get("class") == "articulo":
                title = re.sub(rf"^Artículo\s+{re.escape(number)}\.\s*", "", text)
            else:
                paragraphs.append(text)
        date = version.get("fecha_vigencia", "")
        out.append(
            Article(number, title.rstrip("."), paragraphs, f"{date[:4]}-{date[4:6]}-{date[6:]}")
        )
    return out


def fetch_boe(law: dict, today: dt.date) -> LawText:
    meta = boe_metadata(_get(BOE_API.format(id=law["boe_id"], part="metadatos"), "application/xml"))
    text = _get(BOE_API.format(id=law["boe_id"], part="texto"), "application/xml")
    updated = meta.get("fecha_actualizacion", "")[:8]
    return LawText(
        meta=law,
        consolidated_as_of=f"{updated[:4]}-{updated[4:6]}-{updated[6:]}",
        source_url=law["official_url"],
        articles=parse_boe_articles(text, law["articles"], today),
    )


# -- EUR-Lex (Cellar) -------------------------------------------------------------------------

MARKERS = re.compile(r"[►▼◄]\s*[A-Z]?\d*|^\s*[▼►]\S*\s*$")
BLOCK_TAGS = {"p", "div", "li", "tr", "table"}


class _ArticleHTML(HTMLParser):
    """Collects the text of each <div class="eli-subdivision" id="art_N">."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.articles: dict[str, list[str]] = {}
        self._current: str | None = None
        self._depth = 0
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self._current is None:
            m = re.fullmatch(r"art_(\d+[a-z]*)", a.get("id") or "")
            if tag == "div" and m and "eli-subdivision" in (a.get("class") or ""):
                self._current, self._depth, self._buf = m.group(1), 1, []
            return
        if tag == "div":
            self._depth += 1
        if tag in BLOCK_TAGS:
            self._buf.append("\n")

    def handle_endtag(self, tag):
        if self._current is None:
            return
        if tag in BLOCK_TAGS:
            self._buf.append("\n")
        if tag == "div":
            self._depth -= 1
            if self._depth == 0:
                self.articles[self._current] = "".join(self._buf).split("\n")
                self._current = None

    def handle_data(self, data):
        if self._current is not None:
            self._buf.append(data)


def _clean_lines(lines: list[str]) -> list[str]:
    out: list[str] = []
    for line in lines:
        line = " ".join(MARKERS.sub(" ", line.replace("\xa0", " ")).split())
        if not line:
            continue
        # "1." or "a)" alone on a line: the text is on the next one
        if out and re.fullmatch(r"(\d+\.|[a-z]\)|[ivx]+\))", out[-1]):
            out[-1] = f"{out[-1]} {line}"
        else:
            out.append(line)
    return out


def parse_eurlex_articles(html: str, wanted: list[str]) -> list[Article]:
    parser = _ArticleHTML()
    parser.feed(html)
    out = []
    for number in wanted:
        lines = _clean_lines(parser.articles.get(number, []))
        if not lines or not re.fullmatch(rf"Artículo {re.escape(number)}", lines[0]):
            raise ValueError(f"article {number} not found in the EUR-Lex text")
        out.append(Article(number, lines[1], lines[2:]))
    return out


def latest_consolidated_celex(celex: str) -> str:
    """Newest consolidated version of an act ('0' + celex + '-YYYYMMDD')."""
    base = "0" + celex[1:]
    query = (
        "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> SELECT DISTINCT ?c WHERE "
        f'{{ ?w cdm:resource_legal_id_celex ?c . FILTER(STRSTARTS(STR(?c), "{base}-")) }}'
    )
    data = json.loads(_get(SPARQL, "application/sparql-results+json", {"query": query}))
    found = sorted(b["c"]["value"] for b in data["results"]["bindings"])
    if not found:
        raise ValueError(f"no consolidated version of {celex}")
    return found[-1]


def fetch_eurlex(law: dict) -> LawText:
    consolidated = latest_consolidated_celex(law["celex"])
    url = CELLAR.format(celex=consolidated)
    html = _get(url, "application/xhtml+xml, text/html;q=0.9").decode("utf-8")
    date = consolidated.split("-")[1]
    return LawText(
        meta=law | {"consolidated_celex": consolidated},
        consolidated_as_of=f"{date[:4]}-{date[4:6]}-{date[6:]}",
        source_url=url,
        articles=parse_eurlex_articles(html, law["articles"]),
    )


# -- Markdown --------------------------------------------------------------------------------


def render(text: LawText, retrieved_on: dt.date) -> str:
    m = text.meta
    front = {
        "id": m["id"],
        "title": m["title"],
        "jurisdiction": m["jurisdiction"],
        "language": "es",
        "official_url": m["official_url"],
        **({"eli": m["eli"]} if m.get("eli") else {}),
        **({"celex": m["celex"]} if m.get("celex") else {}),
        **({"consolidated_celex": m["consolidated_celex"]} if m.get("consolidated_celex") else {}),
        **({"boe_id": m["boe_id"]} if m.get("boe_id") else {}),
        "consolidated_as_of": text.consolidated_as_of,
        "retrieved_on": retrieved_on.isoformat(),
        "source_url": text.source_url,
        **({"in_force_dates": m["in_force_dates"]} if m.get("in_force_dates") else {}),
        "modules": m["modules"],
        "excerpt": True,
    }
    lines = [
        "---",
        yaml.safe_dump(front, allow_unicode=True, sort_keys=False, width=1000).strip(),
        "---",
        "",
        f"# {m['title']}",
        "",
        "Verbatim excerpt of the official consolidated text (only the articles the checklists "
        "cite). Generated by `python -m compliance fetch-corpus`; do not edit by hand.",
        "",
    ]
    for a in text.articles:
        lines += [f'<a id="art-{a.number}"></a>', "", f"## Artículo {a.number}. {a.title}", ""]
        if a.version_date:
            lines += [f"_Redacción vigente desde {a.version_date}._", ""]
        for p in a.paragraphs:
            lines += [p, ""]
    return "\n".join(lines).rstrip() + "\n"


def corpus_path(law: dict) -> Path:
    return MODULE_DIR / "corpus" / law["jurisdiction"].lower() / f"{law['id']}.md"


def fetch_all(today: dt.date | None = None) -> list[Path]:
    today = today or dt.date.today()
    written = []
    for law in load_sources():
        text = fetch_boe(law, today) if law["source"] == "boe" else fetch_eurlex(law)
        path = corpus_path(law)
        path.parent.mkdir(parents=True, exist_ok=True)
        new = render(text, today)
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        # retrieved_on alone does not count as a change (keeps diffs meaningful)
        if re.sub(r"retrieved_on: .*", "", old) != re.sub(r"retrieved_on: .*", "", new):
            path.write_text(new, encoding="utf-8", newline="\n")
            written.append(path)
    return written
