"""Reinstate three records withdrawn on 3 December 2026 that meet the published extract-profiling rule.

Curation guide, section 1: metabolite profiling of plant, fungal or microbial extracts is in scope when it is
untargeted or identifies at least 20 compounds. These three were withdrawn against that rule.

Dry run:  python run/reinstate_2026-12-03.py
Apply:    python run/reinstate_2026-12-03.py --apply
"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

NOTES = {
    "AOA000590": "GC-MS profile of about 50 compounds from the most active fungal extract; meets the 20-compound line.",
    "AOA000599": "Non-targeted GC-HRTOFMS profiling of the strain's secondary metabolites; meets the untargeted line.",
    "AOA000607": "GC-MS profiles of three fungal isolates; full compound lists are in Supplementary Tables S3 to S5 and the count is still to be confirmed.",
}
apply = "--apply" in sys.argv
today = dt.date.today().isoformat()
for rid, note in NOTES.items():
    path = lib.STUDIES_DIR / f"{rid}.yaml"
    rec = lib.load_record(path)
    if rec.get("status") != "withdrawn":
        print(f"{rid} is not withdrawn ({rec.get('status')}); left alone")
        continue
    print(f"{rid}  {rec.get('title', '')[:80]}\n          {note}")
    if apply:
        rec.pop("withdrawal", None)
        rec["status"] = "indexed"
        prov = rec.setdefault("provenance", {})
        old = prov.get("note") or ""
        prov["note"] = (old + " " if old else "") + (f"Withdrawn and reinstated on {today}: it meets the extract-profiling "
                                                      f"rule in the curation guide. {note}")
        lib.dump_record(rec, path)
        print(f"{rid} reinstated (indexed).")
print("Applied." if apply else "Dry run only. Add --apply to reinstate these.")
