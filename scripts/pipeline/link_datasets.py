"""Tie harvested datasets to the articles that cite them.

A dataset found in ProteomeXchange, ENA/SRA, MetaboLights or another repository says where the
samples came from and where the data are held, and ENA often says where the sequencing was done,
but it names no authors and is not itself a study record. This step searches Europe PMC (abstracts
and open full text) for the dataset's accession. When exactly one article cites it:

- the article becomes (or joins) a candidate, with its authors and affiliations from Europe PMC;
- the article candidate carries the dataset: repository, accession and any sequencing countries,
  which the auto-indexer turns into the record's data deposits and measurement location (marked
  as inferred until a curator confirms them);
- the dataset candidate is marked 'linked', so nobody triages it twice.

When several different articles cite the accession, nothing is linked automatically; the
possible articles are listed on the dataset candidate for a person to choose. Accessions with no
citing article are checked again after RECHECK_DAYS, since articles appear after their data.

Run (Terminal or PowerShell, repository folder):
    python scripts/run_pipeline.py link            # up to 2,000 datasets per run
    python scripts/run_pipeline.py link --max 300
"""
from __future__ import annotations

import datetime as dt
import re

from pipeline import sources as S
from pipeline.http import HttpError

RECHECK_DAYS = 180
# Accession prefix -> repository name as listed in schema/vocab/repositories.json
PREFIXES = [
    (r"^PRJNA|^SRP|^SRS|^SRX|^SRR", "SRA"), (r"^PRJEB|^ERP|^ERS|^ERX|^ERR", "ENA"), (r"^PRJDB|^DRP|^DRS|^DRR", "DDBJ"),
    (r"^MTBLS", "MetaboLights"), (r"^ST\d{6}$", "Metabolomics Workbench"), (r"^MSV\d", "MassIVE"), (r"^JPST", "jPOST"),
    (r"^IPX", "iProX"), (r"^GPST", "GlycoPOST"), (r"^PASS\d", "PeptideAtlas"), (r"^GSE\d", "GEO"), (r"^E-[A-Z]{4}-\d", "ArrayExpress"),
]
PX_REPOSITORIES = {"PRIDE": "PRIDE", "MassIVE": "MassIVE", "jPOST": "jPOST", "iProX": "iProX", "PeptideAtlas": "PeptideAtlas",
                   "Panorama": "Panorama Public", "Panorama Public": "Panorama Public"}


def repository_of(c: dict) -> str | None:
    """Repository of a dataset candidate, from its stored guess, its journal label or its accession prefix."""
    g = c.get("guesses") or {}
    if g.get("repository"):
        return g["repository"]
    acc = (c.get("accession") or "").strip()
    if acc.startswith("PXD"):
        label = (c.get("journal") or "").split(" (", 1)[0].strip()
        return PX_REPOSITORIES.get(label, "PRIDE" if label in ("", "ProteomeXchange") else None)
    for pat, repo in PREFIXES:
        if re.match(pat, acc):
            return repo
    return None


def article_hits(page: dict | None) -> list[dict]:
    """Peer-reviewed articles in a Europe PMC search result (preprints and reviews left out)."""
    out = []
    for r in ((page or {}).get("resultList") or {}).get("result") or []:
        ptypes = " ".join((r.get("pubTypeList") or {}).get("pubType") or []).lower()
        if r.get("source") == "PPR" or "review" in ptypes:
            continue
        out.append(r)
    return out


MAX_FAILS_IN_A_ROW = 10


def link(store, client, ctx: dict, max_lookups: int = 2000, today: dt.date | None = None,
         max_fails: int = MAX_FAILS_IN_A_ROW) -> dict:
    today = today or dt.date.today()
    counts = {"checked": 0, "linked": 0, "ambiguous": 0, "no_article": 0, "failed": 0, "stopped": False}
    fails_in_a_row = 0
    rows = store.rows("state IN ('new', 'sheet') AND accession IS NOT NULL AND flags LIKE '%dataset%'")
    for d in rows:
        if counts["checked"] >= max_lookups:
            break
        g = d.get("guesses") or {}
        last = g.get("link_checked")
        if last and (today - dt.date.fromisoformat(last)).days < RECHECK_DAYS:
            continue
        acc = d["accession"].strip()
        repo = repository_of(d)
        try:  # a short search first; the full record (authors, affiliations) only when there is one article
            hits = article_hits(client.get(S.EPMC, {"query": f'"{acc}"', "format": "json", "resultType": "lite", "pageSize": 25}))
            ids = {(h.get("doi") or h.get("pmid") or h.get("id") or "").lower() for h in hits} - {""}
            full = None
            if len(ids) == 1:
                h = hits[0]
                q = f'EXT_ID:{h["id"]} AND SRC:{h["source"]}' if h.get("id") and h.get("source") else f'"{acc}"'
                full = next(iter(article_hits(client.get(S.EPMC, {"query": q, "format": "json", "resultType": "core", "pageSize": 1}))), None)
        except HttpError as exc:  # not marked as checked, so the next run tries this dataset again
            counts["failed"] += 1
            fails_in_a_row += 1
            print(f"  {acc}: {exc}", flush=True)
            if fails_in_a_row >= max_fails:
                counts["stopped"] = True
                print(f"  Europe PMC failed {fails_in_a_row} times in a row; stopping. "
                      "Run link again later: finished datasets are kept.", flush=True)
                break
            continue
        fails_in_a_row = 0
        counts["checked"] += 1
        if counts["checked"] % 50 == 0:
            print(f"  {counts['checked']} datasets checked, {counts['linked']} linked so far", flush=True)
        g["link_checked"] = today.isoformat()
        if len(ids) == 1 and full:
            art = S.epmc_to_candidate(full, ctx, f"link:{acc}")
            ag = art.setdefault("guesses", {})
            ag["linked_datasets"] = [{"repository": repo, "accession": acc}] if repo else []
            # The dataset's own facts are kept apart: an article may cite a dataset it reused rather than produced,
            # so the dataset's countries and methods are never copied into the article's sample countries or methods.
            facts = {k: g[k] for k in ("omics_types", "platforms", "sequencing_countries", "sample_countries_mentioned") if g.get(k)}
            if facts:
                ag.setdefault("dataset_facts", {})[acc] = facts
            key, _ = store.upsert(art, "europepmc", f"link:{acc}")
            g["linked_to"] = key
            store.set(d["key"], state="linked", guesses=g)
            counts["linked"] += 1
        else:
            if len(ids) > 1:
                g["possible_articles"] = sorted(ids)[:10]
                counts["ambiguous"] += 1
            else:
                counts["no_article"] += 1
            store.set(d["key"], guesses=g)
        # Commit after every dataset: a write lock is held only for milliseconds, so other commands
        # (auto, facilities, the nightly harvest) never wait behind slow network lookups.
        store.commit()
    store.commit()
    return counts
