"""Platform and omics guesses, including those filled from full-text Methods."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import harvest_openalex as oa  # noqa: E402
from pipeline import enrich as E  # noqa: E402


def plats(text):
    return set(oa.guess_fields(text, {})["platforms"])


def test_new_platforms_detected():
    assert "ICP-MS" in plats("Elements were measured by ICP-MS after digestion.")
    assert "ICP-MS" in plats("inductively coupled plasma mass spectrometry")
    assert "vibrational_spectroscopy" in plats("ATR-FTIR spectra were collected")
    assert "vibrational_spectroscopy" in plats("Raman spectroscopy of serum")
    assert "mass_cytometry" in plats("immune profiling by CyTOF")
    assert "DI-MS" in plats("direct infusion mass spectrometry")
    assert "LC-optical" in plats("analysed by HPLC-DAD")
    assert "microarray" in plats("a lectin microarray was used")
    assert "metallomics" in oa.guess_fields("a metallomics study", {})["omics_types"]


def test_no_false_platforms():
    assert "vibrational_spectroscopy" not in plats("as described by Raman et al. (2019)")
    assert "ambient-MS" not in plats("the DART trial enrolled patients")
    assert plats("A study of metabolic syndrome in Ghana") == set()


XML = """<article><body>
<sec sec-type="methods"><title>Methods</title><p>Plasma metabolites were profiled by UHPLC-QTOF-MS on an Agilent 6545.</p></sec>
</body></article>"""


def test_fulltext_methods_give_platform():
    sug = E.suggest_from_xml(XML, {}, [])
    assert "LC-MS" in sug["platforms"]


class OneTextClient:
    def get(self, *a, **k):
        return XML


class FakeStore:
    def __init__(self):
        self.row = {"key": "k1", "pmcid": "PMC1", "guesses": {"omics_types": ["metabolomics"], "platforms": []}}
        self.saved = {}

    def rows(self, where, order=None):
        return [self.row]

    def set(self, key, **f):
        self.saved.update(f)

    def commit(self):
        pass


def test_enrich_fills_missing_platform_only():
    st = FakeStore()
    E.enrich(st, OneTextClient(), {"name_to_iso3": {}})
    g = st.saved["guesses"]
    assert g["platforms"] == ["LC-MS"] and g["omics_types"] == ["metabolomics"]
    assert g["from_fulltext"] == ["platforms"]


class Down:
    calls = 0

    def get(self, *a, **k):
        from pipeline.http import HttpError
        Down.calls += 1
        raise HttpError("503")


def test_enrich_stops_when_server_down():
    st = FakeStore()
    st.rows = lambda where, order=None: [dict(st.row, key=f"k{i}") for i in range(40)]
    assert E.enrich(st, Down(), {"name_to_iso3": {}}, max_fails=4) == 0
    assert Down.calls == 4 and st.saved == {}
