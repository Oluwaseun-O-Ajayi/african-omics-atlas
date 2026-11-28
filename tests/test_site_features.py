"""Record-improvement links, footer credit on record pages, and Atom feeds."""
import json
import xml.etree.ElementTree as ET

import atlas_lib as lib
import pages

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
