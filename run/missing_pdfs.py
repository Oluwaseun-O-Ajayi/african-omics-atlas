import csv, sys
from pathlib import Path
sys.path.insert(0, "scripts")
import atlas_lib as lib
v = Path("candidates/verify")
ids = [l.split("\t")[0].strip() for l in (v / "ids_302_pmc.tsv").read_text(encoding="utf-8").splitlines() if l.strip()]
have = {p.stem for p in (v / "full").glob("AOA*.txt")}
miss = [i for i in ids if i not in have]
(v / "pdfs").mkdir(exist_ok=True)
with open(v / "missing_full_text.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "save_as", "link", "title"])
    for i in miss:
        r = lib.load_record(lib.STUDIES_DIR / f"{i}.yaml")
        doi = (r.get("identifiers") or {}).get("doi") or ""
        w.writerow([i, f"{i}.pdf", f"https://doi.org/{doi}" if doi else "", r.get("title", "")])
        print(f"{i}  https://doi.org/{doi}")
print(f"\n{len(miss)} articles to download. Save each PDF as <ID>.pdf in candidates\\verify\\pdfs")
