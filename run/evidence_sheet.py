"""Collect raw article evidence for an accuracy sample, for a second checker.

For each row of the sample sheet this writes, from Europe PMC: publication type, first and last
author with their affiliations, the abstract, and from open-access full text the sentences that say
where samples or material came from, plus the start of the Methods. Nothing comes from the Atlas
record or the pipeline's guesses, so the second check stays independent of what is being checked.

Usage:
    python run/evidence_sheet.py candidates/sheets/precision_sample.csv
Writes candidates/sheets/precision_evidence.csv next to it.
"""
from __future__ import annotations

import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pipeline.enrich import FULLTEXT, sections  # noqa: E402
from pipeline.http import Client, HttpError  # noqa: E402

SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
WHERE = re.compile(r"\b(collected|obtained|purchased|recruited|enrolled|sampled|harvested|sourced|procured|"
                   r"donated|isolated from|grown (?:in|at)|study (?:site|area)|cohort)\b", re.I)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def affiliation(author: dict) -> str:
    details = (author.get("authorAffiliationDetailsList") or {}).get("authorAffiliation") or []
    affs = [d.get("affiliation") for d in details if d.get("affiliation")]
    return clean(affs[0] if affs else author.get("affiliation") or "")


def evidence(client, doi: str) -> dict:
    data = client.get(SEARCH, {"query": f'DOI:"{doi}"', "resultType": "core", "format": "json", "pageSize": 1})
    hits = ((data or {}).get("resultList") or {}).get("result") or []
    if not hits:
        return {"found": "no"}
    r = hits[0]
    authors = ((r.get("authorList") or {}).get("author")) or []
    first, last = (authors[0], authors[-1]) if authors else ({}, {})
    out = {
        "found": "yes",
        "pub_types": "; ".join((r.get("pubTypeList") or {}).get("pubType") or []),
        "first_author": first.get("fullName", ""), "first_affiliation": affiliation(first),
        "last_author": last.get("fullName", ""), "last_affiliation": affiliation(last),
        "abstract": clean(r.get("abstractText"))[:3000],
        "sample_sentences": "", "methods_start": "",
    }
    pmcid = r.get("pmcid")
    if pmcid and r.get("isOpenAccess") == "Y":
        try:
            xml = client.get(FULLTEXT.format(pmcid=pmcid), kind="text")
            sec = sections(ET.fromstring(xml))
            methods = clean(" ".join(sec["methods"]))
            sents = [s for s in re.split(r"(?<=[.!?])\s+", methods) if WHERE.search(s)]
            out["sample_sentences"] = " | ".join(sents[:8])[:3000]
            out["methods_start"] = methods[:2000]
        except (HttpError, ET.ParseError) as exc:
            out["methods_start"] = f"(full text not read: {exc})"
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    src = Path(argv[0])
    with src.open(encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    client = Client(timeout=30, attempts=3)
    cols = ["id", "doi", "found", "pub_types", "first_author", "first_affiliation", "last_author",
            "last_affiliation", "abstract", "sample_sentences", "methods_start"]
    out_path = src.with_name("precision_evidence.csv")
    with out_path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for i, row in enumerate(rows, 1):
            doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", row.get("link") or "").strip()
            try:
                ev = evidence(client, doi) if doi else {"found": "no DOI"}
            except HttpError as exc:
                ev = {"found": f"error: {exc}"}
            w.writerow({"id": row["id"], "doi": doi, **{k: ev.get(k, "") for k in cols[2:]}})
            if i % 20 == 0:
                print(f"  {i}/{len(rows)} articles read", flush=True)
    print(f"Wrote {out_path} ({len(rows)} rows).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
