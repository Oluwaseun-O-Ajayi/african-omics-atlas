"""Export, in one run, the article text needed to verify a given list of records.
Same content as export_for_verification.py, for every ID in candidates/verify/ids_302_pmc.tsv.
Uses the known PMC IDs (one request per record) and fetches four at a time.
Resumable: records already exported are skipped if you run it again.

    python run/export_ids.py

Writes candidates/verify/full/<ID>.txt and candidates/verify/full_302.zip. Reads only; changes no record.
Original notes: Export what a curator needs to verify a batch of records: each record as it stands, and the article's
Methods, data availability, funding, acknowledgements and ethics text (open-access full text from Europe PMC).
Reads only; changes no record.

    python run/export_for_verification.py
Takes the next 15 indexed records that have open full text (accuracy-sample records first, then the rest,
newest first) and writes candidates/verify/batch_N/<ID>.txt and candidates/verify/batch_N.zip to attach,
numbering batches automatically. Records confirmed to have no open full text are kept in
candidates/verify/no_full_text.csv and not tried again; a lookup that fails (Europe PMC busy) is retried
next time.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

SIZE = 40          # records exported per batch
MAX_TRIES = 120    # records looked up per run at most
cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
UA = {"User-Agent": f"AfricanOmicsAtlas-review (mailto:{cfg.get('contact_email') or 'africanomicsatlas@gmail.com'})"}
WANT = re.compile(r"method|material|experiment|procedure|data availab|availability|funding|acknowledg|ethic|"
                  r"institutional review|informed consent|declaration|statement|sample|collection|instrument|analys", re.I)


def get(url, as_json=True):
    """Return the response, or None if Europe PMC could not be reached (it refuses bursts: wait longer each time)."""
    for wait in (0, 5, 15, 30):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                body = r.read().decode("utf-8", "replace")
                return json.loads(body) if as_json else body
        except Exception:  # noqa: BLE001
            continue
    return None


def text_of(el):
    return re.sub(r"\s+", " ", " ".join(el.itertext())).strip()


def sections(xml):
    """Matching sections of the article body and back matter, each once (a subsection of a section
    already taken is not repeated)."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return ""
    parent = {c: p for p in root.iter() for c in p}
    taken, out = set(), []
    for sec in root.iter("sec"):
        a, inside = parent.get(sec), False
        while a is not None:
            if a in taken:
                inside = True
                break
            a = parent.get(a)
        title = sec.find("title")
        t = text_of(title) if title is not None else ""
        if not inside and t and WANT.search(t):
            taken.add(sec)
            out.append(f"## {t}\n{text_of(sec)}")
    for tag in ("ack", "funding-group", "fn-group"):
        for el in root.iter(tag):
            out.append(f"## {tag}\n{text_of(el)}")
    # every other part of the back matter (funding, ethics, data and other statements that some
    # publishers place in untitled sections or notes), except the reference list
    seen_text = {o.split("\n", 1)[-1][:200] for o in out}
    for back in root.iter("back"):
        for el in back.iter():
            if el.tag not in ("sec", "notes", "statement") or el in taken:
                continue
            if any(parent.get(x) is not None and x in taken for x in [el]):
                continue
            body = text_of(el)
            if not body or body[:200] in seen_text or el.find(".//ref-list") is not None:
                continue
            seen_text.add(body[:200])
            title = el.find("title")
            out.append(f"## {text_of(title) if title is not None else el.get('sec-type') or el.tag}\n{body}")
    for notes in root.iter("author-notes"):
        body = text_of(notes)
        if body and body[:200] not in seen_text:
            out.append(f"## author-notes\n{body}")
    return "\n\n".join(out)


VDIR = ROOT / "candidates" / "verify"
OUT = VDIR / "full"
OUT.mkdir(parents=True, exist_ok=True)
pairs = [l.split("\t") for l in (VDIR / "ids_302_pmc.tsv").read_text(encoding="utf-8").splitlines() if l.strip()]
paths = {p.stem: p for p in lib.STUDIES_DIR.glob("AOA*.yaml")}
WORKERS = 4


def fetch(pair):
    rid, pmcid = pair[0], (pair[1] if len(pair) > 1 else "").strip()
    if (OUT / f"{rid}.txt").exists():
        return rid, "kept"
    rec_text = paths[rid].read_text(encoding="utf-8")
    doi = ((lib.load_record(paths[rid]).get("identifiers") or {}).get("doi") or "")
    if not pmcid:
        d = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
                + urllib.parse.quote(f'DOI:"{doi}"') + "&resultType=core&format=json")
        if d is None:
            return rid, "retry"
        res = ((d.get("resultList") or {}).get("result") or [{}])[0]
        if not (res.get("pmcid") and res.get("isOpenAccess") == "Y"):
            return rid, "no open full text"
        pmcid = res["pmcid"]
    xml = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", False)
    body = sections(xml) if xml else ""
    if not body:
        return rid, "retry"
    (OUT / f"{rid}.txt").write_text(
        f"# {rid}  https://doi.org/{doi}  {pmcid}\n\n# RECORD NOW\n{rec_text}\n\n# ARTICLE SECTIONS\n{body}\n",
        encoding="utf-8")
    time.sleep(0.5)
    return rid, "exported"


from concurrent.futures import ThreadPoolExecutor
counts = {}
with ThreadPoolExecutor(max_workers=WORKERS) as pool:
    for n, (rid, st) in enumerate(pool.map(fetch, pairs), 1):
        counts[st] = counts.get(st, 0) + 1
        print(f"{n}/{len(pairs)} {rid} {st}", flush=True)

zpath = VDIR / "full_302.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(OUT.glob("AOA*.txt")):
        z.write(f, f.name)
have = len(list(OUT.glob("AOA*.txt")))
print(f"\n{have} of {len(pairs)} exported. " + ", ".join(f"{k}: {v}" for k, v in counts.items()))
if counts.get("retry"):
    print("Run the same command again to fetch the rest; exported records are kept.")
print(f"Attach {zpath.relative_to(ROOT)} ({zpath.stat().st_size // 1024} KB)")
