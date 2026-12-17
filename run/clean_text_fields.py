"""Tidy stored text in every record (17 December 2026).

- Titles: publisher markup such as <i>Species</i> removed, entities decoded (the pages already hide it; this cleans
  the data, the downloads and the API too).
- Names, institutions, funders and sites: repeated spaces collapsed, ends trimmed.
- AOA000359: the funder is named but its country is not given, so funding is recorded as not stated
  rather than as "no external funding".
Run:  python run/clean_text_fields.py          (shows what would change)
      python run/clean_text_fields.py --apply  (writes the changes)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atlas_lib as lib  # noqa: E402

apply = "--apply" in sys.argv
ws = lambda s: re.sub(r"\s+", " ", s).strip() if isinstance(s, str) else s  # noqa: E731
changed = 0
for path in sorted(lib.STUDIES_DIR.glob("AOA*.yaml")):
    rec = lib.load_record(path)
    before = repr(rec)
    if rec.get("title"):
        rec["title"] = lib.clean_title(rec["title"])
    au = rec.get("authorship") or {}
    for key in ("first_author", "senior_author"):
        p = au.get(key) or {}
        for f in ("name", "institution"):
            if p.get(f):
                p[f] = ws(p[f])
    for p in au.get("corresponding_authors") or []:
        for f in ("name", "institution"):
            if p.get(f):
                p[f] = ws(p[f])
    fu = rec.get("funding") or {}
    if fu.get("funders"):
        fu["funders"] = [ws(x) for x in fu["funders"]]
    so = rec.get("sample_origin") or {}
    if so.get("sites"):
        so["sites"] = [ws(x) for x in so["sites"]]
    if rec["id"] == "AOA000359" and rec.get("status") == "verified" and fu.get("evidence") == "stated" and not fu.get("countries"):
        fu["evidence"] = "not_stated"
    if repr(rec) != before:
        changed += 1
        print(f"{rec['id']}: tidied")
        if apply:
            lib.dump_record(rec, path)
print(f"\n{changed} records {'changed' if apply else 'would change'}." + ("" if apply else " Add --apply to write them."))
