"""AOA000182 duplicates AOA000175 (17 December 2026).

The publisher registered the same article twice: 10.4102/jomped.v7i1.184 (vol. 7, 18 Sept 2023) and
10.4102/jomped.v8i1.184 (vol. 8, 23 Jan 2024), with the same title and authors. The Atlas keeps one study:
AOA000175, the first registration. AOA000182 becomes a tombstone that points to it; its ID is never reused.
Run once:  python run/withdraw_duplicate_2026-12-17.py
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atlas_lib as lib  # noqa: E402

path = lib.STUDIES_DIR / "AOA000182.yaml"
rec = lib.load_record(path)
if rec.get("status") == "withdrawn":
    print("AOA000182 is already withdrawn.")
else:
    rec["status"] = "withdrawn"
    rec["withdrawal"] = {"date": dt.date.today().isoformat(), "reason": "duplicate", "superseded_by": "AOA000175",
                         "note": "Same article registered twice by the publisher (10.4102/jomped.v7i1.184 and 10.4102/jomped.v8i1.184)."}
    lib.dump_record(rec, path)
    print("AOA000182 withdrawn as a duplicate of AOA000175.")
