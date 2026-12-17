"""Record corrections of 17 December 2026.

1. Verification notes: batch verification read the sections of each open-access article that report the Atlas
   fields (author list and affiliations, methods, data availability, funding, ethics and acknowledgements), not
   every page. Notes that said "verified against the open-access full text" now say what was read.
2. last_modified: verified records whose fields changed at verification now carry that date.
3. Titles and names published in capital letters are written in normal case (wording unchanged).
4. AOA000241: the last author listed is a group (ACS and GC6-74 cohort study groups); the last named author,
   Thomas J. Scriba (South African Tuberculosis Vaccine Initiative, University of Cape Town), is recorded instead.
Run:  python run/fix_records_2026-12-17.py          (shows what would change)
      python run/fix_records_2026-12-17.py --apply  (writes the changes)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atlas_lib as lib  # noqa: E402

SECTIONS = "author list and affiliations, methods, data availability, funding, ethics and acknowledgements"
OLD_NOTE = re.compile(r"^Verified against the open-access full text \(Europe PMC (PMC\d+)\) on (\d{4}-\d{2}-\d{2}): "
                      r"every field checked; authors and affiliations from the article's author list\.")
TITLES = {
    "AOA000162": "Metabolic profile assessment of phytochemicals in Ceiba pentandra (L.) Gaertn, from Zaria City, Nigeria",
    "AOA000168": "Isolation of Talaromyces flavus from Roodeplaat Dam and screening of its secondary metabolites in artificial media",
    "AOA000552": "Metabolites profiling and the antibacterial activity of ethanol leaf extract of Jatropha curca",
}
NAMES = {("AOA000138", "first_author"): "G. H. Sayed", ("AOA000168", "first_author"): "N. M. Magwaza"}
SCRIBA = {"name": "Thomas J. Scriba", "countries": ["ZAF"], "orcid": "0000-0002-0641-1359",
          "institution": "South African Tuberculosis Vaccine Initiative, University of Cape Town"}

apply = "--apply" in sys.argv
counts = {"notes": 0, "dates": 0, "titles": 0, "names": 0, "authors": 0}
for path in sorted(lib.STUDIES_DIR.glob("AOA*.yaml")):
    rec = lib.load_record(path)
    before = repr(rec)
    rid = rec["id"]
    prov = rec.get("provenance") or {}
    m = OLD_NOTE.match(prov.get("note") or "")
    if m:
        prov["note"] = (f"Verified on {m.group(2)} against the relevant sections of the open-access article "
                        f"(Europe PMC {m.group(1)}): {SECTIONS}; every field checked." + prov["note"][m.end():])
        counts["notes"] += 1
    if prov.get("last_reviewed") and prov.get("last_modified") and str(prov["last_modified"]) < str(prov["last_reviewed"]) \
            and rec.get("status") == "verified":
        prov["last_modified"] = prov["last_reviewed"]
        counts["dates"] += 1
    if rid in TITLES and rec.get("title", "").isupper():
        rec["title"] = TITLES[rid]
        counts["titles"] += 1
    au = rec.get("authorship") or {}
    for (nid, role), name in NAMES.items():
        if rid == nid and (au.get(role) or {}).get("name", "").replace(" ", "").upper() == name.replace(" ", "").upper() \
                and au[role]["name"] != name:
            au[role]["name"] = name
            counts["names"] += 1
    if rid == "AOA000241" and "cohort study groups" in ((au.get("senior_author") or {}).get("name") or ""):
        au["senior_author"] = dict(SCRIBA)
        counts["authors"] += 1
    if repr(rec) != before and apply:
        lib.dump_record(rec, path)
print(", ".join(f"{v} {k}" for k, v in counts.items()) + (" changed." if apply else " would change. Add --apply to write them."))
