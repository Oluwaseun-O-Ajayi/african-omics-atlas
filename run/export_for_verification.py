"""Export what a curator needs to verify a batch of records: each record as it stands, and the article's
Methods, data availability, funding, acknowledgements and ethics text (open-access full text from Europe PMC).
Reads only; changes no record.

    python run/export_for_verification.py --batch 1
Writes candidates/verify/batch_1/<ID>.txt (one per record with open full text) and
candidates/verify/batch_1.zip to attach. Records without open full text are listed in skipped.txt.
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

SIZE = 25
batch = int(sys.argv[sys.argv.index("--batch") + 1]) if "--batch" in sys.argv else 1
cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
UA = {"User-Agent": f"AfricanOmicsAtlas-review (mailto:{cfg.get('contact_email') or 'africanomicsatlas@gmail.com'})"}
WANT = re.compile(r"method|material|experiment|procedure|data availab|availability|funding|acknowledg|ethic|"
                  r"institutional review|informed consent|declaration|statement|sample|collection|instrument|analys", re.I)


def get(url, as_json=True):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                body = r.read().decode("utf-8", "replace")
                return json.loads(body) if as_json else body
        except Exception:  # noqa: BLE001
            time.sleep(3 * (attempt + 1))
    return {} if as_json else ""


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
    return "\n\n".join(out)


sample = ROOT / "candidates" / "sheets" / "precision_sample_reconciled.csv"
checked = [r["id"] for r in csv.DictReader(open(sample, encoding="utf-8-sig")) if r["ok_in_scope"] == "yes"]
paths = {p.stem: p for p in lib.STUDIES_DIR.glob("AOA*.yaml")}
recs = {i: lib.load_record(paths[i]) for i in checked if i in paths}
order = sorted((i for i in recs if recs[i].get("status") == "indexed"), key=lambda i: (-(recs[i].get("year") or 0), i))
part = order[(batch - 1) * SIZE: batch * SIZE]
outdir = ROOT / "candidates" / "verify" / f"batch_{batch}"
outdir.mkdir(parents=True, exist_ok=True)
skipped = []
for n, rid in enumerate(part, 1):
    doi = (recs[rid].get("identifiers") or {}).get("doi") or ""
    res = {}
    if doi:
        d = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
                + urllib.parse.quote(f'DOI:"{doi}"') + "&resultType=core&format=json")
        res = ((d.get("resultList") or {}).get("result") or [{}])[0]
    if not (res.get("pmcid") and res.get("isOpenAccess") == "Y"):
        skipped.append(f"{rid}\thttps://doi.org/{doi}\tno open full text in Europe PMC")
        print(f"{n}/{len(part)} {rid} skipped (no open full text)", flush=True)
        continue
    time.sleep(1)
    body = sections(get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{res['pmcid']}/fullTextXML", False))
    (outdir / f"{rid}.txt").write_text(
        f"# {rid}  https://doi.org/{doi}  {res['pmcid']}\n\n# RECORD NOW\n{paths[rid].read_text(encoding='utf-8')}\n\n"
        f"# ARTICLE SECTIONS\n{body}\n", encoding="utf-8")
    print(f"{n}/{len(part)} {rid} exported", flush=True)
    time.sleep(1)
(outdir / "skipped.txt").write_text("\n".join(skipped) + "\n", encoding="utf-8")
zpath = outdir.parent / f"batch_{batch}.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(outdir.iterdir()):
        z.write(f, f.name)
print(f"{len(part) - len(skipped)} exported, {len(skipped)} without open full text. Attach {zpath.relative_to(ROOT)}")
