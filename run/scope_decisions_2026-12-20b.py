"""Scope decisions of 20 December 2026 (second set), made against the curation guide.

Withdrawn as out of scope (condition 2, omics scale, or condition 3, African connection). Each
becomes a tombstone through scripts/records.py; the ID keeps resolving. Each is a MALDI-TOF or protein-profile identification of
isolates, or a targeted assay of one compound; the curation guide excludes both.

Run:  python run/scope_decisions_2026-12-20b.py           (lists what would change)
      python run/scope_decisions_2026-12-20b.py --apply
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

WITHDRAW = {
    "AOA000179": "Identification of Salmonella isolates by MALDI-TOF biotyping; not an omics study.",
    "AOA000185": "Identification of abortion-causing pathogens by MALDI-TOF biotyping; not an omics study.",
    "AOA000192": "Targeted qNMR of a single compound (betulinic acid); below the 20-analyte omics threshold.",
    "AOA000491": "Identification of Nocardia isolates by protein profiling; not an omics study.",
}

apply = "--apply" in sys.argv
for rid, reason in WITHDRAW.items():
    rec = lib.load_record(lib.STUDIES_DIR / f"{rid}.yaml")
    if rec.get("status") == "withdrawn":
        print(f"{rid}: already withdrawn")
        continue
    print(f"{rid}: withdraw (out of scope) - {reason}")
    if apply:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "records.py"), "withdraw", rid,
                        "--reason", "out_of_scope", "--note", reason], check=True)
if not apply:
    print("\nDry run. Add --apply to make these changes.")
