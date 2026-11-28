"""Cases taken from the first dataset-linking run (27 Nov 2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import re  # noqa: E402

import harvest_openalex as oa  # noqa: E402
from pipeline import terms as T  # noqa: E402
from pipeline import triage_sheets as TS  # noqa: E402

ANIMAL = oa.ORGANISM_PATTERNS["animal"]


def test_organisms_from_titles():
    for t in ("Venom proteomic analysis of medically important Nigerian viper Echis ocellatus and Bitis arietans",
              "Proteomic analysis of three medically important Nigerian Naja (Naja haje, Naja katiensis and Naja nigricollis)",
              "Proteomic Investigation on Anopheles gambiae", "Serum proteome of the Egyptian rousette bat"):
        assert re.search(ANIMAL, t, re.I), t
    assert not re.search(ANIMAL, "Battery of tests in bathing water", re.I)


def test_species_names_are_not_countries():
    countries = [{"iso3": "EGY", "name": "Egypt"}, {"iso3": "GMB", "name": "Gambia"}]
    assert T.mentioned_countries("Serum proteome of the Egyptian rousette bat (Rousettus aegyptiacus)", countries) == []
    assert T.mentioned_countries("Gambian pouched rats detect tuberculosis", countries) == []
    assert T.mentioned_countries("Plasma proteomics of Egyptian rousette bats sampled in Egypt", countries) == ["EGY"]
    assert T.mentioned_countries("Metabolomics of Egyptian patients", countries) == ["EGY"]


def test_linked_dataset_raises_score():
    row = {"title": "Birth season shapes the infant metabolome in Tanzania", "guesses": {"sample_countries_mentioned": ["TZA"]}}
    base = TS.score(row, {"TZA"})
    row["guesses"]["linked_datasets"] = [{"repository": "PRIDE", "accession": "PXD000001"}]
    assert TS.score(row, {"TZA"}) == base + 10


def test_monkey_orange_is_a_plant():
    assert not re.search(ANIMAL, "metabolomic diversity among indigenous Southern African monkey orange (Strychnos spp.)", re.I)
    assert re.search(ANIMAL, "Plasma proteome of vervet monkeys", re.I)


def test_sequencing_only_with_linked_dataset():
    assert "transcriptomics" not in TS.MOLECULAR_OMICS and "proteomics" in TS.MOLECULAR_OMICS



def test_protocol_titles_not_auto_indexed():
    rx = TS.PROTOCOL_TITLE
    assert rx.search("An observational cohort study of dolutegravir in pregnancy: Study protocol")
    assert rx.search("Plasma metabolomics in Ghanaian children: a protocol")
    assert not rx.search("A standardised protocol-driven LC-MS metabolomics study of Ghanaian children")


def test_spectra_only_studies_go_to_a_curator():
    assert {"vibrational_spectroscopy"} <= TS.SPECTRA_ONLY
    assert not {"LC-MS", "vibrational_spectroscopy"} <= TS.SPECTRA_ONLY
