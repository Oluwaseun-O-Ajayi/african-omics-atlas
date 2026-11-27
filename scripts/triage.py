#!/usr/bin/env python3
"""Review harvested candidates one at a time in the terminal (highest score first).

    python scripts/triage.py            # work through new candidates in the pipeline store
    python scripts/triage.py --limit 20 # stop after 20 decisions

For large batches, spreadsheet triage is faster: scripts/run_pipeline.py export / import.

For each candidate, open the DOI link, read the title and abstract, then:
    i  include  (creates data/studies/AOA######.yaml with status 'indexed')
    e  exclude  (logged to candidates/excluded.csv with a reason code)
    s  skip     (stays in the queue)
    q  quit     (saves progress)

Set your curator handle once with: export AOA_CURATOR="github-handle"
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402

EXCLUSION_REASONS = {
    "R1": "review, editorial, commentary or meta-analysis",
    "R2": "no new omics measurements (reanalysis, in silico, or non-omics assay)",
    "R3": "below omics scale (fewer than 20 analytes and not a complete class profile)",
    "R4": "no African sample origin or African-affiliated lead author",
    "R5": "preprint or duplicate of an indexed article",
    "R6": "other (explain in note)",
    "R7": "laboratory strain, colony or cell line kept outside Africa (no other African connection)",
}


def candidate_to_record(c: dict, record_id: str, curator: str, *, omics_types, platforms,
                        organism_group, sample_countries, publication_type="research_article") -> dict:
    """Turn a confirmed candidate into an 'indexed' record. Pure function, used by tests."""
    ids = {k: c[k] for k in ("doi", "pmid", "pmcid", "openalex") if c.get(k)}
    authorship = {
        "first_author": c["first_author"],
        "senior_author": c["senior_author"],
        "corresponding_authors": c.get("corresponding_authors") or [],
        "author_count": c.get("author_count") or 1,
        "authors_with_african_affiliation": c.get("authors_with_african_affiliation") or 0,
        "evidence": "structured_metadata",
    }
    today = dt.date.today().isoformat()
    record = {
        "id": record_id,
        "schema_version": lib.STUDY_SCHEMA_VERSION,
        "status": "indexed",
        "title": lib.clean_title(c["title"]),
        "year": c["year"],
        "journal": c.get("journal") or "",
        "identifiers": ids,
        "publication_type": publication_type,
        "omics_types": omics_types,
        "platforms": platforms,
        "organism_group": organism_group,
        "sample_origin": {"countries": sample_countries,
                          "evidence": "stated" if sample_countries else "not_reviewed"},
        "authorship": authorship,
        "measurement": {"countries": [], "evidence": "not_reviewed"},
        "data": {"status": "not_reviewed", "evidence": "not_reviewed"},
        "funding": {"countries": [], "evidence": "not_reviewed"},
        "provenance": {"source": "openalex_harvest", "created": today, "curators": [curator],
                       "note": "Scope, omics types, platforms, organism group and sample origin confirmed "
                               "from title and abstract at triage."},
    }
    if not record["journal"]:
        del record["journal"]
    return record


def ask(prompt: str, default: str = "") -> str:
    shown = f" [{default}]" if default else ""
    value = input(f"{prompt}{shown}: ").strip()
    return value or default


def ask_list(prompt: str, default: list[str], allowed: set[str] | None) -> list[str]:
    while True:
        raw = ask(prompt + " (comma separated)", ",".join(default))
        values = [v.strip() for v in raw.split(",") if v.strip()]
        bad = [v for v in values if allowed is not None and v not in allowed]
        if not bad:
            return values
        print(f"   Not in vocabulary: {', '.join(bad)}. Allowed: {', '.join(sorted(allowed))}")


def show(c: dict, index: int, total: int) -> None:
    fa, sa = c.get("first_author") or {}, c.get("senior_author") or {}
    print("\n" + "=" * 78)
    print(f"[{index}/{total}] {c['title']}")
    print(f"  {c.get('journal') or 'unknown journal'}, {c.get('year')}")
    if c.get("doi"):
        print(f"  https://doi.org/{c['doi']}")
    print(f"  first author : {fa.get('name')} {fa.get('countries')}")
    print(f"  senior author: {sa.get('name')} {sa.get('countries')}")
    g = c.get("guesses") or {}
    print(f"  suggested    : omics={g.get('omics_types')} platforms={g.get('platforms')} "
          f"organism={g.get('organism_group')} countries={g.get('sample_countries_mentioned')}")
    if c.get("flags"):
        print(f"  flags        : {', '.join(c['flags'])}")


def main(argv=None) -> int:
    from pipeline.store import Store
    from pipeline import triage_sheets as TS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    curator = os.environ.get("AOA_CURATOR") or ask("Your curator handle (GitHub username or ORCID)")
    st = Store()
    st.seed_known(lib.load_records(), TS.EXCLUDED)
    rows = st.rows("state='new'")
    if not rows:
        print("No new candidates. Run: python scripts/run_pipeline.py harvest")
        return 0
    terms = lib.load_terms()
    africa = lib.african_iso3()
    decisions = 0
    for i, c in enumerate(rows, 1):
        if args.limit is not None and decisions >= args.limit:
            break
        c = {**c, "corresponding_authors": c.get("corresponding") or [],
             "authors_with_african_affiliation": c.get("african_authors")}
        show(c, i, len(rows))
        choice = ask("  include / exclude / skip / quit (i/e/s/q)", "s").lower()
        if choice == "q":
            break
        if choice == "e":
            for code, text in EXCLUSION_REASONS.items():
                print(f"     {code}  {text}")
            reason = ask("  reason code", "R1").upper()
            note = ask("  note (optional)") if reason == "R6" else ""
            TS._append_excluded([c], reason, note, curator)
            st.set(c["key"], state="excluded", reason=reason)
            st.commit()
            decisions += 1
        elif choice == "i":
            g = c.get("guesses") or {}
            omics = ask_list("  omics types", g.get("omics_types") or [], set(terms["omics_types"]))
            platforms = ask_list("  platforms", g.get("platforms") or [], set(terms["platforms"]))
            organism = ask("  organism group", g.get("organism_group") or "human")
            while organism not in terms["organism_groups"]:
                organism = ask(f"  organism group, one of {', '.join(terms['organism_groups'])}")
            countries = ask_list("  sample origin countries, ISO3 (blank if unknown)",
                                 g.get("sample_countries_mentioned") or [], None)
            pub_type = ask("  publication type", "research_article")
            if not c.get("first_author") or not c.get("year"):
                print("  Missing authorship or year in the harvested metadata; use spreadsheet triage for this one.")
                continue
            rid = lib.next_id({p.stem for p in lib.record_paths()})
            record = candidate_to_record(c, rid, curator, omics_types=omics, platforms=platforms,
                                         organism_group=organism, sample_countries=countries,
                                         publication_type=pub_type)
            if not lib.is_african_connected(record, africa):
                print("  Out of scope: no African sample origin or African-affiliated lead author. Exclude it with R4.")
                continue
            minted = lib.mint_id("record", note=c.get("doi") or c.get("pmid") or "")
            assert minted == rid, f"ledger moved underneath triage ({minted} != {rid}); rerun"
            lib.dump_record(record, lib.STUDIES_DIR / f"{rid}.yaml")
            st.set(c["key"], state="included", record_id=rid)
            st.commit()
            print(f"  Saved {rid}.yaml")
            decisions += 1
    st.close()
    print(f"\n{decisions} decisions recorded. Next: python scripts/validate.py && python scripts/build.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
