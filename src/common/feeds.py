"""Watchers of public sources: RSS/Atom feeds, web pages and the daily BOE summary.

A watcher only detects: it lists new items for a human to review in an issue. It never
changes rules, corpus or catalog by itself.

Sources are declared in YAML (modules/<module>/watch.yml):

    sources:
      - id: edpb-news            stable id, also the key in the state file
        name: EDPB news          shown in the issue
        type: feed               feed (RSS or Atom) | page (links in an HTML page) | boe-summary
        url: https://...
        area: ai                 optional grouping in the issue (architecture radar)
        link_pattern: '/news/'   page only: keep links whose URL matches this regex
        keywords: [ ... ]        optional: keep only items whose title matches one of them
                                 (overrides the top-level `keywords`; [] keeps everything)
        exclude_keywords: [...]  optional: drop items whose title matches one of them
                                 (added to the top-level `exclude_keywords`)

The state file keeps the ids already seen per source. A source without state is only
seeded on its first run (no items reported), so adding a source never floods an issue.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

import yaml

from common.markdown import plain, safe_url

USER_AGENT = "governance-bot-watcher/0.1 (+https://github.com/manu-gt-hub/governance-bot)"
BOE_SUMMARY = "https://www.boe.es/datosabiertos/api/boe/sumario/{date}"
MAX_SEEN = 1000  # ids kept per source in the state file
TYPES = {"feed", "page", "boe-summary"}
# link texts that are not titles (the same URL usually has a real title elsewhere)
GENERIC_LINK_TEXTS = {
    "leer mas",
    "leer más",
    "read more",
    "ver mas",
    "ver más",
    "mas informacion",
    "más información",
    "more",
}


@dataclass(frozen=True)
class Item:
    id: str  # usually the URL
    title: str
    url: str
    published: str = ""


@dataclass
class SourceResult:
    source: dict
    new: list[Item] = field(default_factory=list)
    seeded: bool = False  # first run: state created, nothing reported
    error: str = ""


def _get(url: str, accept: str) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read()


def _text(el: ET.Element | None) -> str:
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_feed(data: bytes) -> list[Item]:
    """Items of an RSS 2.0, RSS 1.0 (RDF) or Atom feed."""
    root = ET.fromstring(data)  # noqa: S314 - public https sources, and expat limits entity expansion
    items = []
    for el in root.iter():
        name = _local(el.tag)
        if name not in ("item", "entry"):
            continue
        children = {_local(c.tag): c for c in el}
        title = _text(children.get("title"))
        link = ""
        for c in el:
            if _local(c.tag) == "link":
                link = c.get("href") or _text(c)
                if c.get("rel") in (None, "alternate"):
                    break
        guid = _text(children.get("guid")) or _text(children.get("id")) or link
        date = ""
        for key in ("pubDate", "published", "updated", "date"):
            if key in children:
                date = _text(children[key])
                break
        if title or link:
            items.append(Item(guid or title, title, link, date))
    return items


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._buf = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._buf).split())))
            self._href = None


def parse_page(html: str, base_url: str, link_pattern: str = "") -> list[Item]:
    """Links of a web page on the same host, optionally only those matching a regex."""
    parser = _Links()
    parser.feed(html)
    host = urllib.parse.urlparse(base_url).netloc
    rx = re.compile(link_pattern) if link_pattern else None
    seen: dict[str, Item] = {}
    for href, text in parser.links:
        url = urllib.parse.urljoin(base_url, href).split("#")[0]
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https") or parsed.netloc != host or url == base_url:
            continue
        if rx and not rx.search(url):
            continue
        if len(text) < 8 or text.lower() in GENERIC_LINK_TEXTS:  # menus, icons, "Leer más"
            continue
        seen.setdefault(url, Item(url, text, url))
    return list(seen.values())


def parse_boe_summary(data: bytes) -> list[Item]:
    """Every published provision of a daily BOE summary (JSON from the open data API)."""
    sumario = json.loads(data)["data"]["sumario"]
    out = []

    def walk(node):
        if isinstance(node, dict):
            if "identificador" in node and "titulo" in node:
                url = node.get("url_html") or node.get("url_pdf") or ""
                if isinstance(url, dict):
                    url = url.get("texto", "")
                out.append(Item(node["identificador"], node["titulo"], url))
                return
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(sumario.get("diario", []))
    return out


def fetch(source: dict, today: dt.date) -> list[Item]:
    kind = source["type"]
    if kind == "feed":
        return parse_feed(_get(source["url"], "application/rss+xml, application/atom+xml, */*"))
    if kind == "page":
        html = _get(source["url"], "text/html").decode("utf-8", errors="ignore")
        return parse_page(html, source["url"], source.get("link_pattern", ""))
    if kind == "boe-summary":
        items = []
        for days in range(source.get("days", 3)):  # recent days: catches skipped runs
            date = today - dt.timedelta(days=days)
            try:
                items += parse_boe_summary(
                    _get(BOE_SUMMARY.format(date=f"{date:%Y%m%d}"), "application/json")
                )
            except urllib.error.HTTPError as exc:
                if exc.code != 404:  # 404: no BOE that day (Sunday)
                    raise
        return items
    raise ValueError(f"unknown source type {kind!r}")


def _fold(text: str) -> str:
    """Lower case without accents, so 'protección' matches 'proteccion'."""
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def matches_keywords(item: Item, keywords: list[str]) -> bool:
    if not keywords:
        return True
    title = _fold(item.title)
    return any(_fold(k) in title for k in keywords)


def load_sources(path: Path) -> dict:
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    for s in config.get("sources", []):
        if s.get("type") not in TYPES:
            raise ValueError(f"{s.get('id')}: type must be one of {sorted(TYPES)}")
    return config


def validate_sources(config: dict) -> list[str]:
    problems, seen = [], set()
    for s in config.get("sources", []):
        sid = s.get("id", "?")
        if sid in seen:
            problems.append(f"{sid}: duplicate id")
        seen.add(sid)
        for key in ("id", "name", "type"):
            if not s.get(key):
                problems.append(f"{sid}: missing {key}")
        if s.get("type") not in TYPES:
            problems.append(f"{sid}: type must be one of {sorted(TYPES)}")
        if s.get("type") != "boe-summary" and not str(s.get("url", "")).startswith("https://"):
            problems.append(f"{sid}: url must be https")
        if s.get("link_pattern"):
            try:
                re.compile(s["link_pattern"])
            except re.error as exc:
                problems.append(f"{sid}: bad link_pattern: {exc}")
    return problems


def run(
    config: dict,
    state: dict[str, list[str]],
    today: dt.date | None = None,
    fetcher=fetch,
) -> tuple[list[SourceResult], dict[str, list[str]]]:
    """New items per source and the updated state. Errors are reported, never raised."""
    today = today or dt.date.today()
    global_keywords = config.get("keywords", [])
    global_excluded = config.get("exclude_keywords", [])
    results, new_state = [], {k: list(v) for k, v in state.items()}
    for source in config.get("sources", []):
        result = SourceResult(source)
        try:
            items = fetcher(source, today)
        except Exception as exc:  # network, parsing: shown in the issue, never fatal
            result.error = f"{type(exc).__name__}: {exc}"[:300]
            results.append(result)
            continue
        sid = source["id"]
        seen = new_state.get(sid)
        ids = [i.id for i in items]
        if seen is None:
            result.seeded = True
            new_state[sid] = ids[:MAX_SEEN]
        else:
            keywords = source.get("keywords", global_keywords)
            excluded = global_excluded + source.get("exclude_keywords", [])
            fresh = [i for i in items if i.id not in seen]
            result.new = [
                i
                for i in fresh
                if matches_keywords(i, keywords)
                and not (excluded and matches_keywords(i, excluded))
            ]
            new_state[sid] = ([i.id for i in fresh] + seen)[:MAX_SEEN]
        results.append(result)
    return results, new_state


def load_state(path: Path) -> dict[str, list[str]]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_state(path: Path, state: dict[str, list[str]]) -> bool:
    """Writes the state only if it changed (avoids empty commits). True if written."""
    text = json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return True


def to_markdown(results: list[SourceResult], title: str, intro: str, labels: dict[str, str]) -> str:
    """Issue body. Empty string when there is nothing new and no source failed."""
    new = [r for r in results if r.new]
    errors = [r for r in results if r.error]
    if not new and not errors:
        return ""
    out = [f"# {title}", "", intro, ""]
    groups: dict[str, list[SourceResult]] = {}
    for r in new:
        groups.setdefault(r.source.get("area", ""), []).append(r)
    for area in sorted(groups):
        if area:
            out += [f"## {labels.get(area, area)}", ""]
        for r in groups[area]:
            out += [f"### {r.source['name']}", ""]
            for i in r.new:
                date = f" · {plain(i.published, 40)}" if i.published else ""
                title, url = plain(i.title or i.url), safe_url(i.url)
                out.append(f"- [ ] [{title}]({url}){date}" if url else f"- [ ] {title}{date}")
            out.append("")
    if errors:
        out += [f"## {labels.get('errors', 'Errors')}", ""]
        out += [
            f"- `{r.source['id']}` ({r.source.get('url', '')}): {plain(r.error)}" for r in errors
        ]
        out.append("")
    seeded = [r.source["id"] for r in results if r.seeded]
    if seeded:
        out += [f"_{labels.get('seeded', 'Seeded')}: {', '.join(seeded)}_", ""]
    return "\n".join(out)
