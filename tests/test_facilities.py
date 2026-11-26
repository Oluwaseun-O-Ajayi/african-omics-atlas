"""Facility registry: registration file -> checked entry with an AOAF identifier, linked to studies."""
import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402
import facilities as F  # noqa: E402
from conftest import copy_seed_repo  # noqa: E402

GOOD = {"format": "aoa-facility/1", "name": "Centre for Human Metabolomics", "institution": "North-West University",
        "country": "ZAF", "city": "Potchefstroom", "website": "https://example.org/chm", "contact_email": "chm@example.org",
        "platforms": ["GC-MS", "LC-MS"], "instruments": [{"vendor": "LECO", "model": "Pegasus 4D", "count": 2, "year_installed": 2015}],
        "services": ["metabolomics", "training"],
        "access_terms": {"own_institution": "free", "students": "free", "academic_african": "cost_recovery",
                         "academic_international": "collaboration", "industry": "commercial_rate"},
        "fee_notes": "Fee waivers for African early-career researchers on request.",
        "description": "Untargeted GCxGC-TOFMS metabolomics.",
        "registrant": {"name": "Ada Obi", "orcid": "0000-0002-1825-0097", "role": "Facility manager"},
        "declarations": {"authorised": True, "accurate": True, "public": True}}


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    copy_seed_repo(tmp_path, ("data",))
    monkeypatch.setattr(F, "DIR", tmp_path / "data" / "facilities")
    monkeypatch.setattr(F, "LEDGER", tmp_path / "data" / "facility_ids.csv")
    monkeypatch.setattr(lib, "STUDIES_DIR", tmp_path / "data" / "studies")
    return tmp_path


def run(tmp, d):
    f = tmp / "issue.md"
    f.write_text("### Registration file\n\n```json\n" + json.dumps(d) + "\n```\n", encoding="utf-8")
    out = tmp / "r.json"
    F.main(["--body-file", str(f), "--issue", "3", "--author", "ada", "--out", str(out), "--offline"])
    return json.loads(out.read_text(encoding="utf-8"))


def test_register_link_and_update(sandbox):
    res = run(sandbox, GOOD)
    assert res["ok"] and res["created"] and res["id"] == "AOAF00001"
    fac = yaml.safe_load((F.DIR / "AOAF00001.yaml").read_text(encoding="utf-8"))
    assert fac["studies"] == ["AOA000002"]          # the rabies metabolomics study was measured there
    assert fac["instruments"][0]["count"] == 2
    assert fac["access_terms"]["students"] == "free" and fac["access_terms"]["industry"] == "commercial_rate"
    assert "academic_national" not in fac["access"] and "industry" in fac["access"]
    again = run(sandbox, {**GOOD, "description": "Updated description."})
    assert again["ok"] and not again["created"] and again["id"] == "AOAF00001"
    assert len(F.read_ledger(F.LEDGER)) == 1
    assert F.validate_all(F.DIR, F.LEDGER) == []


def test_errors(sandbox):
    bad = {**GOOD, "country": "FRA", "platforms": ["other"], "services": [], "registrant": {"name": "A", "orcid": "1"},
           "access_terms": {"industry": "not_offered"},
           "declarations": {}, "website": "example.org"}
    res = run(sandbox, bad)
    text = " ".join(res["errors"])
    for frag in ("located in African countries", "name the platform", "Services", "Your name", "ORCID", "Declarations", "Website", "Access and fees"):
        assert frag in text, frag
    assert F.read_ledger(F.LEDGER) == []
