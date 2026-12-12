"""Export what a curator needs to verify a batch of records: each record as it stands, and the article's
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
VDIR.mkdir(parents=True, exist_ok=True)
NOFT = VDIR / "no_full_text.csv"
no_ft = set(NOFT.read_text(encoding="utf-8").split()) if NOFT.exists() else set()

sample = ROOT / "candidates" / "sheets" / "precision_sample_reconciled.csv"
first = set()
if sample.exists():
    first = {r["id"] for r in csv.DictReader(open(sample, encoding="utf-8-sig")) if r["ok_in_scope"] == "yes"}
paths = {p.stem: p for p in lib.STUDIES_DIR.glob("AOA*.yaml")}
recs = {i: lib.load_record(p) for i, p in paths.items()}
order = sorted((i for i in recs if recs[i].get("status") == "indexed" and i not in no_ft),
               key=lambda i: (i not in first, -(recs[i].get("year") or 0), i))
batch = 1 + max([int(m.group(1)) for f in VDIR.glob("batch_*.zip") if (m := re.match(r"batch_(\d+)\.zip$", f.name))] or [0])
outdir = VDIR / f"batch_{batch}"
outdir.mkdir(parents=True, exist_ok=True)
done, failed, newly_no = [], [], []
for rid in order[:MAX_TRIES]:
    if len(done) >= SIZE:
        break
    ids = recs[rid].get("identifiers") or {}
    doi, pmcid = ids.get("doi") or "", ids.get("pmcid") or ""
    d = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
            + urllib.parse.quote(f'PMCID:{pmcid}' if pmcid else f'DOI:"{doi}"') + "&resultType=core&format=json")
    time.sleep(2)
    if d is None:
        failed.append(rid)
        print(f"{rid} lookup failed (Europe PMC busy); will retry next run", flush=True)
        continue
    res = ((d.get("resultList") or {}).get("result") or [{}])[0]
    if not (res.get("pmcid") and res.get("isOpenAccess") == "Y"):
        newly_no.append(rid)
        print(f"{rid} no open full text", flush=True)
        continue
    xml = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{res['pmcid']}/fullTextXML", False)
    time.sleep(2)
    body = sections(xml) if xml else ""
    if not body:
        failed.append(rid)
        print(f"{rid} full text not read; will retry next run", flush=True)
        continue
    (outdir / f"{rid}.txt").write_text(
        f"# {rid}  https://doi.org/{doi}  {res['pmcid']}\n\n# RECORD NOW\n{paths[rid].read_text(encoding='utf-8')}\n\n"
        f"# ARTICLE SECTIONS\n{body}\n", encoding="utf-8")
    done.append(rid)
    print(f"{len(done)}/{SIZE} {rid} exported", flush=True)

if newly_no:
    with open(NOFT, "a", encoding="utf-8") as f:
        f.write("".join(f"{i}\n" for i in newly_no))
if not done:
    outdir.rmdir()
    print(f"Nothing exported ({len(failed)} lookups failed, {len(newly_no)} without open full text). Run again in a few minutes.")
    sys.exit(1)
zpath = VDIR / f"batch_{batch}.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(outdir.iterdir()):
        z.write(f, f.name)
print(f"\n{len(done)} exported; {len(newly_no)} have no open full text; {len(failed)} lookups failed (retried next run).")
print(f"Attach {zpath.relative_to(ROOT)}")
