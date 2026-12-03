"""Withdraw the auto-indexed records of 3 December 2026 that are out of scope.

Dry run (shows what would change):  python run/withdraw_2026-12-03.py
Apply:                              python run/withdraw_2026-12-03.py --apply
Records named by title are found among AOA000587 to AOA000608; each title must match exactly one record.
"""
import subprocess, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
BY_ID = {
    "AOA000588": "Natural-product isolation of a few compounds from one fungus; not an omics study.",
    "AOA000591": "No African authors or samples; study from China.",
    "AOA000603": "German study; 'Egyptian clover' is a species name, not a sample location.",
    "AOA000604": "Computer-based genome mining with a few LC-MS peptides; not an omics dataset.",
}
BY_TITLE = {
    "One-carbon metabolism in children": "Targeted panel of 16 metabolites, below the 20-analyte scope threshold.",
    "Xylopia and Aframomum": "Extract characterization and mouse physiology; no omics dataset.",
    "Piliostigma thonningii": "Natural-product screening of one fungal extract; not an omics study.",
    "Acrostichum": "Bioactivity of plant extracts; not an omics study.",
    "Entomopathogenic Fungal Strains": "Crude-extract GC-MS within a pest-control study; not an omics study.",
}
apply = "--apply" in sys.argv
targets = dict(BY_ID)
recs = {f"AOA000{i}": ROOT / "data" / "studies" / f"AOA000{i}.yaml" for i in range(587, 609)}
for frag, note in BY_TITLE.items():
    hits = [rid for rid, p in recs.items() if p.exists() and frag.lower() in (yaml.safe_load(p.read_text(encoding="utf-8")).get("title") or "").lower()]
    if len(hits) != 1:
        print(f"SKIPPED '{frag}': matched {hits or 'nothing'}; check by hand")
        continue
    targets[hits[0]] = note
for rid, note in sorted(targets.items()):
    rec = yaml.safe_load(recs[rid].read_text(encoding="utf-8"))
    if rec.get("status") == "withdrawn":
        print(f"{rid} already withdrawn"); continue
    print(f"{rid}  {rec.get('title', '')[:80]}\n          reason: {note}")
    if apply:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "records.py"), "withdraw", rid,
                        "--reason", "out_of_scope", "--note", note], check=True)
print("Applied." if apply else "Dry run only. Add --apply to withdraw these.")
