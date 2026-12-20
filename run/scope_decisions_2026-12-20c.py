"""Scope decision of 20 December 2026, made against the curation guide (condition 2, omics scale).

AOA000094 is withdrawn as out of scope: its UHPLC-MS/MS work quantifies 13 phenolic acids against
standards, and the rest of the study isolates three alkaloids. Below the 20-analyte omics threshold.

Run:  python run/scope_decisions_2026-12-20c.py           (lists what would change)
      python run/scope_decisions_2026-12-20c.py --apply
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

RID = "AOA000094"
NOTE = ("UHPLC-MS/MS quantifies 13 phenolic acids against standards; the rest of the study isolates three "
        "alkaloids. Below the 20-analyte omics threshold.")
rec = lib.load_record(lib.STUDIES_DIR / f"{RID}.yaml")
if rec.get("status") == "withdrawn":
    print(f"{RID}: already withdrawn")
elif "--apply" in sys.argv:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "records.py"), "withdraw", RID,
                    "--reason", "out_of_scope", "--note", NOTE], check=True)
else:
    print(f"{RID}: withdraw (out of scope) - {NOTE}\n\nDry run. Add --apply to make this change.")
