import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evaluate as ev  # noqa: E402


def test_wilson_interval_matches_known_values():
    lo, hi = ev.wilson(180, 200)  # 90%: Wilson 95% interval is about 85.1% to 93.4%
    assert round(lo, 3) == 0.851 and round(hi, 3) == 0.934
    assert ev.wilson(0, 0) == (0.0, 0.0)
    lo, hi = ev.wilson(10, 10)
    assert round(hi, 6) == 1.0 and 0.70 < lo < 0.73


def test_kappa():
    a = ["yes", "yes", "no", "no", "yes", "no"]
    assert ev.kappa(a, a) == 1.0
    assert ev.kappa(["yes", "no"], ["no", "yes"]) == -1.0
    assert ev.kappa(["", "maybe"], ["yes", "no"]) is None


def test_score_rows_ignores_blank_answers():
    rows = [{"ok_in_scope": "yes", "ok_omics_types": "Y"}, {"ok_in_scope": "no", "ok_omics_types": ""}, {"ok_in_scope": "yes"}]
    f = ev.score_rows(rows)
    assert f["in_scope"]["correct"] == 2 and f["in_scope"]["assessed"] == 3
    assert f["omics_types"]["assessed"] == 1 and f["omics_types"]["rate"] == 1.0
    assert f["sample_origin"]["assessed"] == 0 and f["sample_origin"]["rate"] is None


def test_recall_counts_without_store():
    records = [{"identifiers": {"doi": "10.1/a", "pmid": "11"}}, {"identifiers": {"pmid": "22"}}]
    ref = [{"doi": "https://doi.org/10.1/A"}, {"pmid": "22"}, {"doi": "10.1/zzz"}, {"doi": ""}]
    counts, missed = ev.recall_counts(ref, records)
    assert counts["reference_size"] == 3 and counts["in_atlas"] == 2
    assert [m["doi"] for m in missed] == ["10.1/zzz"] and missed[0]["harvested"] == "no"


def test_sample_sheet_is_reproducible(tmp_path, monkeypatch):
    recs = [{"id": f"AOA{i:06d}", "title": f"T{i}", "status": "indexed", "tags": ["auto-indexed"], "identifiers": {"doi": f"10.1/{i}"},
             "omics_types": ["metabolomics"], "sample_origin": {"countries": ["NGA"]},
             "authorship": {"first_author": {"countries": ["NGA"]}, "senior_author": {"countries": ["GBR"]}}} for i in range(1, 51)]
    monkeypatch.setattr(ev.lib, "load_records", lambda: recs)
    ids = []
    for name in ("a.csv", "b.csv"):
        out = tmp_path / name
        assert ev.main(["sample", "--n", "10", "--out", str(out)]) == 0
        with out.open(encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        ids.append([r["id"] for r in rows])
        assert rows[0]["link"].startswith("https://doi.org/") and rows[0]["atlas_senior_author_country"] == "GBR"
    assert ids[0] == ids[1] and len(ids[0]) == 10


def test_score_refuses_an_empty_sheet(tmp_path, monkeypatch):
    sheet = tmp_path / "s.csv"
    sheet.write_text("id,ok_in_scope\nAOA000007,\n", encoding="utf-8")
    monkeypatch.setattr(ev, "ACCURACY", tmp_path / "accuracy.json")
    assert ev.main(["score", str(sheet)]) == 1 and not (tmp_path / "accuracy.json").exists()
