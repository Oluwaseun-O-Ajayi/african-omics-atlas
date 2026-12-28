#!/usr/bin/env python3
"""African Omics Atlas candidate pipeline: harvest -> enrich -> score -> triage sheets -> records.

Run from the repository root, inside the project's Python environment.

    python scripts/run_pipeline.py check                       # connectivity and settings
    python scripts/run_pipeline.py harvest --from 1900 --to 2026
    python scripts/run_pipeline.py enrich                      # open-access full-text suggestions
    python scripts/run_pipeline.py score                       # rank, auto-exclude flagged reviews
    python scripts/run_pipeline.py export --size 200 --region "Western Africa"
    python scripts/run_pipeline.py import candidates/sheets/triage-....csv --curator your-handle
    python scripts/run_pipeline.py status
    python scripts/run_pipeline.py auto                        # link registrations, auto-index sure cases
    python scripts/run_pipeline.py all --from 1900 --to 2026   # harvest + enrich + score + export

Every step is resumable. A finished (source, query, year-slice) is recorded and skipped next
time; HTTP responses are cached in .cache/. Use --refresh to re-query (for weekly updates the
runner refreshes only the current and previous year).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402
import harvest_openalex as oa  # noqa: E402
from pipeline import enrich as E  # noqa: E402
from pipeline import sources as S  # noqa: E402
from pipeline import triage_sheets as TS  # noqa: E402
from pipeline.http import Client, check_connectivity  # noqa: E402
from pipeline.store import Store  # noqa: E402

ALL_SOURCES = ("openalex", "europepmc", "pubmed", "datacite", "repositories", "metabolomics_workbench",
               "proteomexchange", "ena")


def log(msg: str):
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def open_store() -> Store:
    st = Store()
    st.seed_known(lib.load_records(), TS.EXCLUDED)
    return st


def cmd_check(a) -> int:
    log(f"Python {sys.version.split()[0]}; repository {lib.ROOT}")
    for k in ("OPENALEX_API_KEY", "OPENALEX_MAILTO", "NCBI_API_KEY", "AOA_CURATOR"):
        log(f"  {k:18s} {'set' if os.environ.get(k) else 'NOT SET'}")
    status = check_connectivity()
    ok = True
    for host, code in status.items():
        log(f"  {host:32s} {code}")
        ok &= code == 200
    if not ok:
        log("Some sources are unreachable from this machine. On a cluster, run on a node with internet "
            "access (see docs/harvesting.md); otherwise check your network or VPN.")
    return 0 if ok else 2


def cmd_harvest(a) -> int:
    ctx = oa.build_context()
    countries = [c for c in ctx["countries"] if not a.countries or c["iso3"] in a.countries]
    slices = S.year_slices(a.year_from, a.year_to)
    client = Client(cache=not a.no_cache, max_age_days=a.cache_days)
    st = open_store()
    if a.refresh:
        for s in a.sources:
            st.forget_runs(s)
    total_new = 0
    t0 = time.time()
    budget = getattr(a, "max_minutes", None)
    out_of_time = False
    for source in a.sources:
        if out_of_time:
            break
        if source == "openalex":
            gens = [S.openalex(client, ctx, slices, countries, "affiliation"),
                    S.openalex(client, ctx, slices, countries, "sample_origin")]
        elif source == "europepmc":
            gens = [S.europepmc(client, ctx, slices, countries)]
        elif source == "pubmed":
            gens = [S.pubmed(client, ctx, slices, countries)]
        elif source == "repositories":
            gens = [S.repositories(client, ctx, countries)]
        elif source == "datacite":
            gens = [S.datacite(client, ctx, countries)]
        elif source == "metabolomics_workbench":
            gens = [S.metabolomics_workbench(client, ctx, countries)]
        elif source == "proteomexchange":
            gens = [S.proteomexchange(client, ctx, countries)]
        elif source == "ena":
            gens = [S.ena(client, ctx, slices, countries)]
        else:
            log(f"unknown source {source}")
            return 1
        S.skip_finished(lambda q, sl, _src=source: st.run_done(_src, q, sl))
        skipped = st.db.execute("SELECT COUNT(*) FROM runs WHERE source=?", (source,)).fetchone()[0]
        if skipped:
            log(f"  {source}: {skipped} searches already finished; continuing with the rest.")
        for gen in gens:
            while True:
                try:
                    qlabel, slabel, cands = next(gen)
                except StopIteration:
                    break
                except Exception as exc:  # a failing query must not stop a multi-hour run
                    log(f"  {source}: stopped ({exc}). Finished queries are saved; the next run continues from here.")
                    break
                if st.run_done(source, qlabel, slabel):
                    continue
                new = sum(1 for c in cands if st.upsert(c, source, qlabel)[1])
                st.mark_run(source, qlabel, slabel, len(cands))
                total_new += new
                log(f"  {source:12s} {qlabel:22s} {slabel:9s} {len(cands):6d} hits {new:5d} new")
                if budget and (time.time() - t0) / 60 >= budget:
                    log(f"Time budget of {budget:g} min reached. Finished searches are saved; the next run continues from here.")
                    out_of_time = True
                    break
            if out_of_time:
                break
    S.skip_finished(None)
    st.commit()
    log(f"Harvest done in {(time.time() - t0) / 60:.1f} min: {total_new} new candidates. "
        f"HTTP: {client.stats['network']} network, {client.stats['cache']} cached. Store: {st.counts()}")
    st.close()
    return 0


def cmd_enrich(a) -> int:
    ctx = oa.build_context()
    st = open_store()
    n = E.enrich(st, Client(timeout=30, attempts=3), ctx, limit=a.limit, refresh=a.refresh,
                 max_minutes=a.max_minutes)
    log(f"Enriched {n} open-access candidates.")
    st.close()
    return 0


def cmd_score(a) -> int:
    st = open_store()
    log(f"Scoring: {TS.rescore_and_autoexclude(st)}")
    st.close()
    return 0


def cmd_export(a) -> int:
    st = open_store()
    paths = TS.export(st, size=a.size, min_score=a.min_score, curator=a.curator or "", region=a.region,
                      snippets=not a.no_snippets, undecided=getattr(a, "undecided", False), max_score=getattr(a, "max_score", None))
    for p in paths:
        log(f"  wrote {p.relative_to(lib.ROOT)}")
    log(f"{len(paths)} sheet(s). Fill 'decision' (include/exclude/skip) and the editable columns, then run import.")
    st.close()
    return 0


def cmd_import(a) -> int:
    curator = a.curator or os.environ.get("AOA_CURATOR")
    if not curator:
        log("Set --curator or AOA_CURATOR.")
        return 1
    st = open_store()
    res = TS.import_sheet(st, Path(a.sheet), curator)
    log(f"Included {len(res['included'])} ({', '.join(res['included'][:5])}{'…' if len(res['included']) > 5 else ''}), "
        f"excluded {res['excluded']}, still pending {res['pending']}.")
    for e in res["errors"]:
        log(f"  ! {e}")
    st.close()
    log("Next: python scripts/validate.py && python scripts/build.py")
    return 1 if res["errors"] else 0


def cmd_auto(a) -> int:
    st = open_store()
    linked = TS.link_registrations(Client())
    log(f"Linked {len(linked)} registered studies to their published articles: {', '.join(linked) or 'none'}")
    made = TS.auto_include(st, min_score=a.min_score, limit=a.limit)
    log(f"Auto-indexed {len(made)} high-confidence studies: {', '.join(made[:10]) or 'none'}{'…' if len(made) > 10 else ''}")
    st.close()
    return 0


def cmd_ror(a) -> int:
    from pipeline import ror
    from pipeline.http import BudgetExhausted
    try:
        res = ror.resolve(lib.load_records(), max_lookups=a.max)
    except BudgetExhausted as exc:
        log(str(exc))
        return 0
    log(f"ROR: looked up {res['looked_up']} names, matched {res['matched']}; {res['pending']} left for the next run.")
    return 0


def cmd_retractions(a) -> int:
    from pipeline import retractions
    from pipeline.http import BudgetExhausted
    try:
        res = retractions.check(Client(max_age_days=7))
    except BudgetExhausted as exc:
        log(str(exc))
        return 0
    found = res["retracted"]
    log(f"Retractions: checked {res['checked']} articles; newly flagged {len(found)}{': ' + ', '.join(found) if found else ''}.")
    for rid, ids in res.get("review", {}).items():
        log(f"  For a curator: {', '.join(ids)} share an author and title words with retracted {rid}; check whether they report the same work.")
    return 0


def cmd_funders(a) -> int:
    from pipeline import funders
    from pipeline.http import BudgetExhausted
    try:
        res = funders.fill(Client(max_age_days=30))
    except BudgetExhausted as exc:
        log(str(exc))
        return 0
    log(f"Funders: checked {res['checked']} articles; filled {len(res['filled'])} with funders and countries, "
        f"{len(res['names_only'])} with funder names only (a funder country is missing).")
    return 0


def cmd_facilities(a) -> int:
    from pipeline import facility_text
    from pipeline.http import BudgetExhausted
    try:
        res = facility_text.fill(Client(max_age_days=90, timeout=30, attempts=3), facility_text.read_only_store(), max_records=a.max,
                                 redo=a.redo)
    except BudgetExhausted as exc:
        log(str(exc))
        return 0
    if res["cleared"]:
        log(f"Cleared machine-read facility names from {len(res['cleared'])} records to read them again.")
    log(f"Facilities: {res['candidates']} records name no facility; read the Methods of {res['checked']} with open full text; "
        f"named a facility in {len(res['filled'])}.")
    return 0


def cmd_link(a) -> int:
    from pipeline import link_datasets as LD
    from pipeline.http import BudgetExhausted
    st = open_store()
    try:
        # Short timeout and few retries: a slow answer is skipped and tried again on the next run.
        res = LD.link(st, Client(max_age_days=30, timeout=30, attempts=3), oa.build_context(), max_lookups=a.max)
    except BudgetExhausted as exc:
        log(str(exc))
        return 0
    log(f"Datasets: checked {res['checked']}, linked to their article {res['linked']}, "
        f"several possible articles {res['ambiguous']}, no citing article yet {res['no_article']}, "
        f"no answer from Europe PMC {res['failed']} (tried again next run).")
    return 0


def cmd_status(a) -> int:
    st = open_store()
    counts = st.counts()
    runs = st.db.execute("SELECT source, COUNT(*) n, MAX(completed) last FROM runs GROUP BY source").fetchall()
    bands = st.db.execute("SELECT CASE WHEN score >= 70 THEN '70+' WHEN score >= 50 THEN '50-69' WHEN score >= 30 THEN '30-49' "
                          "ELSE 'under 30' END band, COUNT(*) n FROM candidates WHERE state IN ('new', 'sheet') GROUP BY band").fetchall()
    print(json.dumps({"candidates": counts, "undecided_by_score": {b["band"]: b["n"] for b in bands},
                      "runs": {r["source"]: {"queries": r["n"], "last": r["last"]} for r in runs},
                      "records": len(lib.record_paths()), "ledger_ids": len(lib.read_ledger())}, indent=2))
    st.close()
    return 0


def cmd_sources(a) -> int:
    """List web hosts named in data availability statements that the Atlas does not search yet."""
    from pipeline import source_watch
    st = open_store()
    rows = source_watch.report(st, lib.load_json(lib.VOCAB_DIR / "repositories.json")["repositories"],
                               lib.ROOT / "candidates" / "new_sources.csv", a.min_count)
    st.close()
    if rows:
        log("Data sources seen in articles but not yet searched (host, studies):")
        for h, n in rows:
            log(f"  {h:40s} {n}")
    else:
        log("No new data sources seen.")
    return 0


def cmd_all(a) -> int:
    for fn in (cmd_harvest, cmd_enrich, cmd_score, cmd_export):
        rc = fn(a)
        if rc:
            return rc
    return 0


def main(argv=None) -> int:
    this_year = dt.date.today().year
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def harvest_args(p):
        p.add_argument("--from", dest="year_from", type=int, default=1900)
        p.add_argument("--to", dest="year_to", type=int, default=this_year)
        p.add_argument("--sources", type=lambda s: s.split(","), default=list(ALL_SOURCES))
        p.add_argument("--countries", nargs="*", help="ISO3 codes (default: all 55)")
        p.add_argument("--refresh", action="store_true", help="re-run queries already completed")
        p.add_argument("--no-cache", action="store_true")
        p.add_argument("--cache-days", type=float, default=None, help="treat cached pages older than this as stale")
        p.add_argument("--max-minutes", type=float, default=None,
                       help="stop cleanly after this many minutes; finished searches are saved and the next run continues")

    def export_args(p):
        p.add_argument("--size", type=int, default=200)
        p.add_argument("--min-score", type=float, default=0)
        p.add_argument("--curator")
        p.add_argument("--no-snippets", action="store_true", help="leave article excerpts out of sheets")
        p.add_argument("--region", choices=["Northern Africa", "Western Africa", "Middle Africa", "Eastern Africa", "Southern Africa"])
        p.add_argument("--undecided", action="store_true", help="re-sheet every undecided candidate, highest score first, across all harvests")
        p.add_argument("--max-score", type=float, help="only candidates scoring below this")

    sub.add_parser("check").set_defaults(fn=cmd_check)
    p = sub.add_parser("harvest"); harvest_args(p); p.set_defaults(fn=cmd_harvest)
    p = sub.add_parser("sources", help="report data sources seen in articles but not yet searched")
    p.add_argument("--min-count", type=int, default=2); p.set_defaults(fn=cmd_sources)
    p = sub.add_parser("enrich"); p.add_argument("--limit", type=int); p.add_argument("--refresh", action="store_true")
    p.add_argument("--max-minutes", type=float, help="stop cleanly after this many minutes; the next run continues")
    p.set_defaults(fn=cmd_enrich)
    sub.add_parser("score").set_defaults(fn=cmd_score)
    p = sub.add_parser("export"); export_args(p); p.set_defaults(fn=cmd_export)
    p = sub.add_parser("import"); p.add_argument("sheet"); p.add_argument("--curator"); p.set_defaults(fn=cmd_import)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    p = sub.add_parser("link", help="tie harvested datasets to the articles that cite them")
    p.add_argument("--max", type=int, default=2000, help="most datasets to check in this run")
    p.set_defaults(fn=cmd_link)
    p = sub.add_parser("retractions", help="flag records whose article has been retracted (OpenAlex)")
    p.set_defaults(fn=cmd_retractions)
    p = sub.add_parser("facilities", help="name measurement facilities of indexed records from the Methods (Europe PMC full text)")
    p.add_argument("--max", type=int, default=300, help="most articles to read in this run")
    p.add_argument("--redo", action="store_true", help="clear names read by machine earlier and read them again")
    p.set_defaults(fn=cmd_facilities)
    p = sub.add_parser("funders", help="fill funders of unreviewed records from publisher funding metadata (OpenAlex)")
    p.set_defaults(fn=cmd_funders)
    p = sub.add_parser("ror", help="link institution, facility and funder names to ROR identifiers")
    p.add_argument("--max", type=int, default=500, help="most lookups in this run")
    p.set_defaults(fn=cmd_ror)
    p = sub.add_parser("auto", help="link registered studies to DOIs and auto-index high-confidence candidates")
    p.add_argument("--min-score", type=float, default=70)
    p.add_argument("--limit", type=int)
    p.set_defaults(fn=cmd_auto)
    p = sub.add_parser("all"); harvest_args(p); export_args(p); p.add_argument("--limit", type=int)
    p.set_defaults(fn=cmd_all)
    a = ap.parse_args(argv)
    if a.cmd == "all":
        a.refresh = getattr(a, "refresh", False)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
