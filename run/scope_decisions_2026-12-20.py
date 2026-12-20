"""Scope decisions of 20 December 2026, made against the curation guide.

Withdrawn as out of scope (condition 2, omics scale, or condition 3, African connection). Each
becomes a tombstone through scripts/records.py; the ID keeps resolving. Kept in scope and
verified in batch 19: AOA000216 (seed from the Egyptian National Gene Bank) and AOA000487
(Egyptian fruit bat, a species native to Africa), both recorded under sample_origin.material_origin.

Run:  python run/scope_decisions_2026-12-20.py           (lists what would change)
      python run/scope_decisions_2026-12-20.py --apply
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

WITHDRAW = {
    "AOA000073": "Reports only qualitative tests for compound classes (alkaloids, flavonoids and others); no omics measurement.",
    "AOA000226": "GC-MS of about ten fatty acids in an egg-yolk extract; the rat measurements are routine biochemistry. Below the 20-analyte omics threshold.",
    "AOA000305": "Isolation and structure work on three compounds from a fungal extract; no metabolome-wide profiling.",
    "AOA000485": "Senegalese sole bred and analysed in Spain by Italian and Spanish teams; no African samples, material or authors.",
    "AOA000524": "Targeted NMR and LC-MS/MS of four metabolites (phenylalanine, tyrosine, tryptophan, kynurenic acid); below the 20-analyte omics threshold.",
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
