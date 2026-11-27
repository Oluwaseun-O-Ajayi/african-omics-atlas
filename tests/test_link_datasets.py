import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import harvest_openalex as oa  # noqa: E402
from pipeline import link_datasets as LD  # noqa: E402
from pipeline import sources as S  # noqa: E402
from pipeline.http import HttpError  # noqa: E402
from pipeline.store import Store  # noqa: E402

ARTICLE = {"id": "35000001", "source": "MED", "pmid": "35000001", "doi": "10.1000/gut.2022", "title": "Gut metagenomes of Nigerian children",
           "pubYear": "2022", "pubTypeList": {"pubType": ["research-article", "Journal Article"]},
           "journalInfo": {"journal": {"title": "Microbiome"}}, "abstractText": "Shotgun metagenomics of stool from Ibadan, Nigeria.",
           "authorList": {"author": [
               {"fullName": "Adeyemi A", "authorAffiliationDetailsList": {"authorAffiliation": [{"affiliation": "University of Ibadan, Ibadan, Nigeria"}]}},
               {"fullName": "Okafor B", "authorAffiliationDetailsList": {"authorAffiliation": [{"affiliation": "University of Lagos, Lagos, Nigeria"}]}}]}}
PREPRINT = dict(ARTICLE, id="PPR1", source="PPR", doi="10.1101/x", pmid=None)
OTHER = dict(ARTICLE, id="35000002", pmid="35000002", doi="10.1000/other")


class Fake:
    def __init__(self, answers, fail=()):
        self.answers, self.calls, self.fail = answers, [], set(fail)

    def get(self, url, params=None, kind="json"):
        q = params["query"].strip('"')
        self.calls.append(q)
        if q.startswith("EXT_ID:"):
            ext = q.split()[0].split(":", 1)[1]
            assert params["resultType"] == "core"
            return {"resultList": {"result": [a for a in (ARTICLE, OTHER) if a["id"] == ext]}}
        if q in self.fail:
            raise HttpError("timed out")
        assert params["resultType"] == "lite"
        return {"resultList": {"result": self.answers.get(q, [])}}


def dataset(st, acc, journal, guesses=None):
    c = {"accession": acc, "title": f"Dataset {acc}", "year": 2021, "journal": journal, "pub_type": "dataset",
         "corresponding_authors": [], "first_author": None, "senior_author": None, "author_count": 0,
         "authors_with_african_affiliation": 0, "guesses": guesses or {}, "flags": ["dataset"]}
    key, _ = st.upsert(c, "ena", "q")
    return key


def test_repository_from_accession_and_label():
    assert LD.repository_of({"accession": "PRJNA123", "journal": "ENA/SRA (PRJNA123)"}) == "SRA"
    assert LD.repository_of({"accession": "PRJEB9", "journal": "x"}) == "ENA"
    assert LD.repository_of({"accession": "PXD1", "journal": "iProX (PXD1)"}) == "iProX"
    assert LD.repository_of({"accession": "MTBLS77"}) == "MetaboLights"
    assert LD.repository_of({"accession": "S-BSST1"}) is None


def test_link_one_article_ambiguous_and_none(tmp_path):
    st = Store(tmp_path / "c.sqlite")
    ctx = oa.build_context()
    k1 = dataset(st, "PRJNA111", "ENA/SRA (PRJNA111)", {"omics_types": ["metagenomics"], "platforms": ["sequencing"], "sequencing_countries": ["NGA"]})
    k2 = dataset(st, "PRJNA222", "ENA/SRA (PRJNA222)")
    k3 = dataset(st, "PRJNA333", "ENA/SRA (PRJNA333)")
    st.commit()
    flaky = Fake({}, fail={"PRJNA111", "PRJNA222", "PRJNA333"})
    assert LD.link(st, flaky, ctx, today=dt.date(2026, 12, 1))["failed"] == 3  # nothing marked: all retried below
    fake = Fake({"PRJNA111": [ARTICLE, PREPRINT], "PRJNA222": [ARTICLE, OTHER]})
    res = LD.link(st, fake, ctx, today=dt.date(2026, 12, 1))
    assert res == {"checked": 3, "linked": 1, "ambiguous": 1, "no_article": 1, "failed": 0, "stopped": False}
    rows = {r["key"]: r for r in st.rows()}
    assert rows[k1]["state"] == "linked"
    art = rows[rows[k1]["guesses"]["linked_to"]]
    assert art["doi"] == "10.1000/gut.2022" and art["guesses"]["linked_datasets"] == [{"repository": "SRA", "accession": "PRJNA111"}]
    facts = art["guesses"]["dataset_facts"]["PRJNA111"]  # kept apart, never merged into the article's own fields
    assert facts["sequencing_countries"] == ["NGA"] and "metagenomics" in facts["omics_types"]
    assert not art["guesses"].get("sequencing_countries")  # the article itself names Nigeria; the dataset adds nothing
    assert rows[k2]["state"] == "new" and rows[k2]["guesses"]["possible_articles"] == ["10.1000/gut.2022", "10.1000/other"]
    assert rows[k3]["state"] == "new" and rows[k3]["guesses"]["link_checked"] == "2026-12-01"
    again = Fake({})
    assert LD.link(st, again, ctx, today=dt.date(2026, 12, 2))["checked"] == 0  # not rechecked until RECHECK_DAYS
    later = Fake({})
    assert LD.link(st, later, ctx, today=dt.date(2027, 7, 1))["checked"] == 2
    assert json.dumps(res)


def test_new_dataset_candidates_carry_their_repository():
    ctx = oa.build_context()
    rows = [{"study_accession": "PRJNA9", "study_title": "x", "first_public": "2020-01-01", "library_source": "GENOMIC"}]
    nga = [c for c in ctx["countries"] if c["iso3"] == "NGA"][0]
    assert S.ena_rows_to_candidates(rows, nga, ctx)[0]["guesses"]["repository"] == "SRA"
