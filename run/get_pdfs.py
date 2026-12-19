"""Download the article PDFs for the records still held after batches 10-17.

Reads candidates/verify/held_ids.tsv (ID, PMCID, DOI). Tries Europe PMC's PDF first, then the
publisher's own PDF link for PLOS, MDPI, Nature/Scientific Reports and Frontiers. Saves each as
candidates/verify/pdfs2/<ID>.pdf (only files that really are PDFs), skips files already there,
lists what could not be downloaded with its link, and zips the folder to candidates/verify/pdfs2.zip.

Run:  python run/get_pdfs.py
"""
import concurrent.futures as cf
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "candidates" / "verify"
OUT = V / "pdfs2"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0 Safari/537.36", "Accept": "application/pdf,*/*"}


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.geturl()


def candidates(pmcid, doi):
    yield f"https://europepmc.org/articles/{pmcid}?pdf=render"
    yield f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={pmcid}&blobtype=pdf"
    d = doi.lower()
    if d.startswith("10.1371/"):
        yield f"https://journals.plos.org/plosone/article/file?id={doi}&type=printable"
    elif d.startswith("10.1038/"):
        yield f"https://www.nature.com/articles/{doi.split('/', 1)[1]}.pdf"
    elif d.startswith("10.3389/"):
        yield f"https://www.frontiersin.org/articles/{doi}/pdf"
    elif d.startswith("10.3390/"):
        try:
            _, page = get(f"https://doi.org/{doi}", timeout=30)
            yield page.rstrip("/") + "/pdf"
        except Exception:  # noqa: BLE001
            pass


def fetch(row):
    rid, pmcid, doi = row
    dest = OUT / f"{rid}.pdf"
    if dest.exists() and dest.read_bytes()[:4] == b"%PDF":
        return rid, "kept", ""
    for url in candidates(pmcid, doi):
        for attempt in range(2):
            try:
                body, _ = get(url)
                if body[:4] == b"%PDF":
                    dest.write_bytes(body)
                    return rid, "downloaded", url.split("/")[2]
                break  # not a PDF (a web page); try the next link
            except Exception:  # noqa: BLE001
                time.sleep(3 * (attempt + 1))
    return rid, "failed", f"https://doi.org/{doi}"


rows = [line.split("\t") for line in (V / "held_ids.tsv").read_text(encoding="utf-8").splitlines() if line.strip()]
print(f"{len(rows)} articles; downloading three at a time ...", flush=True)
failed = []
with cf.ThreadPoolExecutor(max_workers=3) as pool:
    for i, (rid, status, info) in enumerate(pool.map(fetch, rows), 1):
        print(f"  {i}/{len(rows)} {rid}: {status} {info}", flush=True)
        if status == "failed":
            failed.append((rid, info))

pdfs = sorted(OUT.glob("AOA*.pdf"))
with zipfile.ZipFile(V / "pdfs2.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for p in pdfs:
        z.write(p, p.name)
print(f"\n{len(pdfs)} of {len(rows)} PDFs saved; zipped to candidates\\verify\\pdfs2.zip")
if failed:
    lines = ["id,link"] + [f"{r},{u}" for r, u in failed]
    (V / "pdfs2_failed.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(failed)} could not be downloaded; their links are in candidates\\verify\\pdfs2_failed.csv:")
    for r, u in failed:
        print(f"  {r}  {u}")
