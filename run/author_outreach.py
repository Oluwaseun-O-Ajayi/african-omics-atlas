"""List the studies whose authors should hear that their work is in the Atlas, for personal emails.

Usage (PowerShell, in the project folder, venv active):
    python run/author_outreach.py                  verified records only
    python run/author_outreach.py --indexed 50     also the 50 most recent African-led indexed records
Writes candidates/sheets/author_outreach.csv. The Atlas does not store email addresses: take each
corresponding author's address from the article (the DOI link), and write one email per study.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

import json  # noqa: E402

config = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
base = (config.get("site_url") or "").rstrip("/")
# Leadership comes from the last build (run python scripts/build.py first).
lead = {r["id"]: (r.get("indicators") or {}).get("leadership")
        for r in json.loads((ROOT / "site" / "data" / "atlas.json").read_text(encoding="utf-8"))["records"]}
n_indexed = int(sys.argv[sys.argv.index("--indexed") + 1]) if "--indexed" in sys.argv else 0

recs = [lib.load_record(p) for p in sorted(lib.STUDIES_DIR.glob("AOA*.yaml"))]
verified = [r for r in recs if r.get("status") == "verified"]
african_led = [r for r in recs if r.get("status") == "indexed"
               and lead.get(r["id"]) in ("african_led", "co_led")]
african_led.sort(key=lambda r: (r.get("year") or 0), reverse=True)
chosen = verified + african_led[:n_indexed]

out = ROOT / "candidates" / "sheets" / "author_outreach.csv"
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "status", "year", "title", "corresponding_author", "institution", "record_url", "article", "email_found", "sent_on"])
    for r in chosen:
        a = r.get("authorship") or {}
        corr = [p for p in a.get("corresponding_authors") or [] if p.get("name")] or [a.get("senior_author") or {}]
        p = corr[0]
        doi = (r.get("identifiers") or {}).get("doi")
        w.writerow([r["id"], r["status"], r.get("year"), r.get("title"), p.get("name", ""), p.get("institution", ""),
                    f"{base}/s/{r['id']}.html", f"https://doi.org/{doi}" if doi else "", "", ""])
print(f"{len(chosen)} studies written to {out.relative_to(ROOT)}")
