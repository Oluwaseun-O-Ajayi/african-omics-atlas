import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"


def test_french_dictionary_is_valid():
    d = json.loads((SITE / "i18n" / "fr.json").read_text(encoding="utf-8"))
    pats = d.pop("_patterns")
    assert len(d) > 500
    for en, fr in d.items():
        assert en == en.strip() and fr.strip(), en
        assert "—" not in fr, en  # no em dashes
    for en_re, fr in pats:
        re.compile(en_re.replace("(?:", "(?:"))
        assert fr.strip()


def test_switch_is_on_every_public_page():
    for page in ("index.html", "deposit.html", "facilities.html"):
        assert 'src="i18n.js"' in (SITE / page).read_text(encoding="utf-8"), page
