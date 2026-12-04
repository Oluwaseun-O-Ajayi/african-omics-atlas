"""Measure how accurate the Atlas is: precision of automatic indexing and recall of the harvest.

Precision: of the studies the pipeline indexed automatically, what share are correct?
Recall: of the studies in an independent reference list, what share did the harvest find?

Both are reported with 95% Wilson confidence intervals, so a small sample is never presented as
more certain than it is. Results are written to data/accuracy.json, which the website and the
launch report show with their sample sizes and dates.

Steps (Terminal or PowerShell, repository folder):

  1. Draw the sample (fixed seed, so anyone can draw the same one):
       python scripts/evaluate.py sample --n 200
     This writes candidates/sheets/precision_sample.csv.
  2. Open the sheet in Excel or LibreOffice. For each row, read the article and fill each
     `ok_` column with yes or no (leave it empty if you cannot tell; write "missing" when the record
     leaves a field empty that the article gives). Save as CSV.
     Two people checking the same rows independently gives the strongest result: give each a copy.
  3. Score it:
       python scripts/evaluate.py score candidates/sheets/precision_sample.csv
     With a second checker's sheet, add --second <their file> to report agreement (Cohen's kappa).
  4. Recall against a reference list (CSV with a `doi` or `pmid` column, from a source the
     harvest did not use, for example a consortium's publication list):
       python scripts/evaluate.py recall reference.csv --name "H3Africa publications"
     Studies the harvest missed are written to candidates/sheets/recall_missed.csv for review.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402

ACCURACY = lib.ROOT / "data" / "accuracy.json"
SHEETS = lib.ROOT / "candidates" / "sheets"
# Each checked field: (column in the sheet, what the checker confirms, how the Atlas value is shown)
FIELDS = [
    ("ok_in_scope", "The study meets the Atlas scope (omics scale, involves Africa)", lambda r: "yes (indexed)"),
    ("ok_omics_types", "Omics types are right", lambda r: ", ".join(r.get("omics_types") or [])),
    ("ok_sample_origin", "Countries where samples were collected are right",
     lambda r: ", ".join((r.get("sample_origin") or {}).get("countries") or []) or "not stated"),
    ("ok_first_author_country", "First author's country is right",
     lambda r: ", ".join(((r.get("authorship") or {}).get("first_author") or {}).get("countries") or [])),
    ("ok_senior_author_country", "Last author's country is right",
     lambda r: ", ".join(((r.get("authorship") or {}).get("senior_author") or {}).get("countries") or [])),
]


SHORT = {"ok_in_scope": "in scope", "ok_omics_types": "omics types", "ok_sample_origin": "sample origin",
         "ok_first_author_country": "first author's country", "ok_senior_author_country": "last author's country"}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson score interval for a proportion k/n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def kappa(a: list[str], b: list[str]) -> float | None:
    """Cohen's kappa for two checkers' yes/no answers on the same rows."""
    pairs = [(x, y) for x, y in zip(a, b) if x in ("yes", "no") and y in ("yes", "no")]
    if not pairs:
        return None
    n = len(pairs)
    po = sum(x == y for x, y in pairs) / n
    pa, pb = sum(x == "yes" for x, _ in pairs) / n, sum(y == "yes" for _, y in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def _yes_no(v: str) -> str:
    v = (v or "").strip().lower()
    return {"y": "yes", "yes": "yes", "1": "yes", "true": "yes", "n": "no", "no": "no", "0": "no", "false": "no"}.get(v, "")


def auto_indexed(records: list[dict]) -> list[dict]:
    return [r for r in records if "auto-indexed" in (r.get("tags") or []) and r["status"] != "withdrawn"]


def cmd_sample(a) -> int:
    pool = sorted(auto_indexed(lib.load_records()), key=lambda r: r["id"])
    if not pool:
        print("No auto-indexed records yet. Run the harvest and `python scripts/run_pipeline.py auto` first.")
        return 1
    rng = random.Random(a.seed)
    chosen = sorted(rng.sample(pool, min(a.n, len(pool))), key=lambda r: r["id"])
    SHEETS.mkdir(parents=True, exist_ok=True)
    out = Path(a.out) if a.out else SHEETS / "precision_sample.csv"
    cols = ["id", "title", "year", "journal", "link"] + [x for f, _, _ in FIELDS for x in (f"atlas_{f[3:]}", f)] + ["notes"]
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in chosen:
            ids = r.get("identifiers") or {}
            link = f"https://doi.org/{ids['doi']}" if ids.get("doi") else (f"https://pubmed.ncbi.nlm.nih.gov/{ids['pmid']}/" if ids.get("pmid") else "")
            row = {"id": r["id"], "title": r["title"], "year": r.get("year") or "", "journal": r.get("journal", ""), "link": link, "notes": ""}
            for f, _, show in FIELDS:
                row[f"atlas_{f[3:]}"] = show(r)
                row[f] = ""
            w.writerow(row)
    print(f"Sample of {len(chosen)} from {len(pool)} auto-indexed records (seed {a.seed}) written to {out}.")
    print("Fill each ok_ column with yes or no, save as CSV, then run: python scripts/evaluate.py score " + str(out))
    return 0


def read_sheet(path: str) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def score_rows(rows: list[dict]) -> dict:
    fields = {}
    for f, label, _ in FIELDS:
        vals = [_yes_no(r.get(f, "")) for r in rows]
        n = sum(v in ("yes", "no") for v in vals)
        k = sum(v == "yes" for v in vals)
        lo, hi = wilson(k, n)
        # "missing": the record leaves the field empty although the article gives it. Counted apart from
        # errors and published as completeness, so a gap is never presented as a wrong value.
        missing = sum(1 for r in rows if (r.get(f, "") or "").strip().lower() == "missing")
        fields[f[3:]] = {"label": label, "short": SHORT[f], "correct": k, "assessed": n,
                         "rate": round(k / n, 3) if n else None, "ci95": [round(lo, 3), round(hi, 3)] if n else None,
                         "missing": missing}
    return fields


def cmd_score(a) -> int:
    rows = read_sheet(a.sheet)
    fields = score_rows(rows)
    checked = sum(1 for r in rows if any(_yes_no(r.get(f, "")) for f, _, _ in FIELDS))
    if not checked:
        print(f"No answers yet in {a.sheet}: fill the ok_ columns with yes or no, save as CSV, then score again. Nothing was saved.")
        return 1
    result = {"date": dt.date.today().isoformat(), "sample_size": len(rows), "seed": a.seed, "fields": fields}
    if a.second:
        other = {r["id"]: r for r in read_sheet(a.second)}
        result["agreement"] = {f[3:]: kappa([_yes_no(r.get(f, "")) for r in rows],
                                            [_yes_no(other.get(r["id"], {}).get(f, "")) for r in rows]) for f, _, _ in FIELDS}
    acc = json.loads(ACCURACY.read_text(encoding="utf-8")) if ACCURACY.exists() else {}
    acc["precision"] = result
    ACCURACY.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
    print(f"Precision of automatic indexing ({checked} of {len(rows)} sampled records checked so far):")
    for k, v in fields.items():
        if v["assessed"]:
            print(f"  {v['label']}: {v['correct']}/{v['assessed']} = {100 * v['rate']:.1f}% "
                  f"(95% CI {100 * v['ci95'][0]:.1f} to {100 * v['ci95'][1]:.1f})")
        else:
            print(f"  {v['label']}: not assessed")
    if a.second:
        print("  Agreement between checkers (Cohen's kappa):", result["agreement"])
    print(f"Saved to {ACCURACY.relative_to(lib.ROOT)}.")
    return 0


def _norm_ids(row: dict) -> dict:
    doi = (row.get("doi") or "").strip().lower()
    for p in ("https://doi.org/", "http://doi.org/", "doi:"):
        doi = doi[len(p):] if doi.startswith(p) else doi
    return {"doi": doi, "pmid": (row.get("pmid") or "").strip()}


def recall_counts(reference: list[dict], records: list[dict], store=None) -> tuple[dict, list[dict]]:
    in_atlas = {("doi", (r.get("identifiers") or {}).get("doi", "").lower()) for r in records} | \
               {("pmid", str((r.get("identifiers") or {}).get("pmid", ""))) for r in records}
    found = candidate = 0
    missed = []
    refs = [_norm_ids(x) for x in reference]
    refs = [x for x in refs if x["doi"] or x["pmid"]]
    for x in refs:
        if ("doi", x["doi"]) in in_atlas and x["doi"] or ("pmid", x["pmid"]) in in_atlas and x["pmid"]:
            found += 1
            continue
        key = store.find(x) if store else None
        if key:
            candidate += 1
            row = store.db.execute("SELECT state, reason, score FROM candidates WHERE key=?", (key,)).fetchone()
            missed.append({**x, "harvested": "yes", "state": row["state"], "reason": row["reason"] or "", "score": row["score"]})
        else:
            missed.append({**x, "harvested": "no", "state": "", "reason": "", "score": ""})
    n = len(refs)
    lo, hi = wilson(found, n)
    lo2, hi2 = wilson(found + candidate, n)
    return ({"reference_size": n, "in_atlas": found, "harvested_not_indexed": candidate,
             "recall_atlas": round(found / n, 3) if n else None, "ci95_atlas": [round(lo, 3), round(hi, 3)],
             "recall_harvest": round((found + candidate) / n, 3) if n else None, "ci95_harvest": [round(lo2, 3), round(hi2, 3)]},
            missed)


def cmd_recall(a) -> int:
    reference = read_sheet(a.reference)
    store = None
    try:
        from pipeline.store import Store
        store = Store()
    except Exception as exc:  # the store is optional: without it only Atlas records are checked
        print(f"Candidate store not available ({exc}); checking Atlas records only.")
    counts, missed = recall_counts(reference, lib.load_records(), store)
    if not counts["reference_size"]:
        print("The reference file needs a `doi` or `pmid` column with at least one value.")
        return 1
    counts.update(name=a.name, date=dt.date.today().isoformat())
    acc = json.loads(ACCURACY.read_text(encoding="utf-8")) if ACCURACY.exists() else {}
    acc.setdefault("recall", [])
    acc["recall"] = [x for x in acc["recall"] if x.get("name") != a.name] + [counts]
    ACCURACY.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
    SHEETS.mkdir(parents=True, exist_ok=True)
    out = SHEETS / "recall_missed.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["doi", "pmid", "harvested", "state", "reason", "score"])
        w.writeheader()
        w.writerows(missed)
    c = counts
    print(f"Recall against '{a.name}' ({c['reference_size']} studies):")
    print(f"  In the Atlas: {c['in_atlas']} = {100 * c['recall_atlas']:.1f}% (95% CI {100 * c['ci95_atlas'][0]:.1f} to {100 * c['ci95_atlas'][1]:.1f})")
    print(f"  Found by the harvest (in the Atlas or awaiting triage): {c['in_atlas'] + c['harvested_not_indexed']} = "
          f"{100 * c['recall_harvest']:.1f}% (95% CI {100 * c['ci95_harvest'][0]:.1f} to {100 * c['ci95_harvest'][1]:.1f})")
    print(f"  Not in the Atlas: {len(missed)}, listed in {out.relative_to(lib.ROOT)} with the reason where the harvest saw them.")
    print("  Note: a reference list may include studies outside the Atlas scope; review the missed list before quoting recall.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sample", help="draw a random sample of auto-indexed records to check")
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_sample)
    p = sub.add_parser("score", help="score a checked sample")
    p.add_argument("sheet")
    p.add_argument("--second", help="the same sample checked by a second person")
    p.add_argument("--seed", type=int, default=2026)
    p.set_defaults(fn=cmd_score)
    p = sub.add_parser("recall", help="compare the Atlas with a reference list of studies")
    p.add_argument("reference")
    p.add_argument("--name", required=True, help="name of the reference list, shown with the result")
    p.set_defaults(fn=cmd_recall)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
