"""ProteomeXchange and ENA sources, with responses shaped like the live services (checked 26 November 2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import harvest_openalex as oa  # noqa: E402
from pipeline import sources as S  # noqa: E402
from pipeline.http import HttpError  # noqa: E402

COLS = ["dataset identifier", "title", "repository", "species", "SDRF", "files (raw/total)", "instrument",
        "publications", "lab head", "announce date", "keywords"]
ROWS = [
    ["PXD024627", "Proteomic analysis of three medically important Nigerian Naja snake venoms", "PRIDE",
     "Naja haje, Naja nigricollis", None, "3/14", "Orbitrap Fusion",
     '<a href="https://dx.doi.org/10.6019/PXD024627" target="_blank">10.6019/PXD024627</a>', "E. J. Dingwoke", "2023-11-14", "Venom Proteome"],
    ["PXD064774", "Comparison of Nigerian Snake Venom composition", "iProX", "Bitis arietans", None, "10/12",
     "Orbitrap Fusion", "Dataset with its publication pending", "M. U. Imam", "2025-06-09", "iTRAQ"],
    ["PXD073787", "Venom toxin profiles in Nigerian Bitis arietans", "PRIDE", "Bitis arietans", None, "16/39", "timsTOF SCP",
     '<a href="https://doi.org/10.3390/toxins18050221" target="_blank">doi</a>', "Q. Loic", "2026-05-31", "Snakebite"],
    ["PXD000001", "Proteome of the Niger Delta crude oil degrading bacteria", "PRIDE", "Pseudomonas", None, "1/1",
     "Q Exactive", "", "X", "2020-01-01", ""],
]


class Fake:
    def __init__(self, pages=None, ena_rows=None, fail=False):
        self.pages, self.ena_rows, self.fail, self.calls = pages or {}, ena_rows, fail, []

    def get(self, url, params=None, kind="json"):
        self.calls.append(params)
        if self.fail:
            raise HttpError("503 from test")
        if url == S.PROXI:
            return self.pages.get((params["search"], params["pageNumber"]), {"datasets_title_list": COLS, "datasets": []})
        return self.ena_rows


def nigeria(ctx):
    return [c for c in ctx["countries"] if c["iso3"] == "NGA"]


def test_article_dois_skip_dataset_dois():
    assert S.article_dois('<a href="https://dx.doi.org/10.6019/PXD024627">10.6019/PXD024627</a>') == []
    assert S.article_dois('<a href="https://doi.org/10.3390/toxins18050221" target="_blank">') == ["10.3390/toxins18050221"]


def test_proteomexchange_guard_doi_merge_and_paging():
    ctx = oa.build_context()
    fake = Fake({("Nigeria", 1): {"datasets_title_list": COLS, "datasets": ROWS[:2]},
                 ("Nigeria", 2): {"datasets_title_list": COLS, "datasets": ROWS[2:]}})
    (label, sl, cands), = list(S.proteomexchange(fake, ctx, nigeria(ctx), page_size=2))
    assert label == "pxc:NGA" and sl == "all"
    by = {c["accession"]: c for c in cands}
    assert set(by) == {"PXD024627", "PXD064774", "PXD073787"}  # the Niger Delta dataset is not Nigerian by name
    assert by["PXD073787"]["doi"] == "10.3390/toxins18050221" and by["PXD073787"]["flags"] == []
    assert "doi" not in by["PXD024627"] and by["PXD024627"]["flags"] == ["dataset"]
    assert "proteomics" in by["PXD064774"]["guesses"]["omics_types"] and by["PXD064774"]["year"] == 2025
    nigeria_pages = [p["pageNumber"] for p in fake.calls if p and p["search"] == "Nigeria"]
    assert nigeria_pages == [1, 2, 3]  # stops at the first short page


def test_failed_search_is_not_marked_done():
    ctx = oa.build_context()
    assert list(S.proteomexchange(Fake(fail=True), ctx, nigeria(ctx))) == []
    assert list(S.ena(Fake(fail=True), ctx, [(2015, 2015)], nigeria(ctx))) == []


def test_ena_groups_runs_by_study():
    ctx = oa.build_context()
    rows = [
        {"study_accession": "PRJEB1", "study_title": "Gut microbiome of children in Ibadan", "first_public": "2019-05-02",
         "country": "Nigeria: Ibadan", "library_source": "METAGENOMIC", "instrument_platform": "ILLUMINA",
         "instrument_model": "Illumina MiSeq", "sequencing_location": "Wellcome Sanger Institute, United Kingdom",
         "center_name": "WSI", "scientific_name": "human gut metagenome"},
        {"study_accession": "PRJEB1", "study_title": "Gut microbiome of children in Ibadan", "first_public": "2019-04-01",
         "country": "Nigeria", "library_source": "TRANSCRIPTOMIC", "instrument_platform": "ILLUMINA",
         "instrument_model": "Illumina NovaSeq 6000", "sequencing_location": "", "center_name": "WSI",
         "scientific_name": "human gut metagenome"},
    ]
    (label, sl, cands), = list(S.ena(Fake(ena_rows=rows), ctx, [(2004, 2004), (2019, 2019)], nigeria(ctx)))
    assert label == "ena:NGA" and sl == "2019-2019"  # slices before 2005 are skipped
    c, = cands
    g = c["guesses"]
    assert c["accession"] == "PRJEB1" and c["year"] == 2019 and c["flags"] == ["dataset"]
    assert {"metagenomics", "transcriptomics"} <= set(g["omics_types"]) and "sequencing" in g["platforms"]
    assert g["sample_countries_mentioned"] == ["NGA"] and g["sequencing_countries"] == ["GBR"]


def test_ena_country_query_uses_insdc_names():
    ctx = oa.build_context()
    civ = next(c for c in ctx["countries"] if c["iso3"] == "CIV")
    assert S.ena_country_query(civ) == "(country=\"Côte d'Ivoire*\" OR country=\"Cote d'Ivoire*\")"
