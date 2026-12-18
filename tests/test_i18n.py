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
    for page in ("index.html", "deposit.html", "facilities.html", "get-involved.html"):
        assert re.search(r'src="i18n\.js(\?v=[0-9a-f]+)?"', (SITE / page).read_text(encoding="utf-8")), page


def test_get_involved_page_is_fully_translated():
    from html.parser import HTMLParser
    d = json.loads((SITE / "i18n" / "fr.json").read_text(encoding="utf-8"))

    class Texts(HTMLParser):
        def __init__(self):
            super().__init__()
            self.skip, self.out = 0, []

        def handle_starttag(self, tag, attrs):
            self.skip += tag in ("script", "style", "pre", "code")

        def handle_endtag(self, tag):
            self.skip -= tag in ("script", "style", "pre", "code")

        def handle_data(self, data):
            t = re.sub(r"\s+", " ", data).strip()
            if t and not self.skip and re.search(r"[a-z]{3}", t) and t not in ("African Omics Atlas", "beta") and not re.fullmatch(r"[^@\s]+@[^@\s]+", t):
                self.out.append(t)

    p = Texts()
    p.feed((SITE / "get-involved.html").read_text(encoding="utf-8"))
    missing = [t for t in p.out if t not in d]
    assert not missing, missing


def test_new_home_and_about_text_is_translated():
    import json
    d = json.loads((SITE / "i18n" / "fr.json").read_text(encoding="utf-8"))
    for page, start, end in (("index.html", 'id="what"', "</section>"),):
        t = (SITE / page).read_text(encoding="utf-8")
        block = t[t.index(start):t.index(end, t.index(start))]
        texts = [re.sub(r"\s+", " ", x).strip() for x in re.findall(r">([^<]+)<", block)]
        missing = [x for x in texts if x and re.search(r"[a-z]{3}", x) and x not in d]
        assert not missing, missing
