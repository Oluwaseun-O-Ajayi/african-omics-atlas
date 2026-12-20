"""Collect the article PDFs for every record still indexed, in one run.

For each indexed record it tries, in order: Europe PMC's PDF (if the article is in PMC), the open-access
copy Unpaywall knows of, and the publisher's own PDF link (this works for subscription journals only when
your computer is on a network with library access, for example the campus network or VPN).

Saves each PDF as candidates/verify/rest/pdfs/<ID>.pdf (only real PDFs), skips files already there, and
writes candidates/verify/rest/to_download.csv with the link for each article it could not get. Then it
opens those links in your browser in groups of 10 (press Enter for the next group, or type q to stop).
Save those PDFs into candidates/verify/rest/manual with any file name: they are matched to records by DOI.

Finally it zips everything into candidates/verify/rest.zip. Run it again at any time; it resumes.

    python run/get_rest.py            (download, open the rest in the browser, zip)
    python run/get_rest.py --zip      (only zip again, after saving manual downloads)
"""
import concurrent.futures as cf
import csv
import json
import sys
import time
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

OUT = ROOT / "candidates" / "verify" / "rest"
PDFS, MANUAL = OUT / "pdfs", OUT / "manual"
PDFS.mkdir(parents=True, exist_ok=True)
MANUAL.mkdir(parents=True, exist_ok=True)
EMAIL = "africanomicsatlas@gmail.com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0 Safari/537.36", "Accept": "application/pdf,*/*"}


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.geturl()


def candidates(pmcid, doi):
    if pmcid:
        yield f"https://europepmc.org/articles/{pmcid}?pdf=render"
        yield f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={pmcid}&blobtype=pdf"
    try:
        body, _ = get(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={EMAIL}", timeout=30)
        info = json.loads(body)
        for loc in [info.get("best_oa_location") or {}] + (info.get("oa_locations") or []):
            if loc.get("url_for_pdf"):
                yield loc["url_for_pdf"]
    except Exception:  # noqa: BLE001
        pass
    d = doi.lower()
    tail = doi.split("/", 1)[1] if "/" in doi else doi
    if d.startswith("10.1371/"):
        yield f"https://journals.plos.org/plosone/article/file?id={doi}&type=printable"
    if d.startswith("10.1038/"):
        yield f"https://www.nature.com/articles/{tail}.pdf"
    if d.startswith("10.3389/"):
        yield f"https://www.frontiersin.org/articles/{doi}/pdf"
    if d.startswith(("10.1007/", "10.1186/")):
        yield f"https://link.springer.com/content/pdf/{doi}.pdf"
    if d.startswith(("10.1002/", "10.1111/")):
        yield f"https://onlinelibrary.wiley.com/doi/pdfdirect/{doi}"
    if d.startswith("10.1021/"):
        yield f"https://pubs.acs.org/doi/pdf/{doi}"
    if d.startswith("10.1080/"):
        yield f"https://www.tandfonline.com/doi/pdf/{doi}"
    if d.startswith("10.1177/"):
        yield f"https://journals.sagepub.com/doi/pdf/{doi}"
    if d.startswith(("10.3390/", "10.1155/")):
        try:
            _, page = get(f"https://doi.org/{doi}", timeout=30)
            yield page.rstrip("/") + ("/pdf" if "mdpi.com" in page else "")
        except Exception:  # noqa: BLE001
            pass


def fetch(row):
    rid, pmcid, doi = row["id"], row["pmcid"], row["doi"]
    dest = PDFS / f"{rid}.pdf"
    if dest.exists() and dest.read_bytes()[:4] == b"%PDF":
        return rid, "kept"
    for url in candidates(pmcid, doi):
        try:
            body, _ = get(url)
            if body[:4] == b"%PDF":
                dest.write_bytes(body)
                return rid, "downloaded"
        except Exception:  # noqa: BLE001
            time.sleep(2)
    return rid, "failed"


rows = []
for rec in lib.load_records():
    if rec.get("status") != "indexed":
        continue
    ids = rec.get("identifiers") or {}
    rows.append({"id": rec["id"], "pmcid": ids.get("pmcid") or "", "doi": ids.get("doi") or "",
                 "title": (rec.get("title") or "").replace("\n", " ")})
rows.sort(key=lambda r: r["id"])
with open(OUT / "rest_list.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["id", "pmcid", "doi", "title"])
    w.writeheader()
    w.writerows(rows)

if "--zip" not in sys.argv:
    todo = [r for r in rows if r["doi"] or r["pmcid"]]
    print(f"{len(todo)} indexed records; downloading three at a time ...", flush=True)
    failed = []
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        for i, (rid, status) in enumerate(pool.map(fetch, todo), 1):
            print(f"  {i}/{len(todo)} {rid}: {status}", flush=True)
            if status == "failed":
                failed.append(rid)
    by_id = {r["id"]: r for r in rows}
    with open(OUT / "to_download.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "link", "title"])
        for rid in failed:
            w.writerow([rid, f"https://doi.org/{by_id[rid]['doi']}", by_id[rid]["title"]])
    print(f"\n{len(todo) - len(failed)} PDFs saved; {len(failed)} to download in the browser "
          f"(list: candidates\\verify\\rest\\to_download.csv).")
    if failed:
        print("Save each one into candidates\\verify\\rest\\manual (any file name).")
        for start in range(0, len(failed), 10):
            group = failed[start:start + 10]
            ans = input(f"\nPress Enter to open articles {start + 1}-{start + len(group)} of {len(failed)} "
                        f"in the browser (q to stop): ").strip().lower()
            if ans == "q":
                break
            for rid in group:
                webbrowser.open(f"https://doi.org/{by_id[rid]['doi']}")
        input("\nWhen you have saved the PDFs you can get, press Enter to zip everything: ")

zpath = OUT.parent / "rest.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(PDFS.glob("AOA*.pdf")):
        z.write(p, f"pdfs/{p.name}")
    for p in sorted(MANUAL.glob("*.pdf")):
        z.write(p, f"manual/{p.name}")
    z.write(OUT / "rest_list.csv", "rest_list.csv")
n_auto, n_man = len(list(PDFS.glob("AOA*.pdf"))), len(list(MANUAL.glob("*.pdf")))
print(f"\nZipped {n_auto} named PDFs and {n_man} manual PDFs into candidates\\verify\\rest.zip. Attach that file.")
