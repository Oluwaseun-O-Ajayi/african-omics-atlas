"""Correct the wording of verification notes (17 December 2026).

Batch verification read the sections of each open-access article that report the Atlas fields (author list and
affiliations, methods, data availability, funding, ethics and acknowledgements), not every page of the article.
The notes said "verified against the open-access full text"; this rewrites them to say what was read.
Only notes in the batch wording are changed; other notes are left as they are.
Run:  python run/fix_verification_notes.py          (shows what would change)
      python run/fix_verification_notes.py --apply  (writes the changes)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atlas_lib as lib  # noqa: E402

SECTIONS = "author list and affiliations, methods, data availability, funding, ethics and acknowledgements"
OLD = re.compile(r"^Verified against the open-access full text \(Europe PMC (PMC\d+)\) on (\d{4}-\d{2}-\d{2}): "
                 r"every field checked; authors and affiliations from the article's author list\.")

apply = "--apply" in sys.argv
changed = skipped = 0
for path in sorted(lib.STUDIES_DIR.glob("AOA*.yaml")):
    rec = lib.load_record(path)
    prov = rec.get("provenance") or {}
    note = prov.get("note") or ""
    m = OLD.match(note)
    if not m:
        if rec.get("status") == "verified":
            skipped += 1
        continue
    prov["note"] = (f"Verified on {m.group(2)} against the relevant sections of the open-access article "
                    f"(Europe PMC {m.group(1)}): {SECTIONS}; every field checked." + note[m.end():])
    changed += 1
    if apply:
        lib.dump_record(rec, path)
print(f"{changed} notes {'rewritten' if apply else 'would be rewritten'}; {skipped} verified records keep their own note."
      + ("" if apply else " Add --apply to write them."))
