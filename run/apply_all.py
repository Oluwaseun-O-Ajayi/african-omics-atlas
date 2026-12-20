"""Apply several verify batches in one go.

0. Corrects first or last author names that differ from the article (run/author_fixes.py).
1. Reads the author lists for every record still to verify, four at a time, and saves them in
   candidates/verify/authors/ (the same saved copies the batch scripts use).
2. Runs each batch with --apply from those saved copies, with no pause between records.
   Names are compared without accents (Maïga = Maiga), and the author lists read by hand from
   the PDFs (run/author_fixes.py) are used for those records in place of Europe PMC's.

Records already verified are skipped, so a batch applied before is safe to include. A record
whose author check fails is listed and left as it is. Output is written as UTF-8, so it can be
saved with Tee-Object.

Run:  python run/apply_all.py            (batches 10 to 19)
      python run/apply_all.py 12 13 14   (only those batches)
"""
import concurrent.futures as cf
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "run"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(RUN))
import atlas_lib as lib  # noqa: E402
from author_fixes import BY_HAND as EXTRA_BY_HAND, NAME_FIXES  # noqa: E402

nums = [a for a in sys.argv[1:] if a.isdigit()] or [str(n) for n in range(10, 20)]
LOOP = '\napply = "--apply" in sys.argv\n'
PAUSE = "\n    time.sleep(2)\n"
OLD_SAME = '''def same_person(rec_name, a):
    s = re.sub(r"[^a-z]", "", a["surname"].lower())
    return bool(s) and s in re.sub(r"[^a-z]", "", (rec_name or "").lower())
'''
NEW_SAME = '''def _fold(x):
    import unicodedata
    x = (x or "").replace("\\u0131", "i").replace("\\u00f8", "o").replace("\\u00df", "ss")
    x = "".join(ch for ch in unicodedata.normalize("NFKD", x) if not unicodedata.combining(ch))
    return re.sub(r"[^a-z]", "", x.lower())


def same_person(rec_name, a):
    s = _fold(a["surname"])
    return bool(s) and s in _fold(rec_name)
'''

OLD_CALL = '    authors, source = article_authors(pmcid) if pmcid else (None, "no PMCID")\n'
NEW_CALL = ('    authors, source = ((EXTRA_BY_HAND[rid], "author list read by hand from the article PDF") if rid in EXTRA_BY_HAND\n'
            '                       else (article_authors(pmcid) if pmcid else (None, "no PMCID")))\n')

scripts = []
for n in nums:
    p = RUN / f"verify_batch_{n}.py"
    if not p.exists():
        sys.exit(f"Missing {p.name}. Copy that update into the project first, then run this again.")
    src = p.read_text(encoding="utf-8")
    if LOOP not in src or PAUSE not in src or OLD_SAME not in src:
        sys.exit(f"{p.name} is not in the expected format; run it on its own instead.")
    src = src.replace(PAUSE, "\n    pass\n").replace(OLD_SAME, NEW_SAME)
    src = src.replace(LOOP, "\nBY_HAND.update(EXTRA_BY_HAND)" + LOOP)
    if OLD_CALL not in src:
        sys.exit(f"{p.name} is not in the expected format; run it on its own instead.")
    src = src.replace(OLD_CALL, NEW_CALL)
    scripts.append((n, p, src))

# Step 0: author names corrected to the article
for rid, fix in NAME_FIXES.items():
    path = lib.STUDIES_DIR / f"{rid}.yaml"
    if not path.exists():
        continue
    rec = lib.load_record(path)
    if rec.get("status") != "indexed":
        continue
    changed = []
    for key, name in fix.items():
        old = rec["authorship"][key].get("name")
        if old != name:
            rec["authorship"][key]["name"] = name
            changed.append(f"{key}: {old} -> {name}")
    if changed:
        lib.dump_record(rec, path)
        print(f"{rid}: " + "; ".join(changed), flush=True)

# Step 1: author lists for all records still indexed, fetched in parallel and saved
todo = {}
for n, p, src in scripts:
    ns = {"__file__": str(p), "__name__": f"verify_batch_{n}", "EXTRA_BY_HAND": EXTRA_BY_HAND}
    exec(compile(src.split(LOOP)[0], str(p), "exec"), ns)  # definitions only, no changes
    for rid in ns["D"]:
        if rid in ns["HOLD"] or rid in EXTRA_BY_HAND:
            continue
        path = lib.STUDIES_DIR / f"{rid}.yaml"
        if not path.exists():
            continue
        rec = lib.load_record(path)
        pmcid = (rec.get("identifiers") or {}).get("pmcid")
        if rec.get("status") == "indexed" and pmcid and not (ns["CACHE"] / f"{pmcid}.json").exists():
            todo[pmcid] = ns["article_authors"]

print(f"Reading {len(todo)} author lists from Europe PMC, four at a time ...", flush=True)
failed = []
with cf.ThreadPoolExecutor(max_workers=4) as pool:
    futs = {pool.submit(fn, pmcid): pmcid for pmcid, fn in todo.items()}
    for i, f in enumerate(cf.as_completed(futs), 1):
        try:
            authors, source = f.result()
        except Exception as exc:  # noqa: BLE001
            authors, source = None, str(exc)[:80]
        if not authors:
            failed.append(futs[f])
        print(f"  {i}/{len(todo)} {futs[f]}: {'ok' if authors else 'failed, ' + source}", flush=True)

# Step 2: apply each batch
for n, p, src in scripts:
    print(f"\n===== verify_batch_{n}.py --apply =====", flush=True)
    sys.argv = [str(p), "--apply"]
    ns = {"__file__": str(p), "__name__": "__main__", "EXTRA_BY_HAND": EXTRA_BY_HAND}
    exec(compile(src, str(p), "exec"), ns)

print("\nAll batches done. Next: python scripts\\validate.py, python scripts\\build.py, python -m pytest -q")
if failed:
    print(f"{len(failed)} author lists could not be read; run this again later to retry those records.")
