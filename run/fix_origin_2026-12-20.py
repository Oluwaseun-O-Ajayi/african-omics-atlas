"""AOA000483: record where the samples were collected.

The article (Food Chemistry 2022, section 2.2) states that the 194 tunas were collected in 2013 during the
unloading of purse seiners at Victoria, Seychelles. The record listed no sampling country.

Run:  python run/fix_origin_2026-12-20.py           (shows the change)
      python run/fix_origin_2026-12-20.py --apply
"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

path = lib.STUDIES_DIR / "AOA000483.yaml"
rec = lib.load_record(path)
new = {"countries": ["SYC"], "evidence": "stated",
       "sites": ["Victoria, during unloading of purse seiners"],
       "note": "194 tunas collected in 2013; fished in the Mozambique Channel and the western-central Indian Ocean."}
if rec.get("sample_origin", {}).get("countries") == ["SYC"]:
    print("AOA000483: sample origin already recorded")
else:
    print(f"AOA000483: sample_origin {rec.get('sample_origin', {}).get('countries')} -> ['SYC'] (Victoria, Seychelles)")
    if "--apply" in sys.argv:
        rec["sample_origin"] = new
        rec.setdefault("provenance", {})["last_reviewed"] = dt.date.today().isoformat()
        lib.dump_record(rec, path)
    else:
        print("Dry run. Add --apply to make the change.")
