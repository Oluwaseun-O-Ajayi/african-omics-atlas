"""For records with no sample country (and a few named ones), fetch the sentences of each article
that say where samples or material came from, so the country can be checked quickly. Reads only.

    python run/fetch_origin_details.py
Writes candidates/sheets/origin_details.csv (about 5 to 10 minutes; one second between requests).
Full text comes from Europe PMC where the article is open access; otherwise the abstract is used.
"""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
UA = {"User-Agent": f"AfricanOmicsAtlas-review (mailto:{cfg.get('contact_email') or 'africanomicsatlas@gmail.com'})"}
EXTRA = {"AOA000094", "AOA000202", "AOA000546", "AOA000550"}   # need a compound count from the full text
CUES = re.compile(r"\b(collected|obtained|purchased|bought|sourced|harvested|sampled|recruited|enrolled|"
                  r"grown|cultivated|isolated from|provided by|donated|procured|located|origin)\b", re.I)
COUNT = re.compile(r"\b(\d{1,4})\s+(?:\w+\s){0,3}(?:compounds?|metabolites?|constituents?|features?|peaks?)\b", re.I)
import pycountry  # noqa: E402

countries = [c["name"] for c in lib.load_countries()] + [c.name for c in pycountry.countries] + [
    getattr(c, "common_name", c.name) for c in pycountry.countries] + ["Saudi Arabia", "USA", "UK", "Ivory Coast"]
PLACE = re.compile("|".join(re.escape(n) for n in sorted(set(countries), key=len, reverse=True)), re.I)


def get(url, as_json=True):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                body = r.read().decode("utf-8", "replace")
                return json.loads(body) if as_json else body
        except Exception:  # noqa: BLE001
            time.sleep(3 * (attempt + 1))
    return {} if as_json else ""


def sentences(text):
    text = re.sub(r"<[^>]+>", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)) if 20 < len(s.strip()) < 600]


rows = []
recs = [lib.load_record(p) for p in sorted(lib.STUDIES_DIR.glob("AOA*.yaml"))]
todo = [r for r in recs if r.get("status") in ("indexed", "verified")
        and (not (r.get("sample_origin") or {}).get("countries") or r["id"] in EXTRA)]
for i, r in enumerate(todo, 1):
    doi = (r.get("identifiers") or {}).get("doi") or ""
    src, text = "none", ""
    if doi:
        d = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
                + urllib.parse.quote(f'DOI:"{doi}"') + "&resultType=core&format=json")
        res = ((d.get("resultList") or {}).get("result") or [{}])[0]
        pmcid = res.get("pmcid")
        if pmcid and res.get("isOpenAccess") == "Y":
            time.sleep(1)
            text, src = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", as_json=False), "full text"
        if not text:
            text, src = res.get("abstractText") or "", "abstract"
    ss = sentences(text)
    origin = [s for s in ss if CUES.search(s) and PLACE.search(s)][:6]
    places = sorted({m.group(0).title() for s in ss for m in PLACE.finditer(s)})
    counts = [s for s in ss if COUNT.search(s)][:3] if r["id"] in EXTRA else []
    rows.append({"id": r["id"], "title": r.get("title", ""), "doi": doi, "source": src,
                 "places_mentioned": "; ".join(places), "origin_sentences": " || ".join(origin),
                 "count_sentences": " || ".join(counts)})
    print(f"{i}/{len(todo)} {r['id']} ({src})", flush=True)
    time.sleep(1)
out = ROOT / "candidates" / "sheets" / "origin_details.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"Wrote {len(rows)} rows to {out.relative_to(ROOT)}")
