"""Record-improvement links, footer credit on record pages, and Atom feeds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import json  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402

import atlas_lib as lib  # noqa: E402
import pages  # noqa: E402

ATOM = "{http://www.w3.org/2005/Atom}"


def test_record_page_has_improve_links_and_founder_credit():
    rec = lib.load_record(lib.STUDIES_DIR / "AOA000001.yaml")
    html = pages.page(rec, None, "https://example.org/aoa", "African Omics Atlas", {"NGA": "Nigeria"})
    assert "Improve this record" in html
    assert 'data-mail-subject="Correction: AOA000001"' in html and 'data-mail-subject="Author update: AOA000001"' in html
    assert 'data-invite-subject="Your study is in the African Omics Atlas (AOA000001)"' in html
    assert "Founded by Oluwaseun O. Ajayi." in html and "../contact.js" in html and "../i18n.js" in html
    assert 'href="../get-involved.html"' in html


def test_feeds_by_country_and_omics(tmp_path):
    recs = [
        {"id": "AOA000010", "title": "Plasma proteomics in Lagos", "status": "indexed", "omics_types": ["proteomics"],
         "atlas_countries": ["NGA"], "journal": "J", "year": 2025, "provenance": {"created": "2026-11-20"}},
        {"id": "AOA000011", "title": "Seed metabolomics in Ghana", "status": "verified", "omics_types": ["metabolomics"],
         "atlas_countries": ["GHA"], "journal": "J", "year": 2024, "provenance": {"created": "2026-11-25"}},
        {"id": "AOA000012", "title": "Withdrawn study", "status": "withdrawn", "omics_types": ["proteomics"],
         "atlas_countries": ["NGA"], "provenance": {"created": "2026-11-26"}},
    ]
    idx = pages.write_feeds(tmp_path, recs, "https://example.org/aoa", "African Omics Atlas", {"NGA": "Nigeria", "GHA": "Ghana"}, "2026-11-27")
    assert idx == {"all": 2, "c/NGA": 1, "c/GHA": 1, "o/proteomics": 1, "o/metabolomics": 1, "c/NGA-proteomics": 1, "c/GHA-metabolomics": 1}
    root = ET.parse(tmp_path / "feeds" / "all.xml").getroot()
    ids = [e.find(ATOM + "id").text for e in root.findall(ATOM + "entry")]
    assert ids == ["https://example.org/aoa/s/AOA000011.html", "https://example.org/aoa/s/AOA000010.html"]  # newest first, no withdrawn
    assert json.loads((tmp_path / "feeds" / "index.json").read_text()) == idx


def _rec(rid, first, senior, orgs=(), status="indexed", year=2025):
    return {"id": rid, "title": f"Study {rid}", "status": status, "year": year, "omics_types": ["proteomics"],
            "sample_origin": {"countries": ["NGA"]}, "measurement": {"countries": []},
            "authorship": {"first_author": first, "senior_author": senior, "corresponding_authors": [senior]},
            "organisations": list(orgs)}


def test_profiles_and_institution_pages(tmp_path, monkeypatch):
    import profiles
    (tmp_path / "data").mkdir()
    monkeypatch.setattr(profiles, "OPTOUT", tmp_path / "optout.csv")
    (tmp_path / "optout.csv").write_text("orcid,date,note\n0000-0000-0000-0009,2026-11-27,asked\n", encoding="utf-8")
    ada = {"name": "Ada Obi", "orcid": "0000-0000-0000-0001", "institution": "University of Lagos", "countries": ["NGA"]}
    ben = {"name": "Ben Ade", "orcid": "0000-0000-0000-0002", "institution": "University of Ibadan", "countries": ["NGA"]}
    gone = {"name": "Opted Out", "orcid": "0000-0000-0000-0009", "institution": "X", "countries": ["NGA"]}
    nobody = {"name": "No Orcid", "institution": "Y", "countries": ["GHA"]}
    unilag = {"role": "first_author", "name": "University of Lagos", "ror": "https://ror.org/05rk03822", "ror_name": "University of Lagos", "ror_country": "NG"}
    recs = [_rec("AOA000001", ada, ben, [unilag]), _rec("AOA000002", ben, ada, year=2024), _rec("AOA000003", gone, nobody),
            _rec("AOA000004", ada, ben, status="withdrawn")]
    out = profiles.write_profiles(tmp_path, recs, "https://example.org/aoa", "African Omics Atlas", {"NGA": "Nigeria"})
    assert out == {"researchers": 2, "institutions": 1}
    page = (tmp_path / "r" / "0000-0000-0000-0001.html").read_text(encoding="utf-8")
    assert "Ada Obi" in page and "<dt>Studies in the Atlas</dt><dd>2</dd>" in page and "AOA000004" not in page
    assert "<dt>First author</dt><dd>1</dd>" in page and "<dt>Last author</dt><dd>1</dd>" in page and "no score" in page
    assert not (tmp_path / "r" / "0000-0000-0000-0009.html").exists()
    inst = (tmp_path / "o" / "05rk03822.html").read_text(encoding="utf-8")
    assert "University of Lagos" in inst and "First author&#x27;s institution" in inst and "AOA000001" in inst and "· Nigeria" in inst
    assert json.loads((tmp_path / "data" / "profiles.json").read_text()) == out


def test_study_page_links_profile_and_institution():
    rec = lib.load_record(lib.STUDIES_DIR / "AOA000001.yaml")
    html = pages.page(rec, None, "", "African Omics Atlas", {})
    orcid = rec["authorship"]["first_author"]["orcid"]
    assert f'href="../r/{orcid}.html">Profile</a>' in html


def test_stated_no_funding_is_its_own_category():
    africa = {"NGA"}
    rec = {"funding": {"countries": [], "funders": [], "evidence": "stated", "note": "no external funding"}}
    assert lib.funding(rec, africa) == "none"
    rec["funding"]["evidence"] = "not_stated"
    assert lib.funding(rec, africa) == "unknown"
    assert "none" in lib.DIMENSIONS["funding"]["excluded"]


def test_retraction_check_tags_record(tmp_path, monkeypatch):
    from pipeline import retractions
    monkeypatch.setattr(lib, "STUDIES_DIR", tmp_path)
    saved = {}
    monkeypatch.setattr(lib, "dump_record", lambda r, p: saved.setdefault(r["id"], r))
    recs = [{"id": "AOA000001", "status": "indexed", "identifiers": {"doi": "10.1/A"}, "tags": []},
            {"id": "AOA000002", "status": "indexed", "identifiers": {"doi": "10.1/b"}}]

    class C:
        def get(self, url, params=None, **k):
            assert "doi:10.1/a|10.1/b" == params["filter"]
            return {"results": [{"doi": "https://doi.org/10.1/a", "is_retracted": True}, {"doi": "https://doi.org/10.1/b", "is_retracted": False}]}

    out = retractions.check(C(), recs)
    assert out == {"checked": 2, "retracted": ["AOA000001"], "review": {}}
    assert saved["AOA000001"]["tags"] == ["retracted"] and "retracted" in saved["AOA000001"]["provenance"]["note"]


def test_funder_fill_from_metadata(tmp_path, monkeypatch):
    from pipeline import funders
    monkeypatch.setattr(lib, "STUDIES_DIR", tmp_path)
    saved = {}
    monkeypatch.setattr(lib, "dump_record", lambda r, p: saved.setdefault(r["id"], r))
    nr = {"countries": [], "evidence": "not_reviewed"}
    recs = [{"id": "AOA000001", "status": "indexed", "identifiers": {"doi": "10.1/a"}, "funding": dict(nr)},
            {"id": "AOA000002", "status": "indexed", "identifiers": {"doi": "10.1/b"}, "funding": dict(nr)},
            {"id": "AOA000003", "status": "indexed", "identifiers": {"doi": "10.1/c"}, "funding": dict(nr)},
            {"id": "AOA000004", "status": "verified", "identifiers": {"doi": "10.1/d"},
             "funding": {"countries": ["GBR"], "evidence": "stated"}}]

    class C:
        def get(self, url, params=None, **k):
            if url == funders.WORKS:
                assert "10.1/d" not in params["filter"]  # already reviewed records are left alone
                return {"results": [
                    {"doi": "https://doi.org/10.1/a", "funders": [{"id": "https://openalex.org/F1"}, {"id": "https://openalex.org/F2"}]},
                    {"doi": "https://doi.org/10.1/b", "funders": [{"id": "https://openalex.org/F1"}, {"id": "https://openalex.org/F3"}]},
                    {"doi": "https://doi.org/10.1/c", "funders": []}]}
            return {"results": [{"id": "https://openalex.org/F1", "display_name": "National Research Foundation", "country_code": "ZA"},
                                {"id": "https://openalex.org/F2", "display_name": "Wellcome Trust", "country_code": "GB"},
                                {"id": "https://openalex.org/F3", "display_name": "Unplaced Fund", "country_code": None}]}

    out = funders.fill(C(), recs)
    assert out == {"checked": 3, "filled": ["AOA000001"], "names_only": ["AOA000002"]}
    a = saved["AOA000001"]["funding"]
    assert a["countries"] == ["GBR", "ZAF"] and a["evidence"] == "structured_metadata"
    assert lib.funding(saved["AOA000001"], {"ZAF"}) == "mixed"
    # A funder without a country: names kept, no countries, so the study is never classed African-funded.
    assert saved["AOA000002"]["funding"]["countries"] == [] and lib.funding(saved["AOA000002"], {"ZAF"}) == "unknown"
    # No funder metadata is not evidence of no funding: the record is untouched.
    assert "AOA000003" not in saved and recs[2]["funding"]["evidence"] == "not_reviewed"


def test_catalog_record_is_slim_and_search_words_split(tmp_path):
    import build
    full = {"id": "AOA000009", "status": "indexed", "title": "T", "year": 2020, "omics_types": ["proteomics"],
            "platforms": ["LC-MS"], "atlas_countries": ["NGA"], "indicators": {"leadership": "african_led"},
            "authorship": {"first_author": {"name": "A B", "orcid": "0000", "institution": "U", "countries": ["NGA"]},
                           "senior_author": None, "corresponding_authors": [], "note": "long note"},
            "data": {"status": "public_repository", "deposits": [{"repository": "PRIDE", "accession": "PXD012345"}]},
            "funding": {"countries": [], "evidence": "not_reviewed"}, "measurement": {"countries": [], "evidence": "x"},
            "assays": [{"instrument_model": "Q Exactive"}], "provenance": {"source": "openalex_harvest"},
            "completeness": {"percent": 40, "missing": ["a"]}}
    c = build.catalog_record(full, {"NGA": {"name": "Nigeria"}})
    assert "assays" not in c and "provenance" not in c and c["completeness"] == {"percent": 40}
    assert c["data"]["deposits"] == [{"repository": "PRIDE"}]
    assert "pxd012345" in c["q"] and "exactive" in c["q"] and "nigeria" in c["q"]


def test_retraction_lists_related_papers_for_a_curator():
    from pipeline import retractions
    au = {"first_author": {"name": "Samuel Antwi-Baffour"}}
    recs = [{"id": "AOA000476", "status": "indexed", "tags": ["retracted"], "authorship": au,
             "title": "Proteomic analysis of microparticles isolated from malaria positive blood samples"},
            {"id": "AOA000431", "status": "indexed", "authorship": au,
             "title": "Integrative proteomic profiling of malaria-derived microparticles"},
            {"id": "AOA000500", "status": "indexed", "authorship": au, "title": "Malaria in pregnancy outcomes"},
            {"id": "AOA000501", "status": "indexed", "authorship": {"first_author": {"name": "Ama Mensah"}},
             "title": "Proteomic profiling of malaria microparticles"}]
    assert retractions.related(recs, ["AOA000476"]) == {"AOA000476": ["AOA000431"]}
