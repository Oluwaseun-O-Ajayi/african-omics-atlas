"""Tests for the harvester parsing, record creation, validation and indicators.

Run with:  python -m pytest -q
"""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import atlas_lib as lib  # noqa: E402
import harvest_openalex as h  # noqa: E402
import triage  # noqa: E402
import validate  # noqa: E402

FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "openalex_works.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ctx():
    return h.build_context()


@pytest.fixture(scope="module")
def vctx():
    from jsonschema import Draft202012Validator, FormatChecker
    return {
        "validator": Draft202012Validator(lib.load_json(lib.SCHEMA_DIR / "study.schema.json"),
                                          format_checker=FormatChecker()),
        "terms": lib.load_terms(),
        "repositories": lib.load_repositories(),
        "africa": lib.african_iso3(),
    }


# ------------------------------------------------------------------ vocabularies

def test_country_vocabulary_has_54_member_states():
    countries = lib.load_countries()
    assert sum(c["un_member"] for c in countries) == 54
    assert {"NGA", "GHA", "ZAF", "EGY", "KEN"} <= lib.african_iso3()


def test_every_african_country_in_one_subregion():
    regions = {c["m49_subregion"] for c in lib.load_countries()}
    assert regions == {"Northern Africa", "Western Africa", "Middle Africa", "Eastern Africa", "Southern Africa"}


# --------------------------------------------------------------- harvester parse

def test_candidate_from_institution_records(ctx):
    c = h.work_to_candidate(FIXTURE["results"][0], ctx, "test")
    assert c["doi"] == "10.1007/s11306-026-02554-x"
    assert c["pmid"] == "43026460"
    assert c["pmcid"] == "PMC13768401"
    assert c["first_author"]["countries"] == ["NGA"]
    assert c["first_author"]["orcid"] == "0000-0002-0584-6932"
    assert c["senior_author"]["countries"] == ["ZAF"]
    assert [p["name"] for p in c["corresponding_authors"]] == ["Ukamaka U. Eze"]
    assert c["authors_with_african_affiliation"] == 3
    assert "metabolomics" in c["guesses"]["omics_types"]
    assert "GC-MS" in c["guesses"]["platforms"]
    assert c["guesses"]["sample_countries_mentioned"] == ["NGA"]


def test_country_from_raw_affiliation_when_no_institution(ctx):
    c = h.work_to_candidate(FIXTURE["results"][1], ctx, "test")
    assert c["first_author"]["countries"] == ["NGA"]
    assert "repository_or_preprint" in c["flags"]
    assert "no_abstract" in c["flags"]


@pytest.mark.parametrize("text,expected", [
    ("plasma from Nigerian women", ["NGA"]),
    ("samples collected in Niger and Mali", ["MLI", "NER"]),
    ("Niger Delta crude oil", []),
    ("patients in Guinea-Bissau", ["GNB"]),
    ("Papua New Guinea cohort", []),
    ("children in South Sudan", ["SSD"]),
    ("Sudanese prostate cancer patients", ["SDN"]),
    ("Ghanaian and Kenyan volunteers", ["GHA", "KEN"]),
    ("a study in Ivory Coast", ["CIV"]),
])
def test_country_mentions(ctx, text, expected):
    found = h.guess_fields(text, ctx["african_names"])["sample_countries_mentioned"]
    assert sorted(found) == sorted(expected)


@pytest.mark.parametrize("raw,expected", [
    ("Dept of Biochemistry, University of Lagos, Lagos, Nigeria", "NGA"),
    ("Bissau, Guinea-Bissau", "GNB"),
    ("Malabo, Equatorial Guinea", "GNQ"),
    ("Mayo Clinic, Rochester, MN, USA", "USA"),
    ("Niger Delta University, Wilberforce Island, Bayelsa State, Nigeria", "NGA"),
])
def test_country_from_text(ctx, raw, expected):
    assert h.country_from_text(raw, ctx["name_to_iso3"]) == expected


# ------------------------------------------------------------ record creation

def _record_from_fixture(ctx):
    c = h.work_to_candidate(FIXTURE["results"][0], ctx, "test")
    return triage.candidate_to_record(c, "AOA999999", "tester", omics_types=["metabolomics"],
                                      platforms=["GC-MS"], organism_group="animal",
                                      sample_countries=["NGA"])


def test_triaged_record_is_valid(ctx, vctx):
    record = _record_from_fixture(ctx)
    errors = validate.check_record(record, Path("AOA999999.yaml"), vctx)
    assert errors == []


def test_validator_rejects_bad_records(ctx, vctx):
    base = _record_from_fixture(ctx)

    bad = copy.deepcopy(base)
    bad["omics_types"] = ["genome_sequencing"]
    assert any("controlled vocabulary" in e for e in validate.check_record(bad, Path("AOA999999.yaml"), vctx))

    bad = copy.deepcopy(base)
    bad["status"] = "verified"
    errs = validate.check_record(bad, Path("AOA999999.yaml"), vctx)
    assert any("not_reviewed" in e for e in errs)

    bad = copy.deepcopy(base)
    bad["sample_origin"]["countries"] = ["XXX"]
    assert any("ISO 3166" in e for e in validate.check_record(bad, Path("AOA999999.yaml"), vctx))

    bad = copy.deepcopy(base)
    bad["data"] = {"status": "public_repository", "evidence": "stated"}
    assert any("no deposits" in e for e in validate.check_record(bad, Path("AOA999999.yaml"), vctx))

    bad = copy.deepcopy(base)
    bad["sample_origin"]["countries"] = ["GBR"]
    for role in ("first_author", "senior_author"):
        bad["authorship"][role]["countries"] = ["GBR"]
    bad["authorship"]["corresponding_authors"] = []
    assert any("out of scope" in e for e in validate.check_record(bad, Path("AOA999999.yaml"), vctx))

    assert any("does not match id" in e for e in validate.check_record(base, Path("AOA000001.yaml"), vctx))


# ------------------------------------------------------------------ indicators

def _rec(first, senior, meas=None, deposits=None, data_status="public_repository", fund=None):
    return {
        "authorship": {"first_author": {"name": "a", "countries": first},
                       "senior_author": {"name": "b", "countries": senior}},
        "measurement": {"countries": meas or [], "evidence": "stated" if meas else "not_stated"},
        "data": {"status": data_status, "evidence": "stated", "deposits": deposits or []},
        "funding": {"countries": fund or [], "evidence": "stated" if fund else "not_stated"},
        "sample_origin": {"countries": ["NGA"], "evidence": "stated"},
    }


def test_indicator_categories():
    africa, repos = lib.african_iso3(), lib.load_repositories()
    r = _rec(["NGA", "GBR"], ["GBR", "NGA"], meas=["ZAF"],
             deposits=[{"repository": "MetaboLights", "accession": "MTBLS1"}], fund=["USA", "NGA"])
    ind = lib.indicators(r, africa, repos)
    assert ind == {"leadership": "co_led", "measurement": "in_africa",
                   "data_custody": "abroad", "funding": "mixed",
                   "ethics": "not_reviewed", "benefit_sharing": "not_reviewed"}
    r2 = _rec(["NGA"], ["GHA"], data_status="not_stated")
    ind2 = lib.indicators(r2, africa, repos)
    assert ind2["leadership"] == "african_led"
    assert ind2["measurement"] == "unknown"
    assert ind2["data_custody"] == "not_deposited"
    assert ind2["funding"] == "unknown"
    r3 = _rec([], ["USA"])
    assert lib.leadership(r3, africa) == "unknown"


def test_unlisted_african_repository_counts_as_held_in_africa():
    africa, repos = lib.african_iso3(), lib.load_repositories()
    r = _rec(["KEN"], ["KEN"], deposits=[{"repository": "University of Nairobi data repository",
                                           "accession": "UON-1", "operator_country": "KEN"}])
    assert lib.data_custody(r, africa, repos) == "in_africa"


def test_osi_arithmetic_and_threshold():
    rows = ([{"leadership": "african_led", "measurement": "in_africa", "data_custody": "abroad",
              "funding": "external"}] * 6 +
            [{"leadership": "co_led", "measurement": "abroad", "data_custody": "not_deposited",
              "funding": "mixed"}] * 4)
    out = lib.osi(rows)
    d = out["dimensions"]
    assert d["leadership"]["score"] == 80.0      # (6 + 0.5*4) / 10
    assert d["measurement"]["score"] == 60.0     # 6 / 10
    assert d["data_custody"]["score"] == 0.0
    assert d["funding"]["score"] == 20.0         # (0.5*4) / 10
    assert out["osi"] == 40.0
    assert lib.osi(rows[:9])["osi"] is None      # below 10 assessed: not published


def test_osi_excludes_unknown_from_denominator():
    rows = [{"leadership": "african_led", "measurement": "unknown", "data_custody": "not_reviewed",
             "funding": "unknown"}] * 3
    d = lib.osi(rows)["dimensions"]
    assert d["leadership"]["assessed"] == 3
    assert d["measurement"]["assessed"] == 0
    assert d["measurement"]["score"] is None


def test_all_published_records_validate():
    import subprocess
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py")],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout



def test_ethics_oversight_relative_to_sampling_country():
    r = _rec(["NGA"], ["NGA"])
    r["ethics"] = {"approval": "approved", "approvals": [{"body": "A", "country": "GBR"}], "consent": "individual",
                   "benefit_sharing": "not_applicable", "evidence": "stated"}
    assert lib.ethics_oversight(r) == "outside_sample_country"
    r["ethics"]["approvals"].append({"body": "B", "country": "NGA"})
    assert lib.ethics_oversight(r) == "in_sample_country"
    r["ethics"] = {"approval": "not_required", "evidence": "stated"}
    assert lib.ethics_oversight(r) == "not_required"
    r["sample_origin"]["countries"] = []
    r["ethics"] = {"approval": "approved", "approvals": [{"body": "A", "country": "GBR"}], "evidence": "stated"}
    assert lib.ethics_oversight(r) == "approved"
