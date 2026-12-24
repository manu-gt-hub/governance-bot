"""Parsing of the official sources, on small inline samples (no network)."""

import datetime as dt

from compliance.sources import Article, LawText, parse_boe_articles, parse_eurlex_articles, render

BOE_XML = """<?xml version="1.0" encoding="utf-8"?>
<response><data><texto>
  <bloque id="a10" tipo="precepto" titulo="Artículo 10">
    <version id_norma="X" fecha_publicacion="20020712" fecha_vigencia="20021012">
      <p class="articulo">Artículo 10. Texto antiguo.</p>
      <p class="parrafo">1. Antiguo.</p>
    </version>
    <version id_norma="Y" fecha_publicacion="20140510" fecha_vigencia="20140511">
      <p class="articulo">Artículo 10. Información general.</p>
      <p class="parrafo">1. Vigente <a href="#">con enlace</a>.</p>
      <blockquote><p class="nota_pie">Nota de modificación</p></blockquote>
    </version>
    <version id_norma="Z" fecha_publicacion="20990101" fecha_vigencia="20990102">
      <p class="articulo">Artículo 10. Futuro.</p>
      <p class="parrafo">1. Aún no vigente.</p>
    </version>
  </bloque>
</texto></data></response>""".encode()

EURLEX_HTML = """<html><body>
<div class="eli-subdivision" id="art_13">
  <p class="title-article-norm">Artículo&#160;13</p>
  <div class="eli-title"><p class="stitle-article-norm">Información que deberá facilitarse</p></div>
  <div class="norm"><span class="no-parag">1.&#160;&#160;</span>
    <div class="norm inline-element"><p class="norm">►C1 Cuando se obtengan datos ◄</p>
      <div class="grid-list"><span>a)&#160;</span><p>la identidad del responsable;</p></div>
    </div>
  </div>
</div>
<div class="eli-subdivision" id="art_14"><p class="title-article-norm">Artículo 14</p></div>
</body></html>"""


def test_boe_takes_the_wording_in_force_today():
    [a] = parse_boe_articles(BOE_XML, ["10"], dt.date(2026, 11, 11))
    assert a.title == "Información general"
    assert a.paragraphs == ["1. Vigente con enlace."]  # notes (blockquote) left out
    assert a.version_date == "2014-05-11"


def test_eurlex_article_text_without_editorial_markers():
    [a] = parse_eurlex_articles(EURLEX_HTML, ["13"])
    assert a.title == "Información que deberá facilitarse"
    assert a.paragraphs == ["1. Cuando se obtengan datos", "a) la identidad del responsable;"]


def test_render_has_front_matter_and_anchors():
    text = LawText(
        meta={
            "id": "lssi",
            "title": "Ley 34/2002",
            "jurisdiction": "ES",
            "official_url": "https://www.boe.es/x",
            "boe_id": "BOE-A-2002-13758",
            "modules": ["core"],
        },
        consolidated_as_of="2025-12-18",
        source_url="https://www.boe.es/x",
        articles=[Article("10", "Información general", ["1. Texto."], "2014-05-11")],
    )
    md = render(text, dt.date(2026, 11, 11))
    assert md.startswith("---\nid: lssi\n")
    assert "consolidated_as_of: '2025-12-18'" in md
    assert '<a id="art-10"></a>\n\n## Artículo 10. Información general' in md
