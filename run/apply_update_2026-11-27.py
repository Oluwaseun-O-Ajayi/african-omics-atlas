"""One-time update: remove publisher markup (<i>, <sub>, &amp;) from titles of existing records.

Safe to run more than once: only records whose title changes are rewritten.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atlas_lib as lib  # noqa: E402

changed = []
for path in lib.record_paths():
    rec = lib.load_record(path)
    clean = lib.clean_title(rec.get("title") or "")
    if clean and clean != rec.get("title"):
        rec["title"] = clean
        lib.dump_record(rec, path)
        changed.append(rec["id"])
print(f"Titles cleaned: {len(changed)} {', '.join(changed)}")
