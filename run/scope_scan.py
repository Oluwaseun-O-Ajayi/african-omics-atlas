"""List indexed records that need a person's look, after the accuracy check of December 2026.
Nothing is changed or withdrawn: this only writes a sheet, so no genuine study is lost.

    python run/scope_scan.py
Writes candidates/sheets/scope_scan.csv with one row per flagged record and the reasons:
  scope       title or DOI looks like an abstract, protocol, case report, compound isolation or small panel
  order       an author has African and non-African affiliations; the first one decides leadership,
              so check that it is the first listed in the article
  origin      no sample country recorded; add it if the article gives one
Already-checked records (the accuracy sample) are left out.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
import atlas_lib as lib  # noqa: E402
import triage_sheets as TS  # noqa: E402

SMALL = re.compile(r"\bsecondary metabolites?\b|\bisolat\w*\b|\bcompounds?\b|\btargeted\b|\bGC-MS\b", re.I)
africa = {c["iso3"] for c in lib.load_countries()}
sample = ROOT / "candidates" / "sheets" / "precision_sample_reconciled.csv"
checked = {r["id"] for r in csv.DictReader(open(sample, encoding="utf-8-sig"))} if sample.exists() else set()

rows = []
for p in sorted(lib.STUDIES_DIR.glob("AOA*.yaml")):
    r = lib.load_record(p)
    if r.get("status") != "indexed" or r["id"] in checked:
        continue
    title, doi = r.get("title") or "", (r.get("identifiers") or {}).get("doi") or ""
    flags = []
    if (TS.NOT_STUDY_TITLE.search(title) or TS.ABSTRACT_DOI.search(doi) or TS.NOT_OMICS_TITLE.search(title)
            or (SMALL.search(title) and not TS.OMICS_TITLE.search(title))):
        flags.append("scope")
    for who in ("first_author", "senior_author"):
        cs = ((r.get("authorship") or {}).get(who) or {}).get("countries") or []
        if len(cs) > 1 and any(c in africa for c in cs) and any(c not in africa for c in cs):
            flags.append("order:" + ("first" if who == "first_author" else "last"))
    if not (r.get("sample_origin") or {}).get("countries"):
        flags.append("origin")
    if flags:
        rows.append({"id": r["id"], "flags": " ".join(flags), "title": title, "year": r.get("year"),
                     "link": f"https://doi.org/{doi}" if doi else "", "decision": "", "notes": ""})

out = ROOT / "candidates" / "sheets" / "scope_scan.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "flags", "title", "year", "link", "decision", "notes"])
    w.writeheader()
    w.writerows(rows)
count = lambda k: sum(k in x["flags"] for x in rows)
print(f"{len(rows)} records flagged: scope {count('scope')}, author order {count('order')}, no sample country {count('origin')}.")
print(f"Sheet: {out.relative_to(ROOT)}")
