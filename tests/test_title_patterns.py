"""Metabolite-profiling titles, and titles with publisher markup."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import re  # noqa: E402

import atlas_lib as lib  # noqa: E402
import harvest_openalex as oa  # noqa: E402

META = oa.OMICS_PATTERNS["metabolomics"]


def test_metabolite_profiling_variants():
    for t in ("Valorization of mango kernel waste via GC/MS metabolites profiling",
              "Metabolite‐Profiling and DNA-Fingerprinting of Zygophyllaceae",
              "Genotype x Environment Shapes Fig Seed Oil Metabolic Fingerprinting",
              "Untargeted metabolite analysis of plasma", "Serum metabolomics in Ghana"):
        assert re.search(META, t, re.I), t


def test_not_metabolomics():
    for t in ("Metabolic syndrome among adults in Lagos", "Antimicrobial secondary metabolites from Streptomyces",
              "Isolation of an endophytic Mucor and its metabolites"):
        assert not re.search(META, t, re.I), t


def test_clean_title():
    assert lib.clean_title("<i>Turbina oblongata</i> Protects &amp; Heals") == "Turbina oblongata Protects & Heals"
    assert lib.clean_title("CO<sub>2</sub> and Na<SUP>+</SUP>") == "CO2 and Na+"
    assert lib.clean_title("Plain title") == "Plain title"
