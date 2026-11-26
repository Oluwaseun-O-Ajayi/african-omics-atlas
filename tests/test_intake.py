"""Self-service deposit: deposit file (aoa-deposit/1) -> checked record with a freshly minted AOA ID."""
import copy
import datetime as dt
import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402
import intake  # noqa: E402
import records  # noqa: E402
import release_embargo  # noqa: E402
from conftest import copy_seed_repo  # noqa: E402

BASE = {
    "format": "aoa-deposit/1",
    "stage": "preparing",
    "title": "Serum N-glycan profiles of sickle cell disease patients in Lagos",
    "topic": "Sickle cell disease",
    "depositor": {"name": "Ada Obi", "orcid": "0000-0002-1825-0097"},
    "organism_group": "human",
    "organisms": ["Homo sapiens"],
    "study_design": "case_control",
    "sample_types": ["serum"],
    "n_individuals": 120,
    "sample_countries": ["NGA"],
    "first_author": {"name": "Ada Obi", "country": "NGA"},
    "last_author": {"name": "Kunle Ade", "country": "NGA"},
    "facilities": [{"name": "Glycomics Core, University of Lagos", "country": "NGA"}],
    "assays": [{"omics_type": "glycomics", "platform": "LC-MS", "instrument_vendor": "Waters",
                "instrument_model": "SYNAPT G2-Si", "separation": "hilic", "ionization": ["esi"], "polarity": "positive",
                "glycan_release": ["pngase_f"], "fluorescent_label": "rapifluor"},
               {"omics_type": "glycomics", "platform": "other", "platform_other": "Nanopore glycan sensing",
                "additional_methods": "Custom solid-state nanopore, 10 kHz sampling"}],
    "data": {"status": "pending"},
    "funding": {"funders": [{"name": "Tertiary Education Trust Fund", "country": "NGA"}]},
    "ethics": {"approval": "approved", "approvals": [{"body": "UI/UCH Ethics Committee", "country": "NGA", "reference": "UI/EC/21/0123"}],
               "consent": "individual", "benefit_sharing": "not_applicable", "permits": []},
    "declarations": {"author": True, "accurate": True, "license": True},
}


def dep(**over):
    d = copy.deepcopy(BASE)
    for k, v in over.items():
        d[k] = v
    return d


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    copy_seed_repo(tmp_path, ("data", "schema"))
    monkeypatch.setattr(lib, "STUDIES_DIR", tmp_path / "data" / "studies")
    monkeypatch.setattr(lib, "LEDGER", tmp_path / "data" / "ids.csv")
    return tmp_path


def run(tmp, d, *extra, fenced=True):
    f = tmp / "issue.md"
    text = json.dumps(d, indent=1)
    f.write_text(f"### Deposit file\n\n```json\n{text}\n```\n" if fenced else text, encoding="utf-8")
    out = tmp / "result.json"
    intake.main(["--body-file", str(f), "--issue", "7", "--author", "ada", "--out", str(out), "--offline", *extra])
    return json.loads(out.read_text(encoding="utf-8"))


def test_orcid_checksum():
    assert intake.orcid_ok("0000-0002-1825-0097")
    assert intake.orcid_ok("0000-0003-0040-7217")
    assert not intake.orcid_ok("0000-0002-1825-0098")
    assert not intake.orcid_ok("1234")


def test_registration_mints_registered_id_and_keeps_other_methods(sandbox):
    res = run(sandbox, dep())
    assert res["ok"] and res["created"] and res["status"] == "registered" and res["id"] == "AOA000007"
    rec = lib.load_record(lib.STUDIES_DIR / "AOA000007.yaml")
    assert rec["status"] == "registered" and rec["registration"]["submitter_orcid"] == "0000-0002-1825-0097"
    assert rec["platforms"] == ["LC-MS", "other"]
    assert rec["assays"][1]["platform_other"] == "Nanopore glycan sensing"
    assert rec["assays"][1]["additional_methods"].startswith("Custom")
    assert all(a["evidence"] == "stated" for a in rec["assays"])
    assert lib.read_ledger()[-1]["kind"] == "registration"
    assert "registered in the African Omics Atlas under accession AOA000007" in res["message"]
    # Depositing the same study again returns the same ID.
    again = run(sandbox, dep(), fenced=False)
    assert again["ok"] and not again["created"] and again["id"] == "AOA000007"
    assert len(lib.read_ledger()) == 7


def test_published_and_dataset_deposits(sandbox):
    res = run(sandbox, dep(stage="published", doi="https://doi.org/10.9999/TEST.1",
                           data={"status": "public_repository", "deposits": [{"repository": "GlycoPOST", "accession": "GPST000123"}]}))
    assert res["ok"] and res["status"] == "indexed"
    rec = lib.load_record(lib.STUDIES_DIR / f"{res['id']}.yaml")
    assert rec["identifiers"]["doi"] == "10.9999/test.1" and "author-submitted" in rec["tags"]
    ds = run(sandbox, dep(stage="dataset", title="Plasma lipidomics of Kenyan pastoralists dataset", sample_countries=["KEN"],
                          assays=[{"omics_type": "lipidomics", "platform": "LC-MS"}],
                          data={"status": "public_repository", "deposits": [
                              {"repository": "other", "name": "University of Nairobi Data", "country": "KEN", "accession": "UON-2026-17"}]}))
    assert ds["ok"], ds
    rec = lib.load_record(lib.STUDIES_DIR / f"{ds['id']}.yaml")
    assert rec["publication_type"] == "dataset" and rec["identifiers"]["accession"] == "UON-2026-17"
    assert rec["data"]["deposits"][0]["operator_country"] == "KEN"


def test_clear_errors_and_nothing_minted(sandbox):
    bad = dep(depositor={"name": "Ada Obi", "orcid": "0000-0002-1825-0098"},
              last_author={"name": "Kunle Ade", "country": "XXX"},
              sample_types=["serum", "other"],
              assays=[{"omics_type": "glycomics", "platform": "LC-MS", "polarity": "sideways", "ionization": ["other"]}],
              funding={},
              declarations={"author": True, "accurate": False, "license": True})
    res = run(sandbox, bad)
    assert not res["ok"]
    text = " ".join(res["errors"])
    for frag in ("ORCID", "Last author", "Sample types: describe", "not in the vocabulary", "ionization_other",
                 "Funding", "tick all three"):
        assert frag in text, frag
    assert len(lib.read_ledger()) == 6


def test_embargo_routes_full_record_privately_and_releases(sandbox):
    priv = sandbox / "private"
    d = dep(stage="accepted", embargo_until=(dt.date.today() + dt.timedelta(days=200)).isoformat())
    public_attempt = run(sandbox, d)
    assert not public_attempt["ok"] and "private route" in public_attempt["message"]
    res = run(sandbox, d, "--private-dir", str(priv))
    assert res["ok"] and res["embargo"]
    rid = res["id"]
    stub = lib.load_record(lib.STUDIES_DIR / f"{rid}.yaml")
    assert stub["title"] == "Embargoed record" and "authorship" not in stub and stub["embargo"]["until"] == d["embargo_until"]
    assert (priv / f"{rid}.yaml").exists()
    # Release early on request: the full record replaces the stub and still validates.
    done = release_embargo.release(priv, {rid}, dt.date.today())
    assert done == [rid]
    full = lib.load_record(lib.STUDIES_DIR / f"{rid}.yaml")
    assert full["title"] == d["title"] and not full.get("embargo") and "embargo_private" not in full


def test_embargo_rules(sandbox):
    far = (dt.date.today() + dt.timedelta(days=4 * 366)).isoformat()
    res = run(sandbox, dep(stage="published", doi="10.9999/x.9", embargo_until=far), "--private-dir", str(sandbox / "p"))
    text = " ".join(res["errors"])
    assert "three years" in text and "unpublished" in text


def test_scope_rule(sandbox):
    res = run(sandbox, dep(sample_countries=["GBR"], first_author={"name": "A B", "country": "GBR"},
                           last_author={"name": "C D", "country": "USA"},
                           facilities=[{"name": "Lab", "country": "GBR"}]))
    assert not res["ok"] and "Scope" in " ".join(res["errors"])


def test_registered_record_can_be_published_and_withdrawn(sandbox):
    rid = run(sandbox, dep())["id"]
    assert records.main(["publish", rid, "--doi", "10.9999/x.2", "--year", "2026"]) == 0
    assert lib.load_record(lib.STUDIES_DIR / f"{rid}.yaml")["status"] == "indexed"
    assert records.main(["withdraw", rid, "--reason", "duplicate", "--superseded-by", "AOA000001"]) == 0
    rec = lib.load_record(lib.STUDIES_DIR / f"{rid}.yaml")
    assert rec["status"] == "withdrawn" and rec["withdrawal"]["superseded_by"] == "AOA000001"


def test_non_deposit_issue_is_rejected(sandbox):
    f = sandbox / "issue.md"
    f.write_text("Hello, please add my paper", encoding="utf-8")
    out = sandbox / "r.json"
    intake.main(["--body-file", str(f), "--out", str(out), "--offline"])
    assert not json.loads(out.read_text(encoding="utf-8"))["ok"]


def test_issue_form_has_single_deposit_field():
    form = yaml.safe_load((ROOT / ".github/ISSUE_TEMPLATE/deposit.yml").read_text(encoding="utf-8"))
    ids = [b["id"] for b in form["body"] if b["type"] != "markdown"]
    assert ids == ["deposit"], "the deposit page prefills ?deposit=…; keep the field id 'deposit'"


def test_web_form_uses_same_format_and_vocab():
    js = (ROOT / "site" / "deposit.js").read_text(encoding="utf-8")
    assert f'"{intake.FORMAT}"' in js
    for v in intake.DATA_STATUS:
        assert f"{v}:" in js, v
    for s in intake.STAGES:
        assert f"{s}:" in js, s


def _seal(d, pub):
    """Same construction as site/deposit.js: AES-256-GCM data key wrapped with RSA-OAEP-256."""
    import base64
    import os as _os
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    raw, iv = _os.urandom(32), _os.urandom(12)
    data = AESGCM(raw).encrypt(iv, json.dumps(d).encode(), None)
    key = pub.encrypt(raw, padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    enc = lambda b: base64.b64encode(b).decode()  # noqa: E731
    return {"format": intake.ENC_FORMAT, "alg": "RSA-OAEP-256+A256GCM", "key": enc(key), "iv": enc(iv), "data": enc(data)}


def test_sealed_embargo_deposit(sandbox, monkeypatch, tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    d = dep(stage="accepted", embargo_until=(dt.date.today() + dt.timedelta(days=90)).isoformat())
    env = _seal(d, k.public_key())
    # Without the key nothing is revealed.
    monkeypatch.delenv("AOA_DEPOSIT_PRIVATE_KEY", raising=False)
    res = run(sandbox, env, "--private-dir", str(tmp_path / "p"))
    assert not res["ok"] and d["title"] not in res["message"]
    # With the key: ID minted, public stub only, full record private.
    monkeypatch.setenv("AOA_DEPOSIT_PRIVATE_KEY", pem)
    res = run(sandbox, env, "--private-dir", str(tmp_path / "p"))
    assert res["ok"] and res["embargo"]
    stub = lib.load_record(lib.STUDIES_DIR / f"{res['id']}.yaml")
    assert stub["title"] == "Embargoed record" and (tmp_path / "p" / f"{res['id']}.yaml").exists()
    # Errors in a sealed deposit are reported without repeating any detail.
    bad = _seal(dep(stage="accepted", title="Secret glycan study of Accra cohort", embargo_until=d["embargo_until"],
                    declarations={}), k.public_key())
    res = run(sandbox, bad, "--private-dir", str(tmp_path / "p"))
    assert not res["ok"] and "Accra" not in res["message"]


def test_daily_limit(sandbox):
    today = dt.date.today()
    topics = ["serum glycans", "urine metabolites", "breast milk lipids", "saliva proteins", "cassava leaf metabolome",
              "dried blood spot acylcarnitines", "tilapia muscle proteome", "sorghum grain lipidome", "honey volatiles",
              "maize kernel metallome", "cowpea seed peptides", "goat milk oligosaccharides"]
    for t in topics[:intake.DAILY_LIMIT]:
        assert run(sandbox, dep(title=f"Profiling of {t} in a Nigerian study population"))["created"]
    assert intake.over_daily_limit(dep(), "ada", today)
    assert not intake.over_daily_limit(dep(depositor={"name": "X Y", "orcid": "0000-0003-0040-7217"}), "someone", today)


def test_free_information_keywords_and_related_outputs(sandbox):
    d = dep(keywords=["sickle cell", "Lagos", "sickle cell"], additional_information="First serum glycome of this cohort.\nCommunity advisory board involved.",
            related=[{"relation": "preprint", "identifier": "10.1101/2026.01.01.123456"}, {"relation": "code", "identifier": "https://github.com/x/y", "note": "analysis"}])
    res = run(sandbox, d)
    assert res["ok"], res
    rec = lib.load_record(lib.STUDIES_DIR / f"{res['id']}.yaml")
    assert rec["keywords"] == ["sickle cell", "Lagos"] and rec["additional_information"].startswith("First")
    assert [x["relation"] for x in rec["related"]] == ["preprint", "code"]
    bad = run(sandbox, dep(title="Another distinct deposit on Kenyan urine metabolites", related=[{"relation": "blog", "identifier": "x.y/z"}],
                           additional_information="x" * 3001))
    text = " ".join(bad["errors"])
    assert "3,000" in text and "kind of output" in text


def test_african_material_studied_outside_africa(sandbox):
    d = dep(title="Seed proteome of Ghanaian Moringa oleifera grown in Germany", sample_countries=[],
            first_author={"name": "Hans Weber", "country": "DEU"}, last_author={"name": "Eva Klein", "country": "DEU"},
            facilities=[{"name": "Proteomics core, Munich", "country": "DEU"}],
            funding={"funders": [{"name": "German Research Foundation", "country": "DEU"}]},
            organism_group="plant", sample_types=["seed_grain"],
            material_origin={"countries": ["GHA"], "description": "Moringa oleifera seeds from Ghana"},
            assays=[{"omics_type": "proteomics", "platform": "LC-MS"}])
    res = run(sandbox, d)
    assert res["ok"], res
    rec = lib.load_record(lib.STUDIES_DIR / f"{res['id']}.yaml")
    assert rec["sample_origin"]["material_origin"]["countries"] == ["GHA"]
    africa = lib.african_iso3()
    assert lib.is_african_connected(rec, africa)
    assert lib.leadership(rec, africa) == "external"   # still in the Atlas, and the indicators say who led it
    # Without the African material it is out of scope.
    d2 = {**d, "title": "Seed proteome of German rapeseed", "material_origin": {}}
    assert "Scope" in " ".join(run(sandbox, d2)["errors"])


def test_computational_study_needs_no_facility(sandbox):
    d = dep(title="Reanalysis of public Nigerian plasma metabolomics datasets", study_design="secondary_analysis", facilities=[],
            assays=[{"omics_type": "metabolomics", "platform": "computational", "source_data": ["MTBLS13829"],
                     "analysis_type": ["machine_learning"], "software": ["R"]}])
    res = run(sandbox, d)
    assert res["ok"], res
    rec = lib.load_record(lib.STUDIES_DIR / f"{res['id']}.yaml")
    assert lib.measurement(rec, lib.african_iso3()) == "not_applicable"


def test_ethics_and_permits(sandbox):
    bad = run(sandbox, dep(ethics={"approval": "approved", "approvals": [], "consent": "", "benefit_sharing": "permits_held", "permits": []}))
    assert not bad["ok"]
    text = " ".join(bad["errors"])
    assert "name at least one committee" in text and "kind of consent" in text and "list at least one permit" in text
    assert run(sandbox, dep())["ok"]
    rec = yaml.safe_load(sorted((sandbox / "data" / "studies").glob("AOA*.yaml"))[-1].read_text(encoding="utf-8"))
    assert rec["ethics"]["approval"] == "approved"
    assert rec["ethics"]["approvals"][0] == {"body": "UI/UCH Ethics Committee", "country": "NGA", "reference": "UI/EC/21/0123"}
    assert rec["ethics"]["benefit_sharing"] == "not_applicable" and "permits" not in rec["ethics"]
