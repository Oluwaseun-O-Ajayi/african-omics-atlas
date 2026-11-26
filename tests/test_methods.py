"""Method vocabulary integrity, assay validation, completeness and text mining."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402
import methods  # noqa: E402
from pipeline import methods_mine as MM  # noqa: E402

VOC = json.loads((ROOT / "schema/vocab/methods.json").read_text(encoding="utf-8"))
TERMS = lib.load_terms()


def test_every_platform_has_a_family_and_every_applies_is_known():
    fam = {p for ps in VOC["platform_families"].values() for p in ps}
    assert set(TERMS["platforms"]) == fam
    for k, spec in VOC["fields"].items():
        if spec.get("applies", "all") != "all":
            assert set(spec["applies"]) <= set(TERMS["platforms"]), k
        if spec.get("omics"):
            assert set(spec["omics"]) <= set(TERMS["omics_types"]), k


def test_choice_fields_offer_other_and_values_are_unique():
    for k, spec in VOC["fields"].items():
        vals = [t["value"] for t in spec.get("terms", [])]
        assert len(vals) == len(set(vals)), k
        if spec.get("other") and vals:
            assert "other" in vals, k
    assert VOC["fields"]["platform"].get("other") and "other" in TERMS["platforms"]
    assert VOC["fields"]["omics_type"].get("other") and "other" in TERMS["omics_types"]
    assert VOC["fields"]["additional_methods"]["type"] == "text"


def test_psi_ms_accessions_are_resolved():
    for k, spec in VOC["fields"].items():
        for t in spec.get("terms", []):
            if t.get("cv_name"):
                assert t.get("cv", "").startswith("MS:"), (k, t["value"])


def test_validate_assay_rules():
    ok = {"omics_type": "metabolomics", "platform": "LC-MS", "evidence": "stated", "polarity": "both_separate",
          "ionization": ["esi"], "separation": "other", "separation_other": "Chiral LC"}
    assert methods.validate_assay(ok, 0) == []
    assert any("separation_other" in e for e in methods.validate_assay({**ok, "separation_other": ""}, 0))
    assert any("does not apply" in e for e in methods.validate_assay({**ok, "nmr_field_mhz": 600}, 0))
    assert any("none" in e for e in methods.validate_assay({**ok, "qc": ["none", "pooled_qc"]}, 0))
    other = {"omics_type": "other", "omics_type_other": "Exposomics", "platform": "other",
             "platform_other": "Nanopore", "evidence": "stated", "additional_methods": "Anything"}
    assert methods.validate_assay(other, 0) == []
    assert methods.validate_assay({**other, "platform_other": ""}, 0)
    raman = {"omics_type": "metabolomics", "platform": "vibrational_spectroscopy", "evidence": "stated",
             "spectroscopy_mode": ["raman"], "laser_wavelength_nm": 785, "spectral_range": "400-1800 cm-1"}
    assert methods.validate_assay(raman, 0) == []


def test_completeness_counts_applicable_items():
    rec = lib.load_record(lib.STUDIES_DIR / "AOA000001.yaml")
    c = methods.completeness(rec)
    assert 0 < c["percent"] <= 100 and c["filled"] <= c["total"]


def test_mining_lc_ms_metabolomics():
    t = ("Untargeted plasma metabolomics used a Q Exactive HF with UHPLC-MS/MS, electrospray ionization in positive and "
         "negative ionization mode, data-dependent acquisition, pooled QC samples, and MS-DIAL.")
    [a] = MM.mine(t)
    assert a["platform"] == "LC-MS" and a["evidence"] == "inferred"
    assert a["instrument_model"] == "Q Exactive HF" and a["instrument_vendor"] == "Thermo Fisher Scientific"
    assert a["polarity"] == "both_separate" and a["ionization"] == ["esi"] and a["acquisition"] == ["dda"]
    assert "MS-DIAL" in a["software"] and "pooled_qc" in a["qc"]


def test_mining_nmr_and_proteomics():
    [n] = MM.mine("Serum metabolomics by 1H NMR on a Bruker Avance III HD at 600 MHz; TopSpin and Chenomx.")
    assert n["platform"] == "NMR" and n["nmr_field_mhz"] == 600
    [p] = MM.mine("Label-free proteomics of tryptic digests on an Orbitrap Exploris 480 (nanoLC-MS/MS), DIA, 1% FDR.")
    assert p["quantification"] == ["label_free"] and p["acquisition"] == ["dia"] and p["fdr_percent"] == 1
    assert p["digestion_enzyme"] == ["trypsin"]


def test_mining_is_conservative():
    assert MM.mine("We reviewed the literature on malaria.") == []
    # Two omics types and two platforms cannot be paired from text alone.
    assert MM.mine("Proteomics by LC-MS/MS and metabolomics by NMR.") == []
    # With the record's lists as hints the pairing is restricted.
    out = MM.mine("Proteomics by LC-MS/MS and metabolomics by NMR.", omics_hint=["metabolomics"], platform_hint=["NMR"])
    assert [(a["omics_type"], a["platform"]) for a in out] == [("metabolomics", "NMR")]
    # Two separations for one single-choice field: left for the curator.
    [a] = MM.mine("Metabolomics by UHPLC-MS on HILIC and C18 columns.")
    assert "separation" not in a


def test_mining_optical_glycomics():
    out = {a["platform"]: a for a in MM.mine("N-glycans released with PNGase F, 2-AB labelled, by HILIC-FLD and xCGE-LIF (glycomics).")}
    assert out["LC-optical"]["optical_detection"] == ["fluorescence"] and out["LC-optical"]["fluorescent_label"] == "2ab"
    assert out["CE-LIF"]["optical_detection"] == ["lif"] and out["CE-LIF"]["separation"] == "cge"


def test_mining_sequencing():
    [a] = MM.mine("Gut microbiome profiling by 16S rRNA amplicon sequencing on an Illumina MiSeq.")
    assert (a["omics_type"], a["platform"]) == ("metagenomics", "sequencing")
    assert a["library_strategy"] == ["amplicon"] and a["sequencing_technology"] == "short_read"
