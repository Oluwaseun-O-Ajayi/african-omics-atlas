"""Assay (method) metadata: applicability rules, validation, reporting completeness and PSI-MS annotation.

All rules come from schema/vocab/methods.json, which is also what the deposit form is built from,
so the form, the validator, automatic extraction and the completeness score can never disagree.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402

STUDY_CHECKLIST = [
    ("sample_origin", "Countries where samples were collected"),
    ("study_design", "Study design"),
    ("sample_types", "Sample types"),
    ("sample_size", "Number of individuals"),
    ("measurement", "Where the instruments were"),
    ("data", "Data availability"),
    ("funding", "Funders"),
    ("assays", "At least one assay described"),
]


@lru_cache(maxsize=1)
def vocab() -> dict:
    return lib.load_json(lib.VOCAB_DIR / "methods.json")


@lru_cache(maxsize=1)
def instruments() -> dict:
    data = lib.load_json(lib.VOCAB_DIR / "instruments.json")["instruments"]
    by_model = {}
    for i in data:
        for n in [i["model"], *i.get("synonyms", [])]:
            by_model.setdefault(n.lower(), i)
    return {"list": data, "by_model": by_model, "vendors": sorted({i["vendor"] for i in data})}


def family(platform: str) -> str:
    for fam, plats in vocab()["platform_families"].items():
        if platform in plats:
            return fam
    return "other"


def applies(field: str, assay: dict) -> bool:
    spec = vocab()["fields"][field]
    if spec.get("internal"):
        return False
    a = spec.get("applies", "all")
    if a != "all" and assay.get("platform") not in a:
        return False
    if spec.get("omics") and assay.get("omics_type") not in spec["omics"]:
        return False
    return True


def allowed_values(field: str) -> set[str]:
    spec = vocab()["fields"][field]
    src = spec.get("source")
    if src == "terms.omics_types":
        return set(lib.load_terms()["omics_types"])
    if src == "terms.platforms":
        return set(lib.load_terms()["platforms"])
    if src == "instruments.vendors":
        return set(instruments()["vendors"]) | {"other"}
    return {t["value"] for t in spec.get("terms", [])}


def _filled(v) -> bool:
    return v not in (None, "", [], {})


def validate_assay(assay: dict, i: int) -> list[str]:
    errs = []
    F = vocab()["fields"]
    where = f"assays[{i}]"
    known = set(F) | {f"{k}_other" for k, s in F.items() if s.get("other")} | {"note"}
    for k in assay:
        if k not in known:
            errs.append(f"{where}: unknown field '{k}'")
    for req in ("omics_type", "platform", "evidence"):
        if not _filled(assay.get(req)):
            errs.append(f"{where}: '{req}' is required")
    for k, spec in F.items():
        v = assay.get(k)
        if not _filled(v):
            if _filled(assay.get(f"{k}_other")):
                errs.append(f"{where}: '{k}_other' is set but '{k}' is not 'other'")
            continue
        if not spec.get("internal") and k not in ("omics_type", "platform") and not applies(k, assay):
            errs.append(f"{where}: '{k}' does not apply to {assay.get('platform')} / {assay.get('omics_type')}")
        t = spec["type"]
        if t in ("choice", "multi"):
            vals = v if isinstance(v, list) else [v]
            if t == "choice" and isinstance(v, list):
                errs.append(f"{where}: '{k}' takes one value")
            if t == "multi" and not isinstance(v, list):
                errs.append(f"{where}: '{k}' must be a list")
            bad = [x for x in vals if x not in allowed_values(k)]
            if bad:
                errs.append(f"{where}: '{k}' has values not in the vocabulary: {bad}")
            if "other" in vals and not _filled(assay.get(f"{k}_other")):
                errs.append(f"{where}: '{k}' is 'other', so '{k}_other' must say what it is")
            if "other" not in vals and _filled(assay.get(f"{k}_other")):
                errs.append(f"{where}: '{k}_other' is set but '{k}' does not include 'other'")
            if t == "multi" and "none" in vals and len(vals) > 1:
                errs.append(f"{where}: '{k}' cannot combine 'none' with other values")
        elif t == "integer" and (not isinstance(v, int) or isinstance(v, bool) or v < 0):
            errs.append(f"{where}: '{k}' must be a whole number")
        elif t == "number" and (not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0):
            errs.append(f"{where}: '{k}' must be a number")
        elif t == "list" and (not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v)):
            errs.append(f"{where}: '{k}' must be a list of names")
        elif t == "text" and not isinstance(v, str):
            errs.append(f"{where}: '{k}' must be text")
    if assay.get("protocol_doi") and not str(assay["protocol_doi"]).startswith("10."):
        errs.append(f"{where}: protocol_doi must be a DOI starting with 10.")
    if assay.get("nmr_field_mhz") and not 40 <= assay["nmr_field_mhz"] <= 1300:
        errs.append(f"{where}: nmr_field_mhz {assay['nmr_field_mhz']} is outside 40-1300 MHz")
    if assay.get("fdr_percent") is not None and isinstance(assay.get("fdr_percent"), (int, float)) and assay["fdr_percent"] > 20:
        errs.append(f"{where}: fdr_percent above 20 is not plausible; give the percentage (1 for 1%)")
    return errs


def check_items(assay: dict) -> list[tuple[str, str]]:
    """(field, question) pairs that count towards completeness for this assay."""
    F = vocab()["fields"]
    seen, out = set(), []
    for k, spec in F.items():
        if spec.get("check") and applies(k, assay):
            key = spec.get("check_label", k)
            if key in seen:
                continue
            seen.add(key)
            out.append((key, spec["question"] if key == k else "Instrument"))
    return out


def completeness(record: dict) -> dict:
    """Share of the reporting checklist that the record fills, with what is missing."""
    filled, missing = 0, []
    for key, label in STUDY_CHECKLIST:
        v = record.get(key)
        ok = False
        if key == "sample_origin":
            ok = bool((v or {}).get("countries"))
        elif key == "sample_size":
            ok = bool((v or {}).get("total")) or bool((v or {}).get("detail"))
        elif key in ("measurement", "funding"):
            ok = bool(v) and v.get("evidence") not in ("not_reviewed", None)
        elif key == "data":
            ok = bool(v) and v.get("status") not in ("not_reviewed", None)
        else:
            ok = _filled(v)
        filled += ok
        if not ok:
            missing.append(label)
    total = len(STUDY_CHECKLIST)
    for i, a in enumerate(record.get("assays") or []):
        for key, label in check_items(a):
            total += 1
            v = a.get("instrument_model") or a.get("instrument_vendor") if key == "instrument" else a.get(key)
            if _filled(v):
                filled += 1
            else:
                missing.append(f"Assay {i + 1}: {label}")
    return {"percent": round(100 * filled / total) if total else 0, "filled": filled, "total": total, "missing": missing}


def annotate(assay: dict) -> dict:
    """Export view of an assay with labels and PSI-MS accessions for interoperability."""
    F = vocab()["fields"]
    out = {}
    for k, v in assay.items():
        spec = F.get(k)
        if not spec or k.endswith("_other"):
            continue
        if spec["type"] in ("choice", "multi") and spec.get("terms"):
            terms = {t["value"]: t for t in spec["terms"]}
            vals = v if isinstance(v, list) else [v]
            out[k] = [{"value": x, "label": (assay.get(f"{k}_other") if x == "other" else terms.get(x, {}).get("label", x)),
                       **({"cv": terms[x]["cv"]} if x in terms and terms[x].get("cv") else {})} for x in vals]
        elif k == "instrument_model":
            hit = instruments()["by_model"].get(str(v).lower())
            out[k] = {"value": v, **({"cv": hit["cv"]} if hit and hit.get("cv") else {})}
        else:
            out[k] = v
    return out


def facets(record: dict) -> dict[str, list[str]]:
    """Flat filter values for the website, across all assays."""
    f: dict[str, set] = {}
    for a in record.get("assays") or []:
        for k in ("platform", "separation", "ionization", "polarity", "mass_analyzer", "ion_mobility", "acquisition",
                  "quantification", "identification_level", "instrument_vendor", "nmr_experiments", "digestion_enzyme",
                  "glycan_derivatization", "lipid_extraction"):
            v = a.get(k)
            for x in (v if isinstance(v, list) else [v] if v else []):
                f.setdefault(k, set()).add(x)
        if a.get("instrument_model"):
            f.setdefault("instrument_model", set()).add(a["instrument_model"])
        for s in a.get("software") or []:
            f.setdefault("software", set()).add(s)
    return {k: sorted(v) for k, v in f.items()}
