import pytest

from compliance.checklists import load_checklists, validate_rules
from compliance.i18n import STRINGS, normalise
from compliance.report import publish_texts


@pytest.mark.parametrize(
    "value,expected",
    [
        ("spanish", ("es", True)),
        ("Spanish", ("es", True)),
        ("español", ("es", True)),
        ("es", ("es", True)),
        ("english", ("en", True)),
        (" EN ", ("en", True)),
        ("", ("en", True)),
        (None, ("en", True)),
        ("french", ("en", False)),
    ],
)
def test_language_names_and_codes(value, expected):
    assert normalise(value) == expected


def test_every_text_exists_in_every_language():
    assert STRINGS["es"].keys() == STRINGS["en"].keys()


def test_checklists_need_every_language():
    [core] = load_checklists()
    item = core.items[0]
    core.items[0] = item.__class__(**{**item.__dict__, "question": {"es": "¿Algo?"}})
    assert any("question missing in en" in p for p in validate_rules([core]))


def test_publish_texts_find_the_issue_in_any_language():
    es, en = publish_texts("spanish"), publish_texts("english")
    assert es["issue_title"] == "Informe de cumplimiento normativo"
    assert en["issue_title"] == "Compliance report"  # title used before languages existed
    assert es["issue_titles"].split("\n") == [
        "Informe de cumplimiento normativo",
        "Compliance report",
    ]
    assert "RUN_URL" in es["run_link"]
