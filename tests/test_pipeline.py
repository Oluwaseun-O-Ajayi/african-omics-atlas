"""End-to-end tests of the candidate pipeline with a fake HTTP client (no network).

The OpenAlex fixture is copied from a live API response. The Europe PMC, PubMed, EBI Search
and full-text fixtures are minimal documents in each service's published format; run
`python scripts/run_pipeline.py harvest --from 2025 --to 2025 --countries NGA` once on a
networked machine to confirm the live formats before a full backfill.
"""
import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import atlas_lib as lib  # noqa: E402
import harvest_openalex as oa  # noqa: E402
from pipeline import enrich as E  # noqa: E402
from pipeline import sources as S  # noqa: E402
from pipeline import store as ST  # noqa: E402
from pipeline import terms as T  # noqa: E402
from pipeline import triage_sheets as TS  # noqa: E402
from conftest import copy_seed_repo  # noqa: E402

OA = json.loads((ROOT / "tests/fixtures/openalex_works.json").read_text(encoding="utf-8"))

EPMC = {"nextCursorMark": "*", "resultList": {"result": [{
    "id": "41547749", "source": "MED", "pmid": "41547749", "doi": "10.1186/S12014-025-09580-2",
    "title": "Plasma proteomic profiling reveals distinct protein signatures associated with hepatocellular carcinoma in chronic hepatitis B infection.",
    "pubYear": "2026", "isOpenAccess": "Y", "pmcid": "PMC9999999",
    "journalInfo": {"journal": {"title": "Clinical proteomics"}},
    "pubTypeList": {"pubType": ["research-article", "Journal Article"]},
    "abstractText": "Plasma proteomic profiling was conducted using high-resolution LC-MS/MS on samples from Burkina Faso.",
    "authorList": {"author": [
        {"fullName": "Zongo SV", "authorAffiliationDetailsList": {"authorAffiliation": [{"affiliation": "LABIOGENE, Université Joseph KI-ZERBO, Ouagadougou, Burkina Faso."}]}},
        {"fullName": "EPIC Consortium"},
        {"fullName": "Simpore J", "authorAffiliationDetailsList": {"authorAffiliation": [{"affiliation": "CERBA, Ouagadougou, Burkina Faso."}]}}]},
    "grantsList": {"grant": [{"agency": "FONRID", "grantId": "000320"}]}}]}}

PUBMED_XML = """<?xml version="1.0"?><PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>10000001</PMID>
<Article><Journal><JournalIssue><PubDate><Year>1998</Year></PubDate></JournalIssue><Title>Tropical Medicine</Title></Journal>
<ArticleTitle>Serum metabolite profiling of malnourished children in Ghana.</ArticleTitle>
<Abstract><AbstractText>NMR-based metabolomics of serum from Ghanaian children.</AbstractText></Abstract>
<AuthorList><Author><LastName>Mensah</LastName><ForeName>Ama</ForeName><AffiliationInfo><Affiliation>University of Ghana, Legon, Ghana.</Affiliation></AffiliationInfo></Author>
<Author><LastName>Smith</LastName><ForeName>John</ForeName><AffiliationInfo><Affiliation>Imperial College London, London, UK.</Affiliation></AffiliationInfo></Author></AuthorList>
<PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList>
<GrantList><Grant><Agency>Wellcome Trust</Agency><Country>United Kingdom</Country></Grant></GrantList>
</Article></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="pubmed">10000001</ArticleId></ArticleIdList></PubmedData></PubmedArticle>
<PubmedArticle><MedlineCitation><PMID>10000002</PMID><Article><Journal><JournalIssue><PubDate><Year>1999</Year></PubDate></JournalIssue><Title>X</Title></Journal>
<ArticleTitle>Proteomics in Africa: a review.</ArticleTitle><AuthorList/><PublicationTypeList><PublicationType>Review</PublicationType></PublicationTypeList></Article></MedlineCitation></PubmedArticle>
</PubmedArticleSet>"""

EBI = {"hitCount": 1, "entries": [{"id": "MTBLS424242", "fields": {"name": ["Plasma metabolomics of Kenyan malaria patients"], "description": ["LC-MS untargeted metabolomics of plasma from Kenya."]}}]}

FULLTEXT = """<article><body>
<sec sec-type="methods"><title>Methods</title><p>Plasma was shipped on dry ice to the National Proteomics Core at the University of Arkansas, USA. Peptides were analysed on an Orbitrap Exploris 480 mass spectrometer at the core facility in Little Rock, USA.</p></sec>
<sec sec-type="data-availability"><title>Data availability</title><p>Raw files are deposited in PRIDE under PXD012345.</p></sec>
</body><back><ack><p>This work was funded by the Tertiary Education Trust Fund and the National Institutes of Health.</p></ack></back></article>"""


class FakeClient:
    stats = {"network": 0, "cache": 0}

    def get(self, url, params=None, kind="json"):
        if "openalex" in url:
            return {"results": OA["results"], "meta": {"next_cursor": None}}
        if "europepmc" in url and "fullTextXML" in url:
            return FULLTEXT
        if "europepmc" in url:
            return EPMC
        if "esearch" in url:
            return {"esearchresult": {"idlist": ["10000001", "10000002"]}}
        if "efetch" in url:
            return PUBMED_XML
        if "ebisearch" in url:
            return EBI
        raise AssertionError(url)


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    """A throwaway copy of the repository data so tests never touch real records or the ledger."""
    copy_seed_repo(tmp_path, ("data", "candidates", "schema"))
    monkeypatch.setattr(lib, "STUDIES_DIR", tmp_path / "data" / "studies")
    monkeypatch.setattr(lib, "LEDGER", tmp_path / "data" / "ids.csv")
    monkeypatch.setattr(lib, "CANDIDATES_DIR", tmp_path / "candidates")
    monkeypatch.setattr(TS, "SHEETS_DIR", tmp_path / "candidates" / "sheets")
    monkeypatch.setattr(TS, "EXCLUDED", tmp_path / "candidates" / "excluded.csv")
    store = ST.Store(tmp_path / "candidates" / "test.sqlite")
    store.seed_known(lib.load_records(), TS.EXCLUDED)
    return tmp_path, store


def test_year_slices_cover_every_year_once():
    sl = S.year_slices(1900, 2026)
    years = [y for lo, hi in sl for y in range(lo, hi + 1)]
    assert years == list(range(1900, 2027))
    assert sl[0] == (1900, 1909) and (1980, 1989) in sl and (1990, 1994) in sl and (2005, 2009) in sl and (2010, 2010) in sl
    assert S.year_slices(1996, 2026)[0] == (1996, 2000)


def test_legacy_terms_only_for_early_years():
    from pipeline import terms as T
    assert "two-dimensional gel electrophoresis" in T.omics_terms_for(1980)
    assert "two-dimensional gel electrophoresis" not in T.omics_terms_for(2015)


def test_pubmed_splits_windows_over_the_cap():
    class Big:
        def get(self, url, params, kind="json"):
            if "esearch" in url:
                y = int(params["mindate"][:4]); m1 = int(params["mindate"][5:7]); m2 = int(params["maxdate"][5:7])
                y2 = int(params["maxdate"][:4])
                months = (y2 - y) * 12 + m2 - m1 + 1
                count = months * 3000
                ids = [f"{y}{m1:02d}{i}" for i in range(min(count, 3000))] if months == 1 else []
                return {"esearchresult": {"count": str(count), "idlist": ids}}
            return None
    ids = S._pubmed_ids(Big(), "x", 2020, 2020, None)
    assert len(ids) == 12 * 3000


def test_multilingual_and_guarded_country_mentions():
    countries = lib.load_countries()
    assert T.mentioned_countries("échantillons collectés au Sénégal et au Cameroun", countries) == ["CMR", "SEN"]
    assert T.mentioned_countries("crude oil from the Niger Delta, Nigeria", countries) == ["NGA"]
    assert T.mentioned_countries("cohort in Moçambique", countries) == ["MOZ"]
    assert T.is_consortium("EPIC-HIPC Consortium") and not T.is_consortium("Jacques Simpore")


def test_all_sources_merge_and_dedupe(sandbox):
    tmp, st = sandbox
    ctx = oa.build_context()
    nga = [c for c in ctx["countries"] if c["iso3"] in ("NGA", "BFA", "GHA", "KEN")]
    created = 0
    for gen in (S.openalex(FakeClient(), ctx, [(2026, 2026)], nga, "affiliation"),
                S.europepmc(FakeClient(), ctx, [(2026, 2026)], nga),
                S.pubmed(FakeClient(), ctx, [(1996, 2000)], nga),
                S.repositories(FakeClient(), ctx, nga, domains=("metabolights",))):
        for q, sl, cands in gen:
            for c in cands:
                created += st.upsert(c, "src", q)[1]
    st.commit()
    rows = {r["key"]: r for r in st.rows()}
    # AOA000003 (Burkina proteomics) is already an Atlas record: Europe PMC hits must merge into it.
    burkina = [r for r in rows.values() if (r.get("doi") or "").lower() == "10.1186/s12014-025-09580-2"]
    assert len(burkina) == 1 and burkina[0]["state"] == "known"
    # Group author skipped: senior author is the last named person.
    epmc = S.epmc_to_candidate(EPMC["resultList"]["result"][0], ctx, "q")
    assert epmc["senior_author"]["name"] == "Simpore J" and epmc["senior_author"]["countries"] == ["BFA"]
    assert epmc["guesses"]["grant_agencies"] == ["FONRID"]
    ghana = [r for r in rows.values() if r.get("pmid") == "10000001"][0]
    assert ghana["first_author"]["countries"] == ["GHA"] and ghana["senior_author"]["countries"] == ["GBR"]
    review = [r for r in rows.values() if r.get("pmid") == "10000002"][0]
    assert "review_type" in review["flags"]
    ds = [r for r in rows.values() if r.get("accession") == "MTBLS424242"][0]
    assert "dataset" in ds["flags"] and "KEN" in ds["guesses"]["sample_countries_mentioned"]


def test_enrichment_suggestions():
    ctx = oa.build_context()
    funders = lib.load_json(lib.VOCAB_DIR / "funders.json")["funders"]
    sug = E.suggest_from_xml(FULLTEXT, ctx["name_to_iso3"], funders)
    assert sug["deposits"][0]["repository"] == "PRIDE" and sug["deposits"][0]["accession"] == "PXD012345"
    assert sug["data_status"] == "public_repository"
    assert set(sug["funding_countries"]) == {"NGA", "USA"}
    assert sug["measured_countries"] == ["USA"]


def test_score_autoexclude_export_import_mints_ids(sandbox):
    tmp, st = sandbox
    ctx = oa.build_context()
    for q, sl, cands in S.pubmed(FakeClient(), ctx, [(1996, 2000)], [c for c in ctx["countries"] if c["iso3"] == "GHA"]):
        for c in cands:
            st.upsert(c, "pubmed", q)
    res = TS.rescore_and_autoexclude(st)
    assert res["auto_excluded"] == 1
    excluded = list(csv.DictReader(open(TS.EXCLUDED, encoding="utf-8")))
    assert excluded[-1]["reason"] == "R1-auto"
    paths = TS.export(st, size=50)
    assert len(paths) == 1
    rows = list(csv.DictReader(open(paths[0], encoding="utf-8-sig")))
    assert len(rows) == 1 and rows[0]["first_country"] == "GHA"
    rows[0].update(decision="include", omics_types="metabolomics", platforms="NMR", organism_group="human",
                   sample_countries="GHA")
    with open(paths[0], "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    before = len(lib.read_ledger())
    out = TS.import_sheet(st, paths[0], "tester")
    assert out["errors"] == [] and out["included"] == ["AOA000007"]
    assert len(lib.read_ledger()) == before + 1
    rec = lib.load_record(lib.STUDIES_DIR / "AOA000007.yaml")
    assert rec["status"] == "indexed" and rec["provenance"]["source"] == "pubmed_harvest"
    assert rec["identifiers"]["pmid"] == "10000001"
    # A second import of the same sheet must not mint again.
    again = TS.import_sheet(st, paths[0], "tester")
    assert len(lib.read_ledger()) == before + 1 and again["included"] == [] and again["already_decided"] == 1
    # A run whose commit never landed: the store says included, the repository has neither record nor ledger entry.
    (lib.STUDIES_DIR / "AOA000007.yaml").unlink()
    lines = lib.LEDGER.read_text(encoding="utf-8").splitlines(keepends=True)
    lib.LEDGER.write_text("".join(lines[:-1]), encoding="utf-8")
    redo = TS.import_sheet(st, paths[0], "tester")
    assert redo["errors"] == [] and redo["included"] == ["AOA000007"] and len(lib.read_ledger()) == before + 1
    # Run 44: a later step re-seeded the lost record as 'known'; with no record in the repository it is imported again.
    (lib.STUDIES_DIR / "AOA000007.yaml").unlink()
    lines = lib.LEDGER.read_text(encoding="utf-8").splitlines(keepends=True)
    lib.LEDGER.write_text("".join(lines[:-1]), encoding="utf-8")
    st.set(rows[0]["key"], state="known")
    st.commit()
    known = TS.import_sheet(st, paths[0], "tester")
    assert known["errors"] == [] and known["included"] == ["AOA000007"]
    # With the record present, the same row counts as decided and nothing is minted.
    final = TS.import_sheet(st, paths[0], "tester")
    assert final["included"] == [] and final["already_decided"] == 1 and len(lib.read_ledger()) == before + 1


def test_resume_marks_runs(sandbox):
    tmp, st = sandbox
    assert not st.run_done("openalex", "q", "2020-2020")
    st.mark_run("openalex", "q", "2020-2020", 5)
    assert st.run_done("openalex", "q", "2020-2020")


class FakeOpenAlexSearch:
    """Returns one published work whose title matches a registered record."""

    def __init__(self, title):
        self.title = title

    def get(self, url, params=None, kind="json"):
        return {"results": [{"id": "https://openalex.org/W1", "doi": "https://doi.org/10.9999/linked.1",
                             "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/123"}, "display_name": self.title + ".",
                             "publication_year": 2026, "primary_location": {"source": {"display_name": "J Test"}},
                             "authorships": [{"author": {"display_name": "Ada Obi"}}]}]}


def test_auto_include_and_link_registrations(sandbox, monkeypatch):
    tmp, st = sandbox
    import records
    ctx = oa.build_context()
    # A high-confidence OpenAlex candidate: omics word in title, African authors, platform and organism guessed.
    w = json.loads(json.dumps(OA["results"][0]))
    w["doi"] = "https://doi.org/10.9999/new.1"
    w["ids"] = {"openalex": "https://openalex.org/W9", "doi": w["doi"]}
    w["id"] = "https://openalex.org/W9"
    w["display_name"] = "Serum metabolomics of dogs in Nigeria by GC-MS"
    c = oa.work_to_candidate(w, ctx, "q")
    st.upsert(c, "openalex", "q")
    TS.rescore_and_autoexclude(st)
    st.set(st.find(c), state="sheet", sheet="triage-x.csv")  # already exported to a sheet: still eligible
    made = TS.auto_include(st, min_score=60)
    assert made == ["AOA000007"]
    rec = lib.load_record(lib.STUDIES_DIR / "AOA000007.yaml")
    assert "auto-indexed" in rec["tags"] and rec["status"] == "indexed"
    # A registered study is linked to its article automatically.
    assert records.main(["register", "--title", "Serum glycomics of sickle cell disease in Lagos", "--submitter", "Ada Obi",
                         "--orcid", "0000-0002-1825-0097", "--omics", "glycomics", "--organism", "human", "--countries", "NGA",
                         "--first-author", "Ada Obi", "--first-country", "NGA", "--senior-author", "Kunle Ade",
                         "--senior-country", "NGA"]) == 0
    linked = TS.link_registrations(FakeOpenAlexSearch("Serum glycomics of sickle cell disease in Lagos"))
    assert linked == ["AOA000008"]
    rec = lib.load_record(lib.STUDIES_DIR / "AOA000008.yaml")
    assert rec["status"] == "indexed" and rec["identifiers"]["doi"] == "10.9999/linked.1" and rec["year"] == 2026




class FakeRouter:
    """Answers DataCite, Metabolomics Workbench and OpenAlex budget errors from fixed data."""
    def get(self, url, params=None, kind="json"):
        if "datacite" in url:
            if (params or {}).get("query", "").count("Ghana"):
                return {"data": [{"id": "10.5281/ZENODO.1", "attributes": {
                    "titles": [{"title": "Plasma metabolomics dataset, Kumasi"}], "publicationYear": 2025, "publisher": "Zenodo",
                    "types": {"resourceTypeGeneral": "Dataset"},
                    "descriptions": [{"description": "LC-MS metabolomics of plasma from Ghana"}],
                    "creators": [{"name": "Mensah, Ama", "affiliation": [{"name": "University of Ghana, Accra, Ghana"}]}]}}],
                    "links": {}}
            return {"data": [], "links": {}}
        if "metabolomicsworkbench" in url:
            if "/study_title/Ghana/" in url:
                return {"1": {"study_id": "ST009999", "study_title": "Urine metabolomics of children in Ghana",
                              "analysis_type": "LC-MS", "species": "Homo sapiens", "release_date": "2024-02-01"}}
            if "/study_title/Africa" in url:
                return {"1": {"study_id": "ST000001", "study_title": "Metabolomics in African American women"}}
            return []
        return None


def test_datacite_and_workbench_sources():
    ctx = oa.build_context()
    gha = [c for c in ctx["countries"] if c["iso3"] == "GHA"]
    (q, _, cands), = list(S.datacite(FakeRouter(), ctx, gha))
    assert q == "datacite:GHA" and cands[0]["doi"] == "10.5281/zenodo.1" and cands[0]["pub_type"] == "dataset"
    assert cands[0]["first_author"]["countries"] == ["GHA"] and cands[0]["authors_with_african_affiliation"] == 1
    (q, _, cands), = list(S.metabolomics_workbench(FakeRouter(), ctx, gha))
    assert [c["accession"] for c in cands] == ["ST009999"] and cands[0]["year"] == 2024


def test_budget_exhausted_stops_cleanly(monkeypatch):
    from pipeline import http as H

    class Resp:
        status_code = 429
        headers = {"Retry-After": "28079"}
        text = '{"reason":"daily_budget"}'
    c = H.Client(cache=False)
    monkeypatch.setattr(c.s, "get", lambda *a, **k: Resp())
    with pytest.raises(H.BudgetExhausted):
        c.get("https://api.openalex.org/works", {})


def test_source_watch_reports_unknown_hosts(tmp_path):
    from pipeline import source_watch

    class Store:
        def rows(self, where, order=None):
            return [{"enrichment": {"data_hosts": ["data.uct.ac.za", "www.ebi.ac.uk"]}},
                    {"enrichment": json.dumps({"data_hosts": ["data.uct.ac.za"]})},
                    {"enrichment": {"data_hosts": ["zenodo.org"]}}]
    repos = json.loads((ROOT / "schema/vocab/repositories.json").read_text(encoding="utf-8"))["repositories"]
    rows = source_watch.report(Store(), repos, tmp_path / "new.csv", min_count=2)
    assert rows == [("data.uct.ac.za", 2)]


def test_country_names_that_are_common_words():
    cs = lib.load_countries()
    from pipeline import terms as T
    assert T.mentioned_countries("Guinea pig liver metabolomics", cs) == []
    assert T.mentioned_countries("guinea-pig serum proteome and Guinea fowl eggs", cs) == []
    assert T.mentioned_countries("Plasma metabolomics of malaria in Guinea", cs) == ["GIN"]
    assert T.mentioned_countries("Lipid droplets stained with Sudan III and Sudan Black B", cs) == []
    assert T.mentioned_countries("Serum lipidomics of Sudanese patients", cs) == ["SDN"]


def test_auto_index_rechecks_stored_ambiguous_countries(sandbox):
    tmp, st = sandbox
    ctx = oa.build_context()
    w = json.loads(json.dumps(OA["results"][0]))
    w["doi"] = "https://doi.org/10.9999/pig.1"
    w["ids"] = {"openalex": "https://openalex.org/W77", "doi": w["doi"]}
    w["id"] = "https://openalex.org/W77"
    w["display_name"] = "Serum metabolomics of guinea pigs by GC-MS"
    for a in w["authorships"]:  # authors outside Africa: the only African link is the stored country guess
        for inst in a.get("institutions") or []:
            inst["country_code"] = "US"
        a["countries"] = ["US"]
    c = oa.work_to_candidate(w, ctx, "q")
    c["guesses"]["sample_countries_mentioned"] = ["GIN"]  # as stored by an older harvest
    st.upsert(c, "openalex", "q")
    TS.rescore_and_autoexclude(st)
    assert TS.auto_include(st, min_score=0) == []


def test_reexport_undecided_by_score(sandbox):
    tmp, st = sandbox
    ctx = oa.build_context()
    for i, sc in enumerate((80, 55, 20)):
        w = json.loads(json.dumps(OA["results"][0]))
        w["id"] = f"https://openalex.org/W9{i}"
        w["doi"] = f"https://doi.org/10.9999/x.{i}"
        w["ids"] = {"openalex": w["id"], "doi": w["doi"]}
        w["display_name"] = f"Distinct study number {i} on plasma metabolomics"
        c = oa.work_to_candidate(w, ctx, "q")
        st.upsert(c, "openalex", "q")
        st.set(st.find(c), state="sheet", score=sc)
    st.commit()
    (TS.SHEETS_DIR).mkdir(parents=True, exist_ok=True)
    (TS.SHEETS_DIR / "triage-old-001.csv").write_text("x", encoding="utf-8")
    paths = TS.export(st, size=10, min_score=50, max_score=70, undecided=True, snippets=False)
    assert len(paths) == 1 and (TS.SHEETS_DIR / "old" / "triage-old-001.csv").exists()
    with paths[0].open(encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1 and float(rows[0]["score"]) == 55


def test_auto_index_carries_linked_dataset_into_record(sandbox):
    tmp, st = sandbox
    import validate
    ctx = oa.build_context()
    w = json.loads(json.dumps(OA["results"][0]))
    w["doi"] = "https://doi.org/10.9999/linked.1"
    w["ids"] = {"openalex": "https://openalex.org/W55", "doi": w["doi"]}
    w["id"] = "https://openalex.org/W55"
    w["display_name"] = "Serum metabolomics of dogs in Nigeria by GC-MS"
    c = oa.work_to_candidate(w, ctx, "q")
    c["guesses"]["linked_datasets"] = [{"repository": "SRA", "accession": "PRJNA555"}, {"repository": "Unknown repo", "accession": "X1"}]
    c["guesses"]["sequencing_countries"] = ["GBR"]
    st.upsert(c, "openalex", "q")
    TS.rescore_and_autoexclude(st)
    made = TS.auto_include(st, min_score=0)
    rec = lib.load_record(lib.STUDIES_DIR / f"{made[-1]}.yaml")
    assert rec["data"]["deposits"] == [{"repository": "SRA", "accession": "PRJNA555"}] and rec["data"]["evidence"] == "inferred"
    assert rec["measurement"] == {"countries": ["GBR"], "evidence": "inferred",
                                  "note": "Sequencing location recorded by the submitter in ENA/SRA; not yet confirmed by a curator."}
    assert validate.main([]) == 0


def test_link_only_article_needs_its_own_african_connection(sandbox):
    """An article found only because it cites an African dataset (it may have reused it) is not indexed
    unless the article itself names an African country in its title or has African first or last authors."""
    tmp, st = sandbox
    ctx = oa.build_context()
    for n, title in ((1, "Long-read metagenomic and metabolomic profiling of mangrove sediments by GC-MS"),
                     (2, "Serum metabolomics of dogs in Nigeria by GC-MS")):
        w = json.loads(json.dumps(OA["results"][0]))
        w["id"] = f"https://openalex.org/W8{n}"
        w["doi"] = f"https://doi.org/10.9999/reuse.{n}"
        w["ids"] = {"openalex": w["id"], "doi": w["doi"]}
        w["display_name"] = title
        for a in w["authorships"]:
            for inst in a.get("institutions") or []:
                inst["country_code"] = "CN"
            a["countries"] = ["CN"]
        c = oa.work_to_candidate(w, ctx, f"link:PRJ{n}")
        c["guesses"]["sample_countries_mentioned"] = ["NAM", "MWI"]  # as merged from the dataset by an older link run
        c["guesses"]["linked_datasets"] = [{"repository": "ENA", "accession": f"PRJEB{n}"}]
        st.upsert(c, "europepmc", f"link:PRJ{n}")
    TS.rescore_and_autoexclude(st)
    made = TS.auto_include(st, min_score=0)
    titles = [lib.load_record(lib.STUDIES_DIR / f"{m}.yaml")["title"] for m in made]
    assert not any("mangrove" in t for t in titles)
    assert any("Nigeria" in t for t in titles)


def test_title_filters_keep_non_omics_out():
    keep = ["Untargeted metabolomics of plasma in Nigerian adults", "Serum proteomic profiling of Kenyan children"]
    out = ["One-carbon metabolism in children with marasmus and kwashiorkor",
           "Immunological and metabolic characteristics of the Omicron variants infection",
           "Isolation, characterization, and screening of secondary metabolites from endophytic fungi",
           "Secondary metabolites from the leaves and stem of the Nigerian mangrove plant",
           "In Silico Analysis of Novel Bacterial Metabolites"]
    ok = lambda t: bool(TS.OMICS_TITLE.search(t)) and not TS.NOT_OMICS_TITLE.search(t)
    assert all(ok(t) for t in keep)
    assert not any(ok(t) for t in out)


def test_related_studies_use_shared_content_only():
    import pages
    base = {"status": "indexed", "omics_types": ["metabolomics"], "year": 2024}
    a = dict(base, id="AOA900001", title="A", topic="Breast cancer", sample_origin={"countries": ["NGA"]})
    b = dict(base, id="AOA900002", title="B", topic="Breast cancer", sample_origin={"countries": ["NGA"]})
    c = dict(base, id="AOA900003", title="C", topic="Malaria", sample_origin={"countries": ["KEN"]})
    w = dict(b, id="AOA900004", status="withdrawn")
    rel = pages.related([a, b, c, w])
    assert [o["id"] for o, _ in rel["AOA900001"]] == ["AOA900002"]
    assert "Nigeria" in pages.related_html(rel["AOA900001"], {"NGA": "Nigeria"})
    assert rel["AOA900003"] == []


def test_abstracts_protocols_and_case_reports_never_auto_indexed():
    assert TS.ABSTRACT_DOI.search("10.1055/s-0036-1596225")
    assert TS.ABSTRACT_DOI.search("10.1093/eurheartj/ehad655.2782")
    assert TS.ABSTRACT_DOI.search("10.1002/alz70856_102823")
    assert TS.ABSTRACT_DOI.search("10.1136/bmjgh-2019-edc.97")
    assert not TS.ABSTRACT_DOI.search("10.1093/nar/gkab1234")
    assert not TS.ABSTRACT_DOI.search("10.1371/journal.pone.0234758")
    for t in ["Investigating Metabolic Evolution of Fungal Coinfections: Protocol for a Laboratory-Based Study",
              "Identifying nontuberculous mycobacteria with NMR: A laboratory metabolomics analysis case report",
              "PO 8439 EFFECT OF PLASMODIUM FALCIPARUM EXPOSURE ON HUMAN URINARY METABOLOMICS PROFILING"]:
        assert TS.NOT_STUDY_TITLE.search(t)
    assert not TS.NOT_STUDY_TITLE.search("Untargeted metabolomic profiling of type 2 diabetes in Nigerians")


def test_group_authors_in_plural_are_not_people():
    assert T.is_consortium("ACS and GC6-74 cohort study groups") and T.is_consortium("H3Africa Consortia")
    assert not T.is_consortium("Thomas J. Scriba") and not T.is_consortium("Mary Ann De Groote")
