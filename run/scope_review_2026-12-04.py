"""Apply the decisions from the review of records flagged by run/scope_scan.py (4 December 2026).
Scope: each flagged record was judged from its abstract against the curation guide.
Author order: affiliations set in the order the article lists them (Europe PMC, or the publisher's
affiliation strings where Europe PMC has none); the first one decides leadership.

Dry run:  python run/scope_review_2026-12-04.py
Apply:    python run/scope_review_2026-12-04.py --apply
"""
import datetime as dt
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

TODAY = dt.date.today().isoformat()
WITHDRAW = {
    "AOA000153": "Conference abstract (Planta Medica congress supplement); abstracts are outside scope.",
    "AOA000154": "Conference abstract (Planta Medica congress supplement); abstracts are outside scope.",
    "AOA000171": "Conference abstract (European Heart Journal congress supplement); the full study is AOA000410.",
    "AOA000180": "Antibacterial screening of one isolate with a few GC-MS identifications; not an omics study.",
    "AOA000492": "Conference abstract (Planta Medica congress supplement); abstracts are outside scope.",
    "AOA000493": "Conference abstract (Planta Medica congress supplement); abstracts are outside scope.",
    "AOA000545": "FTIR and GC-MS of a partly purified antimicrobial fraction; not an omics study.",
    "AOA000549": "Fourteen compounds identified in the juice; below the 20-compound line.",
    "AOA000551": "Six compounds identified; below the 20-compound line.",
    "AOA000594": "Conference abstract (Planta Medica congress supplement); abstracts are outside scope.",
}
# (record, author) -> countries in the article's order
ORDER = {
    ("AOA000020", "first_author"): ["ZAF", "GBR"],
    ("AOA000042", "first_author"): ["MUS", "ZAF"], ("AOA000042", "senior_author"): ["ZAF"],
    ("AOA000045", "senior_author"): ["EGY", "IRL"],
    ("AOA000093", "first_author"): ["MOZ", "PRT"],
    ("AOA000097", "first_author"): ["GBR", "EGY"],
    ("AOA000117", "senior_author"): ["EGY", "SAU"],
    ("AOA000118", "first_author"): ["TUN", "DEU"], ("AOA000118", "senior_author"): ["TUN", "DEU"],
    ("AOA000127", "first_author"): ["EGY", "ARE"],
    ("AOA000130", "first_author"): ["EGY", "ESP"],
    ("AOA000158", "first_author"): ["ZAF"], ("AOA000158", "senior_author"): ["ZAF"],
    ("AOA000178", "first_author"): ["EGY"],
    ("AOA000190", "first_author"): ["TGO", "FRA"],
    ("AOA000204", "first_author"): ["ZAF", "IND"],
    ("AOA000214", "first_author"): ["TUN"], ("AOA000214", "senior_author"): ["TUN"],
    ("AOA000253", "senior_author"): ["EGY", "JPN"],
    ("AOA000289", "first_author"): ["EGY", "DEU"], ("AOA000289", "senior_author"): ["EGY", "DEU"],
    ("AOA000295", "first_author"): ["EGY", "DEU"],
    ("AOA000317", "senior_author"): ["GBR", "GMB", "UGA"],
    ("AOA000362", "first_author"): ["MAR", "USA"],
    ("AOA000427", "senior_author"): ["EGY", "AUS"],
    ("AOA000455", "first_author"): ["ZAF", "NLD"],
    ("AOA000499", "first_author"): ["USA", "EGY"],
    ("AOA000501", "first_author"): ["ETH", "KOR"],
    ("AOA000503", "senior_author"): ["IRL", "EGY"],
    ("AOA000527", "senior_author"): ["ZAF", "USA"],
    ("AOA000535", "first_author"): ["USA", "CMR"], ("AOA000535", "senior_author"): ["CMR", "GBR"],
    ("AOA000575", "first_author"): ["NLD", "GAB"],
    ("AOA000580", "senior_author"): ["MLI", "USA"],
    ("AOA000606", "first_author"): ["DZA", "FRA"],
}
apply = "--apply" in sys.argv
n = 0
for rid, reason in WITHDRAW.items():
    rec = lib.load_record(lib.STUDIES_DIR / f"{rid}.yaml")
    if rec.get("status") == "withdrawn":
        continue
    n += 1
    print(f"withdraw {rid}: {reason}")
    if apply:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "records.py"), "withdraw", rid,
                        "--reason", "out_of_scope", "--note", reason], check=True)
recs = {}
for (rid, who), order in ORDER.items():
    rec = recs.setdefault(rid, lib.load_record(lib.STUDIES_DIR / f"{rid}.yaml"))
    p = rec["authorship"][who]
    before = p.get("countries") or []
    if before == order:
        continue
    p["countries"] = order
    prov = rec.setdefault("provenance", {})
    label = "first" if who == "first_author" else "last"
    prov["note"] = ((prov.get("note") or "") + f" Affiliation countries of the {label} author set in the article's order "
                    f"by the curator ({TODAY}).").strip()
    print(f"{rid} {label} author: {before} -> {order}")
    rec["_changed"] = True
for rid, rec in recs.items():
    if rec.pop("_changed", False) and rec.get("status") != "withdrawn":
        n += 1
        if apply:
            lib.dump_record(rec, lib.STUDIES_DIR / f"{rid}.yaml")
print(f"{n} records {'changed' if apply else 'would change'}." + ("" if apply else " Add --apply to make the changes."))
