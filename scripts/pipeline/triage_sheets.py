"""Rank candidates and move them through spreadsheet-based triage.

Scoring never deletes anything. Only unambiguous non-research items (reviews, editorials,
errata flagged by the source) are auto-excluded, and those stay listed in
candidates/excluded.csv with reason R1-auto so a curator can reverse any of them.

Sheets are CSV files (UTF-8 with BOM, so Excel opens them correctly) that curators fill in
Excel, LibreOffice or Google Sheets. Importing a sheet mints AOA IDs for included studies.
"""
from __future__ import annotations

import csv
import re
import json
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atlas_lib as lib  # noqa: E402
from pipeline import terms as T  # noqa: E402

SHEETS_DIR = lib.ROOT / "candidates" / "sheets"
EXCLUDED = lib.CANDIDATES_DIR / "excluded.csv"
EXCLUDED_FIELDS = ["doi", "pmid", "openalex", "title", "year", "reason", "note", "curator", "date"]
AMBIGUOUS_CHECK = {"GIN", "SDN", "NER"}  # country names that are also common words in omics papers
REASONS = {"R1": "review, editorial or commentary", "R2": "no new omics measurements",
           "R3": "below omics scale", "R4": "no African connection", "R5": "preprint or duplicate",
           "R6": "other (explain in note)", "R7": "laboratory strain kept outside Africa"}

EDITABLE = ["decision", "reason", "omics_types", "platforms", "organism_group", "sample_countries",
            "publication_type", "curator_note"]
READONLY = ["key", "score", "title", "year", "journal", "link", "first_author", "first_country",
            "senior_author", "senior_country", "african_authors", "sources", "flags",
            "suggested_data", "suggested_funding", "suggested_measured", "suggested_methods", "evidence_snippets"]


def score(row: dict, africa: set[str]) -> float:
    g = row.get("guesses") or {}
    flags = set(row.get("flags") or [])
    title = (row.get("title") or "").lower()
    s = 0.0
    if any(t in title for t in ("proteom", "metabol", "lipidom", "glycom", "peptidom", "glycan")):
        s += 30
    elif g.get("omics_types"):
        s += 15
    if g.get("platforms"):
        s += 10
    if g.get("sample_countries_mentioned"):
        s += 20
    for role in ("first_author", "senior_author"):
        p = row.get(role) or {}
        if p.get("countries") and p["countries"][0] in africa:
            s += 10
    if any(q.startswith("methods:") for q in (row.get("queries") or [])):
        s += 10
    if len(row.get("sources") or []) > 1:
        s += 5
    if "possible_review" in flags:
        s -= 35
    if "review_type" in flags:
        s -= 60
    if "repository_or_preprint" in flags:
        s -= 15
    if "dataset" in flags:
        s += 5
    if g.get("linked_datasets"):  # the article cites a deposited dataset: confirmed omics data
        s += 10
    return round(max(0.0, min(100.0, s)), 1)


def rescore_and_autoexclude(store) -> dict:
    africa = lib.african_iso3()
    auto = 0
    rows = store.rows("state='new'")
    new_excl = []
    for r in rows:
        sc = score(r, africa)
        store.set(r["key"], score=sc)
        if "review_type" in (r.get("flags") or []):
            store.set(r["key"], state="auto_excluded", reason="R1-auto")
            new_excl.append(r)
            auto += 1
    store.commit()
    if new_excl:
        _append_excluded(new_excl, "R1-auto", "source classifies it as a review/editorial", "pipeline")
    return {"scored": len(rows), "auto_excluded": auto}


def _append_excluded(rows: list[dict], reason: str, note: str, curator: str):
    new = not EXCLUDED.exists()
    with open(EXCLUDED, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=EXCLUDED_FIELDS)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({"doi": r.get("doi") or "", "pmid": r.get("pmid") or "", "openalex": r.get("openalex") or "",
                        "title": r.get("title") or "", "year": r.get("year") or "", "reason": reason,
                        "note": note, "curator": curator, "date": dt.date.today().isoformat()})


def _person(p):
    p = p or {}
    return p.get("name", ""), ";".join(p.get("countries") or [])


def export(store, size: int = 200, min_score: float = 0, curator: str = "", region: str | None = None,
           snippets: bool = True, undecided: bool = False, max_score: float | None = None) -> list[Path]:
    """Write the next batches of 'new' candidates to sheets, highest score first.

    undecided=True also takes candidates already written to earlier sheets but not yet decided, and moves
    the earlier sheets to candidates/sheets/old/, so one fresh set is ordered by score across all harvests.
    snippets=False leaves out article excerpts (use it wherever sheets could become public).
    """
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    states = "state IN ('new', 'sheet')" if undecided else "state='new'"
    rows = store.rows(f"{states} AND (score IS NULL OR score >= ?)", (min_score,))
    if max_score is not None:
        rows = [r for r in rows if r.get("score") is None or r["score"] < max_score]
    rows.sort(key=lambda r: -(r.get("score") or 0))
    if undecided:
        old = SHEETS_DIR / "old"
        old.mkdir(exist_ok=True)
        for f in SHEETS_DIR.glob("triage-*.csv"):
            f.replace(old / f.name)
    if region:
        countries = {c["iso3"] for c in lib.load_countries() if c["m49_subregion"] == region}
        rows = [r for r in rows if set((r.get("guesses") or {}).get("sample_countries_mentioned") or []) & countries
                or ((r.get("first_author") or {}).get("countries") or [""])[0] in countries
                or ((r.get("senior_author") or {}).get("countries") or [""])[0] in countries]
    paths = []
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    for i in range(0, len(rows), size):
        batch = rows[i:i + size]
        path = SHEETS_DIR / f"triage-{stamp}-{i // size + 1:03d}{'-' + curator if curator else ''}.csv"
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=EDITABLE + READONLY)
            w.writeheader()
            for r in batch:
                g, e = r.get("guesses") or {}, r.get("enrichment") or {}
                fa, fc = _person(r.get("first_author"))
                sa, sc = _person(r.get("senior_author"))
                link = (f"https://doi.org/{r['doi']}" if r.get("doi") else
                        f"https://pubmed.ncbi.nlm.nih.gov/{r['pmid']}/" if r.get("pmid") else
                        f"https://www.ebi.ac.uk/ebisearch/search?query={r.get('accession')}" if r.get("accession") else "")
                ev = []
                if e.get("data_snippet"):
                    ev.append("DATA: " + e["data_snippet"])
                if e.get("funding_snippet"):
                    ev.append("FUNDING: " + e["funding_snippet"])
                ev += ["MEASURED: " + s for s in e.get("measured_snippets") or []]
                w.writerow({
                    "decision": "", "reason": "",
                    "omics_types": ";".join(g.get("omics_types") or []),
                    "platforms": ";".join(g.get("platforms") or []),
                    "organism_group": g.get("organism_group") or "",
                    "sample_countries": ";".join(g.get("sample_countries_mentioned") or []),
                    "publication_type": "dataset" if "dataset" in (r.get("flags") or []) else "research_article",
                    "curator_note": "",
                    "key": r["key"], "score": r.get("score"), "title": _safe(r.get("title")), "year": r.get("year"),
                    "journal": _safe(r.get("journal")), "link": link,
                    "first_author": _safe(fa), "first_country": fc, "senior_author": _safe(sa), "senior_country": sc,
                    "african_authors": r.get("african_authors"),
                    "sources": ";".join(r.get("sources") or []), "flags": ";".join(r.get("flags") or []),
                    "suggested_data": f"{e.get('data_status') or ''} " + ";".join(f"{d['repository']}:{d['accession']}" for d in e.get("deposits") or []),
                    "suggested_funding": ";".join(e.get("funding_countries") or []) + (" | " + "; ".join(e.get("funders") or []) if e.get("funders") else ""),
                    "suggested_measured": ";".join(e.get("measured_countries") or []),
                    "suggested_methods": _safe(methods_summary(e.get("assays") or g.get("assays") or [])),
                    "evidence_snippets": _safe(" || ".join(ev))[:2000] if snippets else "",
                })
        for r in batch:
            store.set(r["key"], state="sheet", sheet=path.name)
        paths.append(path)
    store.commit()
    return paths


def _safe(v):
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@") else v


def _split(v: str) -> list[str]:
    return [x.strip() for x in (v or "").replace(",", ";").split(";") if x.strip()]


def import_sheet(store, path: Path, curator: str) -> dict:
    """Apply decisions from a filled sheet. Rows with an empty decision stay in triage."""
    sys.path.insert(0, str(lib.ROOT / "scripts"))
    from triage import candidate_to_record
    terms = lib.load_terms()
    africa = lib.african_iso3()
    result = {"included": [], "excluded": 0, "pending": 0, "errors": []}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    excl = []
    recorded = _repo_decisions()
    for i, row in enumerate(rows, 2):
        decision = (row.get("decision") or "").strip().lower()
        cand = next(iter(store.rows("key=?", (row["key"],))), None)
        if cand is None:
            result["errors"].append(f"line {i}: unknown key {row['key']}")
            continue
        if cand["state"] in ("included", "excluded", "known", "auto_excluded") and not _decision_lost(cand, recorded):
            result.setdefault("already_decided", 0)
            result["already_decided"] += 1
            continue
        if decision in ("", "skip", "s"):
            result["pending"] += 1
            continue
        if decision in ("exclude", "e", "x"):
            reason = (row.get("reason") or "").strip().upper()
            if reason not in REASONS:
                result["errors"].append(f"line {i}: exclusion needs a reason code {sorted(REASONS)}")
                continue
            store.set(cand["key"], state="excluded", reason=reason)
            cand["_note"] = row.get("curator_note", "")
            excl.append((cand, reason))
            result["excluded"] += 1
            continue
        if decision not in ("include", "i", "y", "yes"):
            result["errors"].append(f"line {i}: decision must be include, exclude or skip")
            continue
        omics, platforms = _split(row.get("omics_types")), _split(row.get("platforms"))
        org, countries = (row.get("organism_group") or "").strip(), [c.upper() for c in _split(row.get("sample_countries"))]
        ptype = (row.get("publication_type") or "research_article").strip()
        bad = ([o for o in omics if o not in terms["omics_types"]] + [p for p in platforms if p not in terms["platforms"]]
               + ([org] if org not in terms["organism_groups"] else []) + ([ptype] if ptype not in terms["publication_type"] else []))
        if not omics or not platforms or bad:
            result["errors"].append(f"line {i}: fix omics_types/platforms/organism_group/publication_type {bad or ''}")
            continue
        c = {**cand, "first_author": cand.get("first_author") or {"name": "Unknown", "countries": []},
             "senior_author": cand.get("senior_author") or {"name": "Unknown", "countries": []},
             "corresponding_authors": cand.get("corresponding") or [], "authors_with_african_affiliation": cand.get("african_authors")}
        rid = lib.next_id({p.stem for p in lib.record_paths()})
        record = candidate_to_record(c, rid, curator, omics_types=omics, platforms=platforms, organism_group=org,
                                     sample_countries=countries, publication_type=ptype)
        assays = inferred_assays(cand, omics, platforms)
        if assays:
            record["assays"] = assays
        if cand.get("accession") and ptype == "dataset":
            record["identifiers"]["accession"] = cand["accession"]
        if not record.get("year"):
            result["errors"].append(f"line {i}: no publication year; add it after import or skip this row")
            continue
        if record["authorship"]["first_author"]["name"] == "Unknown":
            record["authorship"]["evidence"] = "not_reviewed"
        src = [s for s in (cand.get("sources") or []) if s != "atlas"]
        record["provenance"]["source"] = {"openalex": "openalex_harvest", "europepmc": "europepmc_harvest",
                                          "pubmed": "pubmed_harvest", "repositories": "repository_harvest"}.get(src[0] if src else "", "manual")
        if row.get("curator_note"):
            record["provenance"]["note"] += " " + row["curator_note"][:300]
        if not lib.is_african_connected(record, africa):
            result["errors"].append(f"line {i}: out of scope (no African sample origin or lead author); exclude with R4")
            continue
        minted = lib.mint_id("record", note=cand.get("doi") or cand.get("pmid") or cand.get("accession") or "")
        if minted != rid:
            raise RuntimeError(f"ID ledger changed during import ({minted} != {rid}); re-run the import")
        lib.dump_record(record, lib.STUDIES_DIR / f"{rid}.yaml")
        store.set(cand["key"], state="included", record_id=rid)
        result["included"].append(rid)
    for cand, reason in excl:
        _append_excluded([cand], reason, cand.get("_note", ""), curator)
    store.commit()
    return result


def _ids(c: dict) -> set:
    return {f"{k}:{str(v).lower()}" for k, v in (("doi", c.get("doi")), ("pmid", c.get("pmid")), ("openalex", c.get("openalex"))) if v}


def _repo_decisions() -> dict:
    """Identifiers of studies held as records and of exclusions logged in candidates/excluded.csv."""
    inc = set()
    for p in lib.record_paths():
        inc |= _ids(lib.load_record(p).get("identifiers") or {})
    exc = set()
    if EXCLUDED.exists():
        with open(EXCLUDED, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                exc |= _ids(r)
    return {"included": inc, "excluded": exc}


def _decision_lost(cand: dict, recorded: dict) -> bool:
    """True when the store holds a decision that never reached the repository (for example a run whose commit
    did not land), so the sheet row is applied again instead of being counted as already decided."""
    kind = {"included": "included", "known": "included", "excluded": "excluded", "auto_excluded": "excluded"}.get(cand["state"])
    return bool(kind) and not (_ids(cand) & recorded[kind])


def methods_summary(assays: list[dict]) -> str:
    """One line per assay for the triage sheet, for example 'metabolomics LC-MS: Q Exactive HF; esi; both_separate'."""
    out = []
    for a in assays:
        bits = [a.get("instrument_model"), ",".join(a.get("ionization") or []), a.get("polarity"),
                ",".join(a.get("acquisition") or []), ",".join(a.get("quantification") or []),
                f"{a['nmr_field_mhz']} MHz" if a.get("nmr_field_mhz") else None, ",".join(a.get("software") or [])]
        out.append(f"{a['omics_type']} {a['platform']}: " + "; ".join(b for b in bits if b))
    return " | ".join(out)[:500]


def inferred_assays(c: dict, omics: list[str], platforms: list[str]) -> list[dict]:
    """Method details mined from the open-access Methods section (preferred) or title and abstract,
    restricted to the record's omics types and platforms. Evidence is 'inferred'."""
    enr = c.get("enrichment") or {}
    if isinstance(enr, str):
        try:
            enr = json.loads(enr)
        except ValueError:
            enr = {}
    src = enr.get("assays") or (c.get("guesses") or {}).get("assays") or []
    return [a for a in src if a.get("omics_type") in omics and a.get("platform") in platforms]


PROTOCOL_TITLE = re.compile(r"\b(?:study|trial|review|research) protocol\b|[:\u2013-]\s*(?:a |the )?protocol\s*$|^protocol for\b", re.I)
SPECTRA_ONLY = {"vibrational_spectroscopy"}
# Words that mark a study at omics scale. "Metabolic" or "metabolism" alone does not: those titles are often
# physiology, or a targeted panel of a few metabolites, and go to a curator instead.
OMICS_TITLE = re.compile(r"proteom|metabolom|lipidom|glycom|peptidom|metallom|ionom|"
                         r"metabolite profil|metabolic profil|metabolite fingerprint|metabolic fingerprint|"
                         r"metabolite signature|metabolic signature", re.I)
# Natural-product chemistry (isolating a handful of compounds from one organism) and computer-only studies
# are not omics data, so they never enter without a person reading them.
NOT_OMICS_TITLE = re.compile(r"^\s*in[ -]silico\b|\bisolation\b[^.]{0,40}\b(?:characteri[sz]ation|identification|screening)\b|"
                             r"\bsecondary metabolites? (?:from|of|produced)\b|\bcompounds? (?:isolated|from)\b|"
                             r"\b(?:new|novel) (?:\w+ ){0,2}(?:compounds?|metabolites?) from\b", re.I)
MOLECULAR_OMICS = {"proteomics", "metabolomics", "lipidomics", "glycomics", "glycoproteomics", "peptidomics", "metallomics"}


# Conference abstracts, protocols and case reports are outside scope (curation guide). Abstract supplements
# are recognised by their DOI pattern, the others by the title; all go to a curator instead.
ABSTRACT_DOI = re.compile(r"10\.1055/s-\d{4}-\d+|10\.1093/[a-z]+/[a-z]+\d+\.\d+|10\.1002/alz\d+_\d+|"
                          r"10\.1136/bmjgh-\d{4}-[a-z]+\.\d+", re.I)
NOT_STUDY_TITLE = re.compile(r"\bprotocol\b|\bcase report\b|\babstracts?\b|^\s*(?:PO|OP|P)\s?\d+\b|\bZooMS\b|"
                             r"\bMALDI-TOF\b[^.]{0,60}\bidentif", re.I)


def auto_include(store, min_score: float = 70, limit: int | None = None) -> list[str]:
    """Index high-confidence candidates without a person, so the Atlas grows on its own.

    A candidate qualifies only if ALL hold: score >= min_score; an omics term in the title;
    DOI and year present; not flagged as review, preprint or dataset; platform and organism
    suggested; and an African connection from structured data (first or last author's primary
    affiliation, or an African country named in title/abstract). Records are tagged
    'auto-indexed' so anyone can filter them and curators can verify or withdraw them.
    """
    sys.path.insert(0, str(lib.ROOT / "scripts"))
    from triage import candidate_to_record
    import harvest_openalex as oa
    africa = lib.african_iso3()
    terms = lib.load_terms()
    ctx_countries = lib.load_countries()
    known_repos = {r["key"] for r in lib.load_json(lib.ROOT / "schema" / "vocab" / "repositories.json")["repositories"]}
    made = []
    # 'sheet' candidates are still undecided: a sheet exported earlier must not keep a sure case from being indexed.
    # Importing that sheet later skips the row, because the candidate is then already included.
    for c in store.rows("state IN ('new', 'sheet') AND score >= ?", (min_score,)):
        if limit is not None and len(made) >= limit:
            break
        g, flags = c.get("guesses") or {}, set(c.get("flags") or [])
        title = (c.get("title") or "").lower()
        if flags & {"possible_review", "review_type", "repository_or_preprint", "dataset", "no_abstract"}:
            continue
        if (not OMICS_TITLE.search(title) or NOT_OMICS_TITLE.search(c.get("title") or "")
                or NOT_STUDY_TITLE.search(c.get("title") or "") or ABSTRACT_DOI.search(c.get("doi") or "")):
            continue
        if not (c.get("doi") and c.get("year") and c.get("first_author") and c.get("senior_author")):
            continue
        if PROTOCOL_TITLE.search(c.get("title") or ""):  # a protocol reports no data yet
            continue
        omics = [o for o in g.get("omics_types") or [] if o in terms["omics_types"]]
        # Sequencing-based omics are indexed automatically only when the article is confirmed to cite a deposited
        # dataset; otherwise they enter by deposit or curator addition (README, curation guide section 1).
        if not (g.get("linked_datasets")):
            omics = [o for o in omics if o in MOLECULAR_OMICS]
        if not omics:  # guesses are stored at harvest time; re-read the title with the current patterns
            omics = [k for k, pat in oa.OMICS_PATTERNS.items() if k in MOLECULAR_OMICS and re.search(pat, c.get("title") or "", re.I)]
        platforms = [p for p in g.get("platforms") or [] if p in terms["platforms"]]
        organism = g.get("organism_group")
        if organism not in terms["organism_groups"]:  # re-read the title with the current patterns
            hits = {k: len(re.findall(pat, c.get("title") or "", re.I)) for k, pat in oa.ORGANISM_PATTERNS.items()}
            organism = max(hits, key=hits.get) if any(hits.values()) else None
        if not omics or not platforms or organism not in terms["organism_groups"]:
            continue
        # Infrared and Raman spectra give a fingerprint without naming analytes, so whether a study is at omics
        # scale (untargeted, or at least 20 analytes) needs a person to read the methods.
        if set(platforms) <= SPECTRA_ONLY:
            continue
        cand = {**c, "corresponding_authors": c.get("corresponding") or [],
                "authors_with_african_affiliation": c.get("african_authors")}
        rid = lib.next_id({p.stem for p in lib.record_paths()})
        # Country names stored at harvest time are re-read from the title with the current patterns, so a study of
        # guinea pigs, or one using Sudan stains, is never indexed as Guinean or Sudanese without a person checking.
        mentioned = [x for x in g.get("sample_countries_mentioned") or [] if x in africa]
        queries = [str(q) for q in c.get("queries") or []]
        link_only = bool(queries) and all(q.startswith("link:") for q in queries)
        if link_only:  # found only through a cited dataset: countries come from the article's title, not the dataset
            mentioned = [x for x in T.mentioned_countries(c.get("title") or "", ctx_countries) if x in africa]
        # A country adjective that is part of a species name (Egyptian rousette) is not a sample location.
        sp = T.species_name_countries(c.get("title") or "")
        if sp:
            named = set(T.mentioned_countries(c.get("title") or "", [k for k in ctx_countries if k["iso3"] in sp]))
            mentioned = [x for x in mentioned if x not in sp or x in named]
        if any(x in AMBIGUOUS_CHECK for x in mentioned):
            in_title = set(T.mentioned_countries(c.get("title") or "", [k for k in ctx_countries if k["iso3"] in AMBIGUOUS_CHECK]))
            mentioned = [x for x in mentioned if x not in AMBIGUOUS_CHECK or x in in_title]
        rec = candidate_to_record(cand, rid, "atlas-auto", omics_types=omics, platforms=platforms,
                                  organism_group=organism, sample_countries=mentioned)
        if not lib.is_african_connected(rec, africa):
            continue
        rec["tags"] = ["auto-indexed"]
        assays = inferred_assays(c, omics, platforms)
        if assays:
            rec["assays"] = assays
        rec["sample_origin"]["evidence"] = "inferred" if rec["sample_origin"]["countries"] else "not_reviewed"
        if rec["sample_origin"]["countries"]:
            rec["sample_origin"]["note"] = "Countries named in the title or abstract; not yet confirmed by a curator."
        linked = [x for x in (c.get("guesses") or {}).get("linked_datasets") or [] if x.get("repository") in known_repos]
        if linked:
            rec["data"] = {"status": "public_repository", "deposits": [{"repository": x["repository"], "accession": x["accession"]} for x in linked],
                           "evidence": "inferred",
                           "note": "Dataset linked automatically: the article cites this accession. Not yet confirmed by a curator."}
        seq = [] if link_only else [x for x in (c.get("guesses") or {}).get("sequencing_countries") or [] if len(x) == 3]
        if seq:
            rec["measurement"] = {"countries": seq, "evidence": "inferred",
                                  "note": "Sequencing location recorded by the submitter in ENA/SRA; not yet confirmed by a curator."}
        rec["provenance"]["source"] = {"openalex": "openalex_harvest", "europepmc": "europepmc_harvest",
                                       "pubmed": "pubmed_harvest"}.get(next((s for s in c.get("sources") or [] if s != "atlas"), ""), "openalex_harvest")
        rec["provenance"]["note"] = ("Indexed automatically from structured metadata (score "
                                     f"{c.get('score')}); omics type, platform and organism are machine suggestions.")
        if lib.mint_id("record", note=c.get("doi") or "") != rid:
            raise RuntimeError("ID ledger changed during auto-include; rerun")
        lib.dump_record(rec, lib.STUDIES_DIR / f"{rid}.yaml")
        store.set(c["key"], state="included", record_id=rid)
        made.append(rid)
    store.commit()
    return made


def link_registrations(client, ctx_unused=None) -> list[str]:
    """Publish 'registered' records automatically once OpenAlex shows the article.

    A match needs a near-identical title (similarity >= 0.95), a publication year no earlier
    than the registration, and the registered first or last author's surname among the authors.
    """
    import difflib
    import re as _re
    norm = lambda s: _re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()  # noqa: E731
    linked = []
    for path in lib.record_paths():
        rec = lib.load_record(path)
        if rec["status"] != "registered":
            continue
        page = client.get("https://api.openalex.org/works", {"search": rec["title"], "per-page": 5,
                                                             "select": "id,doi,ids,display_name,publication_year,authorships,primary_location"})
        for w in (page or {}).get("results") or []:
            if not w.get("doi") or difflib.SequenceMatcher(None, norm(w.get("display_name")), norm(rec["title"])).ratio() < 0.95:
                continue
            if (w.get("publication_year") or 0) < int(rec["registration"]["submitted"][:4]):
                continue
            names = " ".join((a.get("author") or {}).get("display_name") or "" for a in w.get("authorships") or []).lower()
            surnames = [p["name"].split()[-1].lower() for p in (rec["authorship"]["first_author"], rec["authorship"]["senior_author"])]
            if not any(s in names for s in surnames):
                continue
            rec["identifiers"]["doi"] = w["doi"].replace("https://doi.org/", "").lower()
            rec["identifiers"]["openalex"] = w["id"].rsplit("/", 1)[-1]
            pmid = ((w.get("ids") or {}).get("pmid") or "").rsplit("/", 1)[-1]
            if pmid:
                rec["identifiers"]["pmid"] = pmid
            rec["year"] = w["publication_year"]
            rec["journal"] = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or rec.get("journal", "")
            rec["status"] = "indexed"
            rec.setdefault("publication_type", "research_article")
            rec.setdefault("platforms", ["other"])
            rec.setdefault("measurement", {"countries": [], "evidence": "not_reviewed"})
            rec.setdefault("data", {"status": "not_reviewed", "evidence": "not_reviewed"})
            rec.setdefault("funding", {"countries": [], "evidence": "not_reviewed"})
            rec["provenance"]["note"] = (rec["provenance"].get("note", "") + f" Article linked automatically: {rec['identifiers']['doi']}.").strip()
            if not rec.get("journal"):
                rec.pop("journal", None)
            lib.dump_record(rec, path)
            linked.append(rec["id"])
            break
    return linked
