"""Harvesters. Each yields candidate dicts in one shared shape (see harvest_openalex.work_to_candidate).

Sources and what each adds:
  openalex     Structured institution countries for every author; broadest coverage of
               journals, including many African journals with DOIs.
  europepmc    Full-text section search: finds studies that name an African country only in
               their Methods (sample origin) and supplies grant agencies.
  pubmed       Affiliation strings and grant countries back to the 1990s; catches MEDLINE
               records without DOIs.
  repositories EBI Search over MetaboLights and PRIDE: datasets with African samples, including
               ones not yet linked to a paper (beta; field names are checked at run time).
  proteomexchange  ProteomeCentral (all ProteomeXchange members: PRIDE, MassIVE, jPOST, iProX,
               PeptideAtlas, Panorama Public): proteomics datasets naming an African country,
               with the linked article's DOI when the dataset has one.
  ena          European Nucleotide Archive, which mirrors NCBI SRA and DDBJ: sequencing studies with
               samples whose recorded collection country is African (genomics, transcriptomics,
               metagenomics), with platform and, where given, the sequencing location.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harvest_openalex as oa  # noqa: E402
from pipeline import terms as T  # noqa: E402
from pipeline import methods_mine as MM  # noqa: E402
from pipeline.http import HttpError  # noqa: E402


def year_slices(start: int, end: int) -> list[tuple[int, int]]:
    """Decades before 1990, five-year windows 1990-2009, single years from 2010 (densest years).

    Windows never cross 1990 or 2010, so the same year always falls in the same slice."""
    out, y = [], start
    while y <= end:
        if y < 1990:
            step, cap = 10, 1989
        elif y < 2010:
            step, cap = 5, 2009
        else:
            step, cap = 1, end
        hi = min(end, y + step - 1, cap)
        out.append((y, hi))
        y = hi + 1
    return out


def _guesses(text: str, ctx: dict) -> dict:
    g = oa.guess_fields(text, ctx["african_names"])
    g["sample_countries_mentioned"] = T.mentioned_countries(text, ctx["countries"])
    g["assays"] = MM.mine(text)
    return g


def _people_from_strings(authors: list[tuple[str, list[str]]], ctx: dict) -> list[dict]:
    """[(name, [affiliation strings])] -> person dicts, skipping group authors."""
    people = []
    for name, affs in authors:
        if T.is_consortium(name):
            continue
        countries = []
        for a in affs:
            code = oa.country_from_text(a, ctx["name_to_iso3"])
            if code and code not in countries:
                countries.append(code)
        p = {"name": name, "countries": countries}
        if affs:
            p["institution"] = affs[0].split(",")[0][:120]
        people.append(p)
    return people


def _finish(c: dict, people: list[dict], ctx: dict) -> dict:
    c["first_author"] = people[0] if people else None
    c["senior_author"] = people[-1] if people else None
    c["author_count"] = len(people)
    c["authors_with_african_affiliation"] = sum(1 for p in people if p["countries"] and p["countries"][0] in ctx["africa"])
    return c


# ------------------------------------------------------------------- OpenAlex
def openalex(client, ctx: dict, slices, countries, mode: str):
    """mode: 'affiliation' or 'sample_origin'. Yields (query_label, slice_label, candidates)."""
    import os
    api = "https://api.openalex.org/works"
    key, mailto = os.environ.get("OPENALEX_API_KEY"), os.environ.get("OPENALEX_MAILTO")
    for lo, hi in slices:
        slabel = f"{lo}-{hi}"
        omics = T.quoted_or(T.omics_terms_for(lo))
        dates = f"from_publication_date:{lo}-01-01,to_publication_date:{hi}-12-31"
        if mode == "affiliation":
            codes = [c["iso2"] for c in countries]
            queries = [(f"aff:{'|'.join(codes[i:i + 25])}",
                        {"filter": f"type:article,{dates},title_and_abstract.search:{omics},"
                                   f"authorships.institutions.country_code:{'|'.join(codes[i:i + 25])}"})
                       for i in range(0, len(codes), 25)]
        else:
            queries = [(f"origin:{c['iso3']}",
                        {"filter": f"type:article,{dates}",
                         "search": f"{omics} AND ({' OR '.join(chr(34) + n + chr(34) for n in T.country_names(c['iso3'], c['name']))})"})
                       for c in countries]
        for qlabel, params in queries:
            if _done(qlabel, slabel):
                continue
            cands, cursor = [], "*"
            while cursor:
                q = {**params, "select": oa.SELECT, "per-page": 200, "cursor": cursor}
                if key:
                    q["api_key"] = key
                if mailto:
                    q["mailto"] = mailto
                page = client.get(api, q)
                if not page:
                    break
                for w in page.get("results") or []:
                    c = oa.work_to_candidate(w, ctx, qlabel)
                    # group authors: move first/senior to the nearest named person
                    named = [a for a in (w.get("authorships") or []) if not T.is_consortium(((a.get("author") or {}).get("display_name")) or "")]
                    if named and len(named) != len(w.get("authorships") or []):
                        ppl = [oa.person_from_authorship(a, ctx["iso2_to_3"], ctx["name_to_iso3"]) for a in named]
                        c["first_author"], c["senior_author"] = ppl[0], ppl[-1]
                    text = (w.get("display_name") or "") + " " + oa.reconstruct_abstract(w.get("abstract_inverted_index"))
                    c["guesses"]["sample_countries_mentioned"] = T.mentioned_countries(text, ctx["countries"])
                    c["guesses"]["assays"] = MM.mine(text)
                    c["is_oa"] = int(bool(((w.get("primary_location") or {}).get("is_oa"))))
                    cands.append(c)
                cursor = (page.get("meta") or {}).get("next_cursor")
                if not page.get("results"):
                    break
            yield qlabel, slabel, cands


# ----------------------------------------------------------------- Europe PMC
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


def europepmc(client, ctx: dict, slices, countries):
    platforms = T.quoted_or(T.PLATFORM_TERMS)
    for lo, hi in slices:
        slabel = f"{lo}-{hi}"
        omics = T.quoted_or(T.omics_terms_for(lo))
        for c in countries:
            names = T.country_names(c["iso3"], c["name"])
            aff = " OR ".join(f'AFF:"{n}"' for n in names)
            meth = " OR ".join(f'METHODS:"{n}"' for n in names)
            queries = {
                f"aff:{c['iso3']}": f"({aff}) AND {omics} AND PUB_YEAR:[{lo} TO {hi}] AND NOT PUB_TYPE:review",
                f"methods:{c['iso3']}": f"({meth}) AND {omics} AND ({platforms}) AND PUB_YEAR:[{lo} TO {hi}] AND NOT PUB_TYPE:review",
            }
            for qlabel, query in queries.items():
                if _done(qlabel, slabel):
                    continue
                cands, cursor = [], "*"
                while True:
                    page = client.get(EPMC, {"query": query, "format": "json", "resultType": "core",
                                             "pageSize": 1000, "cursorMark": cursor})
                    if not page:
                        break
                    for r in (page.get("resultList") or {}).get("result") or []:
                        cands.append(epmc_to_candidate(r, ctx, qlabel))
                    nxt = page.get("nextCursorMark")
                    if not nxt or nxt == cursor or not (page.get("resultList") or {}).get("result"):
                        break
                    cursor = nxt
                yield qlabel, slabel, cands


def epmc_to_candidate(r: dict, ctx: dict, qlabel: str) -> dict:
    authors = []
    for a in ((r.get("authorList") or {}).get("author") or []):
        name = a.get("fullName") or a.get("collectiveName") or ""
        affs = [x.get("affiliation") for x in ((a.get("authorAffiliationDetailsList") or {}).get("authorAffiliation") or []) if x.get("affiliation")]
        if not affs and a.get("affiliation"):
            affs = [a["affiliation"]]
        authors.append((name, affs))
    people = _people_from_strings(authors, ctx)
    text = (r.get("title") or "") + " " + (r.get("abstractText") or "")
    ptypes = [p.lower() for p in ((r.get("pubTypeList") or {}).get("pubType") or [])]
    flags = []
    if any("review" in p for p in ptypes):
        flags.append("review_type")
    if r.get("source") == "PPR":
        flags.append("repository_or_preprint")
    grants = [g.get("agency") for g in ((r.get("grantsList") or {}).get("grant") or []) if g.get("agency")]
    c = {
        "doi": (r.get("doi") or "").lower() or None, "pmid": r.get("pmid"), "pmcid": r.get("pmcid"),
        "title": (r.get("title") or "").rstrip("."), "year": int(r["pubYear"]) if str(r.get("pubYear", "")).isdigit() else None,
        "journal": ((r.get("journalInfo") or {}).get("journal") or {}).get("title"),
        "pub_type": ";".join(ptypes)[:120], "is_oa": int(r.get("isOpenAccess") == "Y"),
        "corresponding_authors": [], "guesses": _guesses(text, ctx), "flags": flags,
    }
    if grants:
        c["guesses"]["grant_agencies"] = sorted(set(grants))
    return _finish(c, people, ctx)


# --------------------------------------------------------------------- PubMed
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def pubmed(client, ctx: dict, slices, countries):
    import os
    key = os.environ.get("NCBI_API_KEY")
    for lo, hi in slices:
        slabel = f"{lo}-{hi}"
        omics = " OR ".join(f'"{t}"[tiab]' for t in T.omics_terms_for(lo))
        for c in countries:
            names = T.country_names(c["iso3"], c["name"])
            place = " OR ".join(f'"{n}"[ad] OR "{n}"[tiab]' for n in names)
            if _done(f"pubmed:{c['iso3']}", slabel):
                continue
            term = f"({omics}) AND ({place}) NOT review[pt]"
            ids = _pubmed_ids(client, term, lo, hi, key)
            cands = []
            for i in range(0, len(ids), 200):
                q = {"db": "pubmed", "id": ",".join(ids[i:i + 200]), "retmode": "xml"}
                if key:
                    q["api_key"] = key
                xml = client.get(f"{EUTILS}/efetch.fcgi", q, kind="text")
                if xml:
                    cands.extend(pubmed_xml_to_candidates(xml, ctx, f"pubmed:{c['iso3']}"))
            yield f"pubmed:{c['iso3']}", slabel, cands


PUBMED_CAP = 9999  # ESearch returns at most this many IDs per query


def _pubmed_ids(client, term: str, lo: int, hi: int, key) -> list[str]:
    """All PMIDs for a date window. A window over the ESearch cap is split into halves (down to one
    month), so no result is silently dropped."""
    def search(mind: str, maxd: str):
        base = {"db": "pubmed", "term": term, "datetype": "pdat", "mindate": mind, "maxdate": maxd,
                "retmode": "json", "retmax": PUBMED_CAP}
        if key:
            base["api_key"] = key
        r = ((client.get(f"{EUTILS}/esearch.fcgi", base) or {}).get("esearchresult") or {})
        return int(r.get("count") or 0), r.get("idlist") or []

    out, seen = [], set()
    stack = [(lo * 12, hi * 12 + 11)]  # months since year 0
    while stack:
        a, b = stack.pop()
        mind, maxd = f"{a // 12}/{a % 12 + 1:02d}/01", f"{b // 12}/{b % 12 + 1:02d}/31"
        count, ids = search(mind, maxd)
        if count > len(ids) and b > a:
            mid = (a + b) // 2
            stack += [(mid + 1, b), (a, mid)]
            continue
        if count > len(ids):
            print(f"  warning: PubMed {mind} has {count} results; only {len(ids)} retrievable", flush=True)
        for i in ids:
            if i not in seen:
                seen.add(i)
                out.append(i)
    return out


def pubmed_xml_to_candidates(xml: str, ctx: dict, qlabel: str) -> list[dict]:
    out = []
    root = ET.fromstring(xml)
    for art in root.iter("PubmedArticle"):
        mc = art.find("MedlineCitation")
        a = mc.find("Article")
        pmid = mc.findtext("PMID")
        title = "".join(a.find("ArticleTitle").itertext()) if a.find("ArticleTitle") is not None else ""
        abstract = " ".join("".join(x.itertext()) for x in a.findall("Abstract/AbstractText"))
        year = a.findtext("Journal/JournalIssue/PubDate/Year") or (a.findtext("Journal/JournalIssue/PubDate/MedlineDate") or "")[:4]
        doi = next((e.text for e in a.findall("ELocationID") if e.get("EIdType") == "doi" and e.text), None)
        pmcid = None
        for aid in art.findall("PubmedData/ArticleIdList/ArticleId"):
            if aid.get("IdType") == "doi" and not doi:
                doi = aid.text
            if aid.get("IdType") == "pmc":
                pmcid = aid.text
        authors = []
        for au in a.findall("AuthorList/Author"):
            name = au.findtext("CollectiveName") or " ".join(x for x in (au.findtext("ForeName"), au.findtext("LastName")) if x)
            affs = [x.text for x in au.findall("AffiliationInfo/Affiliation") if x.text]
            authors.append((name, affs))
        ptypes = [p.text.lower() for p in a.findall("PublicationTypeList/PublicationType") if p.text]
        grants = [(g.findtext("Agency"), g.findtext("Country")) for g in a.findall("GrantList/Grant")]
        flags = ["review_type"] if any(p in ("review", "systematic review", "meta-analysis", "editorial", "comment") for p in ptypes) else []
        c = {"doi": (doi or "").lower() or None, "pmid": pmid, "pmcid": pmcid, "title": title.rstrip("."),
             "year": int(year) if year.isdigit() else None, "journal": a.findtext("Journal/Title"),
             "pub_type": ";".join(ptypes)[:120], "corresponding_authors": [],
             "guesses": _guesses(title + " " + abstract, ctx), "flags": flags}
        if grants:
            c["guesses"]["grant_agencies"] = sorted({g for g, _ in grants if g})
            c["guesses"]["grant_countries_text"] = sorted({k for _, k in grants if k})
        out.append(_finish(c, _people_from_strings(authors, ctx), ctx))
    return out


# --------------------------------------------------------------- repositories
EBI_SEARCH = "https://www.ebi.ac.uk/ebisearch/ws/rest"


def repositories(client, ctx: dict, countries, domains=("metabolights", "pride", "biostudies")):
    """Datasets whose metadata name an African country. Yields (query, 'all', candidates)."""
    for domain in domains:
        for c in countries:
            if _done(f"{domain}:{c['iso3']}", "all"):
                continue
            names = T.country_names(c["iso3"], c["name"])
            query = " OR ".join(f'"{n}"' for n in names)
            cands, start = [], 0
            while True:
                page = client.get(f"{EBI_SEARCH}/{domain}", {"query": query, "format": "json", "size": 100,
                                                            "start": start, "fields": "name,description"})
                entries = (page or {}).get("entries") or []
                for e in entries:
                    f = e.get("fields") or {}
                    title = (f.get("name") or [""])[0]
                    desc = (f.get("description") or [""])[0]
                    cands.append({"accession": e.get("id"), "title": title, "year": None,
                                  "journal": {"metabolights": "MetaboLights", "pride": "PRIDE", "biostudies": "BioStudies"}[domain],
                                  "pub_type": "dataset", "corresponding_authors": [], "first_author": None,
                                  "senior_author": None, "author_count": 0, "authors_with_african_affiliation": 0,
                                  "guesses": _guesses(title + " " + desc, ctx), "flags": ["dataset"]})
                start += len(entries)
                if not entries or start >= ((page or {}).get("hitCount") or 0):
                    break
            yield f"{domain}:{c['iso3']}", "all", cands


DATACITE = "https://api.datacite.org/dois"
DATACITE_OMICS = ["proteomics", "proteome", "metabolomics", "metabolome", "metabolomic", "lipidomics", "lipidome",
                  "glycomics", "glycome", "peptidomics", "metallomics", "ionomics", "metabonomics"]


def _datacite_person(p: dict, ctx: dict) -> dict:
    affs = [x.get("name") if isinstance(x, dict) else str(x) for x in (p or {}).get("affiliation") or []]
    countries = []
    for a in affs:
        code = oa.country_from_text(a, ctx["name_to_iso3"])
        if code and code not in countries:
            countries.append(code)
    out = {"name": (p or {}).get("name") or "Unknown", "countries": countries}
    if affs:
        out["institution"] = affs[0].split(",")[0][:120]
    return out


def datacite(client, ctx: dict, countries):
    """Datasets, theses, reports and articles registered with DataCite (Zenodo, Figshare, Dryad, Mendeley Data,
    university repositories) whose title or description names an omics type and whose creators' affiliations,
    places or descriptions name an African country. Yields (query, 'all', candidates)."""
    om = " OR ".join(DATACITE_OMICS)
    for c in countries:
        if _done(f"datacite:{c['iso3']}", "all"):
            continue
        names = T.country_names(c["iso3"], c["name"])
        place = " OR ".join(f'"{n}"' for n in names)
        query = (f"(titles.title:({om}) OR descriptions.description:({om})) AND "
                 f"(creators.affiliation.name:({place}) OR geoLocations.geoLocationPlace:({place}) OR titles.title:({place}) "
                 f"OR descriptions.description:({place}))")
        cands, url, params = [], DATACITE, {"query": query, "page[size]": 1000, "page[cursor]": 1}
        while url:
            page = client.get(url, params)
            for item in (page or {}).get("data") or []:
                a = item.get("attributes") or {}
                title = ((a.get("titles") or [{}])[0].get("title") or "").strip()
                desc = " ".join(d.get("description") or "" for d in a.get("descriptions") or [])[:4000]
                rtype = ((a.get("types") or {}).get("resourceTypeGeneral") or "").lower()
                creators = a.get("creators") or []
                people = [_datacite_person(p, ctx) for p in creators]
                african = sum(1 for p in people if any(c in ctx["africa"] for c in p["countries"]))
                cands.append({"doi": (item.get("id") or "").lower(), "title": title, "year": a.get("publicationYear"),
                              "journal": a.get("publisher") if isinstance(a.get("publisher"), str) else (a.get("publisher") or {}).get("name"),
                              "pub_type": "dataset" if rtype == "dataset" else ("thesis" if "dissertation" in rtype else rtype or None),
                              "corresponding_authors": [],
                              "first_author": people[0] if people else None,
                              "senior_author": people[-1] if people else None,
                              "author_count": len(people), "authors_with_african_affiliation": african,
                              "guesses": _guesses(title + " " + desc, ctx), "flags": ["dataset"] if rtype == "dataset" else []})
            nxt = ((page or {}).get("links") or {}).get("next")
            url, params = (nxt, None) if nxt and (page or {}).get("data") else (None, None)
        yield f"datacite:{c['iso3']}", "all", cands


METABOLOMICS_WORKBENCH = "https://www.metabolomicsworkbench.org/rest/study"


def metabolomics_workbench(client, ctx: dict, countries):
    """Metabolomics Workbench studies whose title or depositing institute names an African country."""
    for c in countries:
        if _done(f"mwb:{c['iso3']}", "all"):
            continue
        names = T.country_names(c["iso3"], c["name"])
        seen, cands = set(), []
        for field in ("study_title", "institute"):
            for n in names:
                page = client.get(f"{METABOLOMICS_WORKBENCH}/{field}/{n}/summary")
                rows = list(page.values()) if isinstance(page, dict) and "study_id" not in page else ([page] if isinstance(page, dict) else [])
                for r in rows:
                    sid = r.get("study_id")
                    if not sid or sid in seen:
                        continue
                    if field == "study_title" and not T.mentioned_countries(r.get("study_title") or "", ctx["countries"]):
                        continue  # guards against partial matches such as "African American"
                    seen.add(sid)
                    title = r.get("study_title") or ""
                    year = (r.get("release_date") or r.get("submission_date") or "")[:4]
                    cands.append({"accession": sid, "title": title, "year": int(year) if year.isdigit() else None,
                                  "journal": "Metabolomics Workbench", "pub_type": "dataset", "corresponding_authors": [],
                                  "first_author": None, "senior_author": None, "author_count": 0,
                                  "authors_with_african_affiliation": 1 if field == "institute" else 0,
                                  "guesses": _guesses(f"{title} metabolomics {r.get('analysis_type') or ''} {r.get('species') or ''}", ctx),
                                  "flags": ["dataset"]})
        yield f"mwb:{c['iso3']}", "all", cands


PROXI = "https://proteomecentral.proteomexchange.org/api/proxi/v0.1/datasets"
_DOI = re.compile(r"10\.\d{4,9}/[^\s\"'<>]+")


def article_dois(text: str) -> list[str]:
    """Article DOIs in a ProteomeCentral 'publications' cell; dataset DOIs (10.6019/PXD...) are left out."""
    out = []
    for d in _DOI.findall(text or ""):
        d = d.rstrip(".,;)").lower()
        if not d.startswith("10.6019/") and d not in out:
            out.append(d)
    return out


def proteomexchange(client, ctx: dict, countries, page_size: int = 500):
    """ProteomeXchange datasets whose title, keywords or species name an African country."""
    for c in countries:
        if _done(f"pxc:{c['iso3']}", "all"):
            continue
        seen, cands, failed = set(), [], False
        for n in T.country_names(c["iso3"], c["name"]):
            page_no = 1
            while True:
                try:
                    page = client.get(PROXI, {"resultType": "compact", "pageSize": page_size, "pageNumber": page_no, "search": n})
                except HttpError as exc:
                    print(f"  proteomexchange {c['iso3']} '{n}': {exc}", flush=True)
                    failed = True
                    break
                cols = (page or {}).get("datasets_title_list") or []
                rows = (page or {}).get("datasets") or []
                for row in rows:
                    rec = dict(zip(cols, row)) if isinstance(row, list) else (row or {})
                    pid = rec.get("dataset identifier")
                    if not pid or pid in seen:
                        continue
                    text = " ".join(str(rec.get(k) or "") for k in ("title", "keywords", "species"))
                    if c["iso3"] not in T.mentioned_countries(text, ctx["countries"]):
                        continue  # the search also matches words that only contain the name
                    seen.add(pid)
                    dois = article_dois(str(rec.get("publications") or ""))
                    year = str(rec.get("announce date") or "")[:4]
                    title = str(rec.get("title") or "")
                    g = _guesses(f"{title} proteomics {rec.get('instrument') or ''} {rec.get('species') or ''}", ctx)
                    repo = str(rec.get("repository") or "").strip()
                    g["repository"] = {"Panorama": "Panorama Public"}.get(repo, repo) or "PRIDE"
                    cand = {"accession": pid, "title": title, "year": int(year) if year.isdigit() else None,
                            "journal": f"{rec.get('repository') or 'ProteomeXchange'} ({pid})", "pub_type": "dataset",
                            "corresponding_authors": [], "first_author": None, "senior_author": None, "author_count": 0,
                            "authors_with_african_affiliation": 0, "guesses": g, "flags": ["dataset"]}
                    if dois:  # merges with the article's own candidate, which carries its authors and year
                        cand.update(doi=dois[0], pub_type=None, flags=[])
                    cands.append(cand)
                if len(rows) < page_size:
                    break
                page_no += 1
        if not failed:  # a failed search is not marked as done, so the next run repeats it
            yield f"pxc:{c['iso3']}", "all", cands


ENA = "https://www.ebi.ac.uk/ena/portal/api/search"
ENA_FIELDS = ("study_accession,study_title,first_public,country,library_source,library_strategy,instrument_platform,"
              "instrument_model,center_name,sequencing_location,scientific_name")
# INSDC country names that differ from the Atlas names; both are searched.
INSDC_NAMES = {"CIV": ["Cote d'Ivoire"], "CPV": ["Cape Verde"], "SWZ": ["Swaziland"], "GMB": ["Gambia"],
               "STP": ["Sao Tome and Principe"], "COD": ["Democratic Republic of the Congo"], "COG": ["Republic of the Congo"]}
ENA_OMICS = {"GENOMIC": "genomics", "GENOMIC SINGLE CELL": "genomics", "VIRAL RNA": "genomics",
             "TRANSCRIPTOMIC": "transcriptomics", "TRANSCRIPTOMIC SINGLE CELL": "transcriptomics",
             "METAGENOMIC": "metagenomics", "METATRANSCRIPTOMIC": "metagenomics"}


def ena_country_query(c: dict) -> str:
    names = [c["name"]] + INSDC_NAMES.get(c["iso3"], [])
    names = list(dict.fromkeys(n.replace('"', "") for n in names))
    return "(" + " OR ".join(f'country="{n}*"' for n in names) + ")"


def ena_rows_to_candidates(rows: list[dict], c: dict, ctx: dict) -> list[dict]:
    """One candidate per ENA study; run-level values (platform, source) are pooled."""
    by_study: dict[str, dict] = {}
    for r in rows or []:
        acc = r.get("study_accession")
        if not acc:
            continue
        s = by_study.setdefault(acc, {"title": r.get("study_title") or "", "first_public": r.get("first_public") or "",
                                      "sources": set(), "platforms": set(), "models": set(), "seq_loc": set(),
                                      "centers": set(), "species": set()})
        for key, field in (("sources", "library_source"), ("platforms", "instrument_platform"), ("models", "instrument_model"),
                           ("seq_loc", "sequencing_location"), ("centers", "center_name"), ("species", "scientific_name")):
            for v in str(r.get(field) or "").split(";"):
                if v.strip():
                    s[key].add(v.strip())
        if r.get("first_public") and (not s["first_public"] or r["first_public"] < s["first_public"]):
            s["first_public"] = r["first_public"]
    out = []
    for acc, s in sorted(by_study.items()):
        omics = sorted({ENA_OMICS[x.upper()] for x in s["sources"] if x.upper() in ENA_OMICS})
        text = f"{s['title']} {' '.join(sorted(s['species']))}"
        g = _guesses(text, ctx)
        g["omics_types"] = sorted(set(g.get("omics_types") or []) | set(omics))
        g["platforms"] = sorted(set(g.get("platforms") or []) | {"sequencing"})
        g["sample_countries_mentioned"] = sorted(set(g.get("sample_countries_mentioned") or []) | {c["iso3"]})
        g["sequencing_location"] = sorted(s["seq_loc"])
        g["sequencing_countries"] = sorted({x for x in (oa.country_from_text(loc, ctx["name_to_iso3"]) for loc in s["seq_loc"]) if x})
        g["instruments"] = sorted(s["models"])[:10]
        g["repository"] = "SRA" if acc.startswith("PRJNA") else ("DDBJ" if acc.startswith("PRJDB") else "ENA")
        year = s["first_public"][:4]
        out.append({"accession": acc, "title": s["title"], "year": int(year) if year.isdigit() else None,
                    "journal": f"ENA/SRA ({acc})", "pub_type": "dataset", "corresponding_authors": [], "first_author": None,
                    "senior_author": None, "author_count": 0, "authors_with_african_affiliation": 0,
                    "guesses": g, "flags": ["dataset"]})
    return out


def ena(client, ctx: dict, slices, countries):
    """Sequencing studies in ENA (with NCBI SRA and DDBJ) whose samples were collected in an African country."""
    for lo, hi in slices:
        if hi < 2005:  # the archives hold almost no public read data before then
            continue
        for c in countries:
            if _done(f"ena:{c['iso3']}", f"{lo}-{hi}"):
                continue
            q = f"{ena_country_query(c)} AND first_public>={lo}-01-01 AND first_public<={hi}-12-31"
            try:
                rows = client.get(ENA, {"result": "read_study", "query": q, "fields": ENA_FIELDS, "format": "json", "limit": 0})
            except HttpError as exc:  # not marked as done, so the next run tries this query again
                print(f"  ena {c['iso3']} {lo}-{hi}: {exc}", flush=True)
                continue
            yield f"ena:{c['iso3']}", f"{lo}-{hi}", ena_rows_to_candidates(rows if isinstance(rows, list) else [], c, ctx)


def _never_done(qlabel: str, slabel: str) -> bool:
    return False


_done = _never_done


def skip_finished(fn=None) -> None:
    """Set the test that tells sources a (query, slice) is already finished, so they skip it before
    fetching anything. Without it, a resumed run would re-read and re-process every finished query."""
    global _done
    _done = fn or _never_done


def current_year() -> int:
    return dt.date.today().year
