"""Text-mine method details (platform, instrument, ionization, polarity, acquisition, quantification,
separation, NMR field, enzymes, software, QC) from an abstract or a Methods section.

Output is a list of assay dicts in the schema's shape with evidence 'inferred'. Rules are
conservative: a field is filled only when the wording is specific, and every assay is checked
with methods.validate_assay before it is returned. Curators confirm inferred values at verification.
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atlas_lib as lib  # noqa: E402
import methods  # noqa: E402

D = r"[-‐–\s]?"  # hyphen variants or space

PLATFORM_PATTERNS = {
    "LC-MS": rf"\b(?:U?HPLC|UPLC|nano{D}?LC|LC){D}(?:ESI{D})?(?:Q{D}?TOF{D}|QqQ{D}|HRMS|MS)(?:/MS)?\b|liquid chromatography[^.;]{{0,60}}mass spectrometry",
    "GC-MS": rf"\bGC(?:\s?[×x]\s?GC)?{D}(?:TOF{D})?MS\b|gas chromatography[^.;]{{0,60}}mass spectrometry",
    "CE-MS": rf"\bCE{D}(?:ESI{D})?MS\b|capillary electrophoresis[^.;]{{0,40}}mass spectrometry",
    "MALDI-MS": r"\bMALDI\b|matrix[- ]assisted laser desorption",
    "DI-MS": r"\bdirect[- ]infusion\b|\bflow[- ]injection (?:analysis|mass)|\bFIA[- ]MS\b",
    "IM-MS": r"\bion mobility\b|\bTIMS\b|\bFAIMS\b|\bTWIMS\b|\bIM-MS\b",
    "ICP-MS": rf"\bICP{D}(?:Q{D}|SF{D})?MS\b|inductively coupled plasma[^.;]{{0,20}}mass spectrometry",
    "ambient-MS": r"\bDESI\b|desorption electrospray|\bDART\b|direct analysis in real time|\bREIMS\b|paper spray",
    "NMR": r"\bNMR\b|nuclear magnetic resonance",
    "LC-optical": rf"\b(?:U?HPLC|UPLC){D}(?:FLD|FLR|UV|DAD|PDA|ELSD|CAD)\b|\bHILIC{D}FLD\b",
    "CE-LIF": rf"\bx?CGE{D}LIF\b|\bCE{D}LIF\b|\bxCGE\b",
    "vibrational_spectroscopy": r"\bFT{D}?IR\b|\bATR{D}FTIR\b|Fourier[- ]transform infrared|\bRaman spectroscop|\bSERS\b",
    "microarray": r"\blectin (?:micro)?array|\bglycan (?:micro)?array|\bprotein microarray|\bRPPA\b|reverse[- ]phase protein array",
    "mass_cytometry": r"\bCyTOF\b|\bmass cytometry\b",
    "affinity_proteomics": r"\bOlink\b|\bSomaScan\b|\bSOMAscan\b|proximity extension assay|\bNULISA\b",
    "sequencing": r"\bIllumina\b|\bNovaSeq\b|\bHiSeq\b|\bMiSeq\b|\bNextSeq\b|\bnanopore sequencing|\bMinION\b|\bPromethION\b|\bPacBio\b|\bRNA-?seq\b|whole[- ](?:genome|exome) sequencing|\b16S rRNA (?:gene )?(?:amplicon )?sequencing|shotgun metagenomic",
    "gel_based": r"\btwo[- ]dimensional (?:gel )?electrophoresis\b|\b2[- ]?DE\b|\b2D[- ]PAGE\b|\bDIGE\b",
}

OMICS_PATTERNS = {
    "proteomics": r"\bproteom\w*|\bphosphoproteom\w*|\bprotéom\w*|\bproteôm\w*",
    "metabolomics": r"\bmetabolom\w*|\bmetabonom\w*|\bmétabolom\w*|\bmetabolôm\w*|metabolite profiling|metabolic profiling",
    "lipidomics": r"\blipidom\w*|\blipidôm\w*|lipid profiling",
    "glycomics": r"\bglycom\w*|\bN-glycan|\bO-glycan|glycan profil\w*",
    "glycoproteomics": r"\bglycoproteom\w*|\bglycopeptide",
    "peptidomics": r"\bpeptidom\w*",
    "metallomics": r"\bmetallom\w*|\bionom\w*",
    "genomics": r"whole[- ](?:genome|exome) sequencing|\bgenome[- ]wide association|\bGWAS\b",
    "transcriptomics": r"\btranscriptom\w*|\bRNA-?seq\b",
    "epigenomics": r"\bepigenom\w*|\bmethylom\w*|DNA methylation profil",
    "metagenomics": r"\bmetagenom\w*|\bmicrobiom\w*|\b16S rRNA",
}

FIELD_PATTERNS = {
    "ionization": {
        "nano_esi": r"nano[- ]?(?:electrospray|ESI)\b",
        "esi": r"\b[Ee]lectrospray\b|\bESI\b",
        "apci": r"\bAPCI\b|atmospheric pressure chemical ionization",
        "appi": r"\bAPPI\b|atmospheric pressure photoionization",
        "maldi": r"\bMALDI\b",
        "ei": r"electron (?:impact|ionization)\b",
        "icp": r"\bICP{D}?MS\b|inductively coupled plasma".replace("{D}", D),
        "desi": r"\bDESI\b|desorption electrospray",
        "dart": r"\bDART\b",
        "reims": r"\bREIMS\b",
    },
    "acquisition": {
        "dda": r"data[- ]dependent|\bDDA\b",
        "dia": r"data[- ]independent|\bDIA\b|\bSWATH\b|\bMS\^?E\b",
        "srm_mrm": r"\bMRM\b|\bSRM\b|multiple reaction monitoring|selected reaction monitoring",
        "prm": r"\bPRM\b|parallel reaction monitoring",
    },
    "quantification": {
        "tmt": r"\bTMT\b|tandem mass tag",
        "itraq": r"\biTRAQ\b",
        "silac": r"\bSILAC\b",
        "label_free": r"label[- ]free",
        "spectral_counting": r"spectral count",
    },
    "separation": {
        "hilic": r"\bHILIC\b|hydrophilic interaction",
        "pgc": r"porous graphiti[sz]ed carbon|\bPGC\b",
        "rplc": r"reversed?[- ]phase|\bC18\b|\bC8\b",
        "gcxgc": r"\bGC\s?[×x]\s?GC\b|comprehensive two[- ]dimensional gas",
        "cge": r"\bx?CGE\b|capillary gel electrophoresis",
    },
    "digestion_enzyme": {
        "trypsin": r"\btrypsin\b|\btryptic\b",
        "lys_c": r"\bLys-?C\b",
        "glu_c": r"\bGlu-?C\b",
        "chymotrypsin": r"\bchymotryp",
    },
    "sequencing_technology": {
        "short_read": r"\bIllumina\b|\bNovaSeq\b|\bHiSeq\b|\bMiSeq\b|\bNextSeq\b|\bDNBSEQ\b|\bBGISEQ\b",
        "nanopore": r"\bnanopore\b|\bMinION\b|\bGridION\b|\bPromethION\b",
        "pacbio": r"\bPacBio\b|\bSMRT\b",
        "ion_semiconductor": r"\bIon Torrent\b",
    },
    "library_strategy": {
        "wgs": r"whole[- ]genome sequencing",
        "wes": r"whole[- ]exome sequencing|\bexome sequencing",
        "rna_seq": r"\bRNA-?seq\b",
        "sc_rna_seq": r"single[- ](?:cell|nucleus) RNA|\bscRNA-?seq|\bsnRNA-?seq",
        "amplicon": r"\b16S rRNA|\b18S rRNA|\bITS(?:1|2)? (?:region|amplicon)|\bamplicon sequencing",
        "shotgun_metagenomics": r"shotgun metagenom",
        "bisulfite": r"bisulfite sequencing|\bWGBS\b|\bRRBS\b",
        "atac_seq": r"\bATAC-?seq\b",
        "chip_seq": r"\bChIP-?seq\b",
    },
    "glycan_release": {
        "pngase_f": r"\bPNGase ?F\b",
        "endo_h": r"\bEndo ?H\b",
        "beta_elimination": r"(?:reductive )?(?:β|beta)[- ]elimination",
    },
    "optical_detection": {
        "fluorescence": r"\bFLD\b|\bFLR\b|fluorescence detect",
        "lif": r"\bLIF\b|laser[- ]induced fluorescence",
        "uv_dad": r"\bDAD\b|\bPDA\b|diode[- ]array|\bUV detect",
        "elsd": r"\bELSD\b|evaporative light scattering",
        "cad": r"\bCAD\b|charged aerosol",
    },
    "fluorescent_label": {
        "2ab": r"\b2-?AB\b|2-aminobenzamide",
        "2aa": r"\b2-?AA\b|2-aminobenzoic acid",
        "procainamide": r"\bprocainamide",
        "rapifluor": r"RapiFluor",
        "instantpc": r"InstantPC",
        "apts": r"\bAPTS\b",
    },
    "qc": {
        "pooled_qc": r"pooled (?:quality control|QC)\b|\bQC samples?\b",
        "internal_standards": r"internal standards?\b",
        "process_blank": r"(?:extraction|procedural|process) blanks?\b",
        "randomized": r"randomi[sz]ed (?:order|injection|run|sequence)",
    },
}

SOFTWARE = ["MaxQuant", "Proteome Discoverer", "Mascot", "Skyline", "MS-DIAL", "XCMS", "MZmine", "Compound Discoverer",
            "Progenesis QI", "MetaboAnalyst", "SIMCA", "Chenomx", "TopSpin", "MestReNova", "Spectronaut", "DIA-NN",
            "PEAKS", "Byonic", "GlycoWorkbench", "LipidSearch", "MassHunter", "Xcalibur", "MarkerLynx", "UNIFI",
            "FragPipe", "MSFragger", "Perseus", "Scaffold", "OpenMS", "GNPS", "SIRIUS", "MultiQuant", "TraceFinder",
            "MS-FINDER", "AMDIS", "ChromaTOF", "GlycReSoft", "pGlyco", "Byos", "LipidXplorer", "Lipostar", "OPUS"]

MS_FIELDS = {"ionization", "acquisition", "separation"}


@lru_cache(maxsize=1)
def _instrument_index() -> list[tuple[re.Pattern, dict]]:
    out = []
    for i in lib.load_json(lib.VOCAB_DIR / "instruments.json")["instruments"]:
        for name in [i["model"], *i.get("synonyms", [])]:
            n = re.sub(r"\s*\((?:NMR|FTIR|Raman|CyTOF|ICP-MS|CE|PEA|xCGE-LIF|lectin microarray|imaging mass cytometry|run on MS)\)$", "", name).strip()
            # Only distinctive names: at least 5 characters and a digit or an internal capital.
            if len(n) < 5 or not re.search(r"\d|[a-z][A-Z]|[A-Z]{2}", n):
                continue
            out.append((re.compile(r"(?<![\w-])" + re.escape(n).replace(r"\ ", r"[\s-]?") + r"(?![\w])", re.I), i))
    out.sort(key=lambda x: -len(x[0].pattern))
    return out


def _hits(text: str, patterns: dict[str, str]) -> list[str]:
    return [k for k, p in patterns.items() if p and re.search(p, text, re.I if k not in ("esi",) else 0)]


def detect_platforms(text: str) -> list[str]:
    found = [k for k, p in PLATFORM_PATTERNS.items() if re.search(p, text, re.I)]
    if "LC-optical" in found and "LC-MS" in found:
        pass  # both may be used (for example HILIC-FLD and LC-MS of glycans)
    return found


def detect_omics(text: str) -> list[str]:
    found = [k for k, p in OMICS_PATTERNS.items() if re.search(p, text, re.I)]
    if "glycoproteomics" in found and "proteomics" in found and not re.search(r"\bproteom", text.replace("glycoproteom", ""), re.I):
        found.remove("proteomics")
    return found


def instrument(text: str):
    for pat, i in _instrument_index():
        if pat.search(text):
            return i
    return None


def polarity(text: str) -> str | None:
    if re.search(r"polarity switching|fast polarity|switching between positive and negative", text, re.I):
        return "switching"
    if re.search(r"(?:both )?positive and negative (?:ion|ionization|ionisation|electrospray|mode|polarit)", text, re.I):
        return "both_separate"
    pos = re.search(r"positive[- ](?:ion|ionization|ionisation|electrospray|mode)|\bESI\s?\(?\+\)?(?=[\s,.;)])|\(\+\)[- ]?ESI", text, re.I)
    neg = re.search(r"negative[- ](?:ion|ionization|ionisation|electrospray|mode)|\bESI\s?\(?[-−]\)?(?=[\s,.;)])|\([-−]\)[- ]?ESI", text, re.I)
    if pos and neg:
        return "both_separate"
    return "positive" if pos else "negative" if neg else None


def nmr_field(text: str):
    for m in re.finditer(r"(\d{2,4}(?:\.\d+)?)\s?MHz", text):
        v = float(m.group(1))
        if 40 <= v <= 1300:
            return int(v) if v.is_integer() else v
    return None


def fdr(text: str):
    m = re.search(r"(\d+(?:\.\d+)?)\s?%\s?(?:false discovery rate|FDR)|FDR\s?(?:of|<|≤|at|=)?\s?(\d+(?:\.\d+)?)\s?%", text, re.I)
    if m:
        v = float(m.group(1) or m.group(2))
        return int(v) if v.is_integer() else v
    m = re.search(r"FDR\s?(?:of|<|≤|at|=)\s?0\.(\d+)", text, re.I)
    return float("0." + m.group(1)) * 100 if m else None


def software(text: str) -> list[str]:
    return [s for s in SOFTWARE if re.search(r"(?<![\w-])" + re.escape(s) + r"(?![\w-])", text)]


def mine(text: str, omics_hint: list[str] | None = None, platform_hint: list[str] | None = None) -> list[dict]:
    """Return inferred assays. Hints (from the record) restrict and pair omics types and platforms."""
    text = re.sub(r"\s+", " ", text or "")
    if not text.strip():
        return []
    plats = [p for p in detect_platforms(text) if not platform_hint or p in platform_hint] or list(platform_hint or [])
    omics = [o for o in detect_omics(text) if not omics_hint or o in omics_hint] or list(omics_hint or [])
    if not plats or not omics:
        return []
    # Pairing: one omics type -> every platform; one platform -> every omics type; otherwise ambiguous.
    if len(omics) == 1:
        pairs = [(omics[0], p) for p in plats]
    elif len(plats) == 1:
        pairs = [(o, plats[0]) for o in omics]
    else:
        return []
    fams = {p: methods.family(p) for p in plats}
    shared = {}
    for field, pats in FIELD_PATTERNS.items():
        vals = _hits(text, pats)
        if field == "ionization" and "nano_esi" in vals and "esi" in vals:
            vals.remove("esi")
        if vals:
            shared[field] = vals
    inst = instrument(text)
    pol = polarity(text)
    sw = software(text)
    out = []
    for o, p in pairs:
        a = {"omics_type": o, "platform": p, "evidence": "inferred"}
        for field, vals in shared.items():
            spec = methods.vocab()["fields"][field]
            if field == "separation":
                if p == "GC-MS":
                    vals = ["gcxgc"] if "gcxgc" in vals else ["gc"]
                elif p == "CE-MS":
                    vals = ["ce"]
                elif p == "CE-LIF":
                    vals = ["cge"] if "cge" in vals else ["ce"]
                else:
                    vals = [v for v in vals if v not in ("gcxgc", "cge")]
                if not vals:
                    continue
            if field == "optical_detection":
                vals = ["lif"] if p == "CE-LIF" else [v for v in vals if v != "lif"]
                if not vals:
                    continue
            if spec["type"] != "multi" and len(vals) > 1:
                continue  # several candidates for a single-choice field: leave it for the curator
            a[field] = vals if spec["type"] == "multi" else vals[0]
        if inst and fams[p] in ("ms", "nmr", "affinity", "cytometry", "vibrational", "optical_separation", "array", "sequencing"):
            vendor_ok = inst["vendor"] in methods.instruments()["vendors"]
            if vendor_ok:
                a["instrument_vendor"] = inst["vendor"]
            a["instrument_model"] = re.sub(r"\s*\([^)]*\)$", "", inst["model"]) if inst.get("atlas_defined") else inst["model"]
        if pol:
            a["polarity"] = pol
        if p == "NMR":
            f = nmr_field(text)
            if f:
                a["nmr_field_mhz"] = f
        f = fdr(text)
        if f is not None:
            a["fdr_percent"] = f
        if sw:
            a["software"] = sw
        # keep only fields that apply to this platform and omics type, then validate
        a = {k: v for k, v in a.items() if k in ("omics_type", "platform", "evidence") or methods.applies(k, a)}
        for _ in range(3):
            errs = methods.validate_assay(a, 0)
            if not errs:
                break
            for e in errs:
                m = re.search(r"'(\w+)'", e)
                if m and m.group(1) not in ("omics_type", "platform", "evidence"):
                    a.pop(m.group(1), None)
        if not methods.validate_assay(a, 0):
            out.append(a)
    return out
