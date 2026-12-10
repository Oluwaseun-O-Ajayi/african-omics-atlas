"""Gather, for a batch of records, what a curator needs to verify them against the article:
the record's current values, and the article's sentences on samples, instruments and where they
were run, data availability and funding. Reads only; changes no record.

    python run/fetch_verify_details.py --batch 1        records 1 to 25 of the priority list
    python run/fetch_verify_details.py --batch 2        records 26 to 50, and so on
Priority: indexed records already checked in the accuracy sample (their scope and authors are
settled), newest first. Writes candidates/sheets/verify_batch_N.csv (about 3 minutes per batch).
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

SIZE = 25
batch = int(sys.argv[sys.argv.index("--batch") + 1]) if "--batch" in sys.argv else 1
cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
UA = {"User-Agent": f"AfricanOmicsAtlas-review (mailto:{cfg.get('contact_email') or 'africanomicsatlas@gmail.com'})"}
TOPICS = {
    "samples": re.compile(r"\b(collected|obtained|purchased|sourced|harvested|recruited|enrolled|grown|cultivated|isolated from|provided by|donated)\b", re.I),
    "instruments": re.compile(r"\b(performed|analy[sz]ed|acquired|run|measured|carried out)\b[^.]{0,120}\b(at|in|on|using)\b[^.]{0,160}"
                              r"(\b(?:Thermo|Agilent|Waters|Bruker|Sciex|Shimadzu|Orbitrap|Q-?TOF|Q Exactive|timsTOF|LECO|JEOL|NMR|"
                              r"facility|core|centre|center|laborator(?:y|ies)|institute|universit(?:y|é))\b)", re.I),
    "data": re.compile(r"\b(data availability|deposited|available (?:in|at|from|upon|on request)|accession|MetaboLights|PRIDE|"
                       r"ProteomeXchange|MTBLS|PXD|Metabolomics Workbench|GEO|SRA|ENA|Zenodo|figshare|supplementary)\b", re.I),
    "funding": re.compile(r"\b(fund(?:ed|ing)|grant|supported by|financial support|acknowledg)\w*", re.I),
}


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
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)) if 20 < len(s.strip()) < 700]


sample = ROOT / "candidates" / "sheets" / "precision_sample_reconciled.csv"
checked = [r["id"] for r in csv.DictReader(open(sample, encoding="utf-8-sig")) if r["ok_in_scope"] == "yes"] if sample.exists() else []
recs = {p.stem: lib.load_record(p) for p in lib.STUDIES_DIR.glob("AOA*.yaml")}
order = sorted((i for i in checked if recs.get(i, {}).get("status") == "indexed"),
               key=lambda i: (-(recs[i].get("year") or 0), i))
part = order[(batch - 1) * SIZE: batch * SIZE]
if not part:
    print("No records left in this batch."); sys.exit(0)

rows = []
for n, rid in enumerate(part, 1):
    r = recs[rid]
    doi = (r.get("identifiers") or {}).get("doi") or ""
    text, src = "", "none"
    if doi:
        d = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
                + urllib.parse.quote(f'DOI:"{doi}"') + "&resultType=core&format=json")
        res = ((d.get("resultList") or {}).get("result") or [{}])[0]
        if res.get("pmcid") and res.get("isOpenAccess") == "Y":
            time.sleep(1)
            text, src = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{res['pmcid']}/fullTextXML", False), "full text"
        if not text:
            text, src = res.get("abstractText") or "", "abstract"
    ss = sentences(text)
    a, m, dd, f = r.get("authorship") or {}, r.get("measurement") or {}, r.get("data") or {}, r.get("funding") or {}
    row = {"id": rid, "title": r.get("title", ""), "doi": doi, "source": src,
           "now_omics": ", ".join(r.get("omics_types") or []),
           "now_sample_origin": ", ".join((r.get("sample_origin") or {}).get("countries") or []),
           "now_first_author": f'{(a.get("first_author") or {}).get("name", "")} {(a.get("first_author") or {}).get("countries", [])}',
           "now_last_author": f'{(a.get("senior_author") or {}).get("name", "")} {(a.get("senior_author") or {}).get("countries", [])}',
           "now_measured_in": ", ".join(m.get("countries") or []) + f' {[x.get("name") if isinstance(x, dict) else x for x in m.get("facilities") or []]} ({m.get("evidence", "")})',
           "now_data": f'{dd.get("status", "")} {[x.get("accession") for x in dd.get("deposits") or []]}',
           "now_funders": "; ".join(f.get("funders") or []) + f' {f.get("countries", [])} ({f.get("evidence", "")})',
           "now_assays": "; ".join(f'{x.get("omics_type", "")}/{x.get("platform", "")}' for x in r.get("assays") or [])}
    for k, rx in TOPICS.items():
        row[f"article_{k}"] = " || ".join([s for s in ss if rx.search(s)][:6])
    row["decision"] = ""
    row["notes"] = ""
    rows.append(row)
    print(f"{n}/{len(part)} {rid} ({src})", flush=True)
    time.sleep(1)
out = ROOT / "candidates" / "sheets" / f"verify_batch_{batch}.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"Wrote {len(rows)} rows to {out.relative_to(ROOT)}. {max(0, len(order) - batch * SIZE)} records remain after this batch.")
