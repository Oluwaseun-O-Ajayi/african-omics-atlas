"""Fetch the abstract and the first and last authors' affiliations (in the article's order) for the
records flagged "scope" or "order" in candidates/sheets/scope_scan.csv, so they can be checked without
opening every article. Reads only; changes no record.

    python run/fetch_review_details.py
Writes candidates/sheets/review_details.csv. Takes about 2 to 4 minutes (one second between requests).
"""
import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
MAILTO = cfg.get("contact_email") or "africanomicsatlas@gmail.com"
UA = {"User-Agent": f"AfricanOmicsAtlas-review (mailto:{MAILTO})"}


def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as ex:  # noqa: BLE001
            err = ex
            time.sleep(3 * (attempt + 1))
    return {"_error": str(err)}


def epmc(doi):
    q = urllib.parse.quote(f'DOI:"{doi}"')
    d = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}&resultType=core&format=json")
    res = ((d.get("resultList") or {}).get("result") or [])
    if not res:
        return "", "", ""
    r = res[0]
    authors = (r.get("authorList") or {}).get("author") or []

    def aff(a):
        det = (a.get("authorAffiliationDetailsList") or {}).get("authorAffiliation") or []
        return " | ".join(x.get("affiliation", "") for x in det) or a.get("affiliation", "")
    first = f'{authors[0].get("fullName", "")}: {aff(authors[0])}' if authors else ""
    last = f'{authors[-1].get("fullName", "")}: {aff(authors[-1])}' if len(authors) > 1 else ""
    return (r.get("abstractText") or "").replace("\n", " "), first, last


def openalex(doi):
    d = get(f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi)}?mailto={MAILTO}")
    au = d.get("authorships") or []
    if not au:
        return "", "", ""

    def show(a):
        raw = " | ".join(a.get("raw_affiliation_strings") or [])
        cc = ",".join(c for i in a.get("institutions") or [] for c in [i.get("country_code") or ""])
        return f'{(a.get("author") or {}).get("display_name", "")}: {raw} [{cc}]'
    inv = d.get("abstract_inverted_index") or {}
    words = sorted(((p, w) for w, ps in inv.items() for p in ps))
    return " ".join(w for _, w in words), show(au[0]), show(au[-1]) if len(au) > 1 else ""


rows = [r for r in csv.DictReader(open(ROOT / "candidates" / "sheets" / "scope_scan.csv", encoding="utf-8-sig"))
        if "scope" in r["flags"] or "order" in r["flags"]]
out = []
for i, r in enumerate(rows, 1):
    doi = r["link"].replace("https://doi.org/", "")
    ab1, f1, l1 = epmc(doi)
    time.sleep(1)
    ab2, f2, l2 = openalex(doi)
    time.sleep(1)
    out.append({"id": r["id"], "flags": r["flags"], "doi": doi, "title": r["title"],
                "abstract": (ab1 or ab2)[:3000],
                "first_author_epmc": f1, "last_author_epmc": l1,
                "first_author_openalex": f2, "last_author_openalex": l2})
    print(f"{i}/{len(rows)} {r['id']}", flush=True)
path = ROOT / "candidates" / "sheets" / "review_details.csv"
with open(path, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)
print(f"Wrote {len(out)} rows to {path.relative_to(ROOT)}")
