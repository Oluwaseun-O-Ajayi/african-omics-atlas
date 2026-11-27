#!/usr/bin/env python3
"""OpenAlex parsing helpers used by the pipeline (scripts/run_pipeline.py).

Turns OpenAlex work records into candidates: ordered affiliation countries per author
(from OpenAlex institution records, falling back to the country named in the raw
affiliation string), corresponding authors, and field suggestions from title and abstract.
Abstracts are read only to suggest values and are never written to disk.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402

API = "https://api.openalex.org/works"
SELECT = ("id,doi,ids,display_name,publication_year,type,primary_location,"
          "authorships,abstract_inverted_index")
OMICS_TERMS = ["proteomics", "proteomic", "metabolomics", "metabolomic", "lipidomics",
               "lipidomic", "glycomics", "glycomic", "glycoproteomics", "glycoproteomic",
               "peptidomics", "peptidomic"]
OMICS_SEARCH = "(" + " OR ".join(OMICS_TERMS) + ")"

# Extra search names for countries whose common English names differ from the ISO name.
COUNTRY_ALIASES = {
    "CIV": ["Ivory Coast", "Cote d'Ivoire"],
    "COD": ["DR Congo", "Democratic Republic of Congo"],
    "COG": ["Congo-Brazzaville"],
    "CPV": ["Cape Verde"],
    "GMB": ["Gambia"],
    "SWZ": ["Swaziland"],
    "STP": ["Sao Tome"],
    "TZA": ["Zanzibar"],
}

# ------------------------------------------------------------- field guessing

OMICS_PATTERNS = {
    "glycoproteomics": r"glycoproteom",
    "glycomics": r"glycom(e|ic)|\bN-glycan|\bO-glycan|released glycan",
    "lipidomics": r"lipidom|lipoprotein subclass|liposcale",
    "peptidomics": r"peptidom",
    "proteomics": r"proteom",
    # [\s\W]* also takes the non-ASCII hyphens some publishers use (Metabolite‐Profiling).
    "metabolomics": r"metabolom|metabonom|metabolites?[\s\W_]*(?:profil|fingerprint)|metabolic[\s\W_]*(?:profil|fingerprint)|untargeted metabolite",
    "metallomics": r"metallom|ionom",
}
PLATFORM_PATTERNS = {
    "NMR": r"\bNMR\b|nuclear magnetic resonance",
    "LC-MS": r"\b(U?H?P?LC|UPLC|UHPLC|nano-?LC)[\s/–-]*(Q-?TOF[\s/–-]*)?MS|liquid chromatography[\s-]+(?:\w+[\s-]+){0,3}mass spectrometry|Orbitrap|Q-?TOF|Q-?Exactive",
    "GC-MS": r"\bGC[\s/–×x-]*(GC[\s/–-]*)?(TOF[\s/–-]*)?MS\b|gas chromatography",
    "MALDI-MS": r"MALDI",
    "CE-MS": r"\bCE[\s–-]*MS\b|capillary electrophoresis[\s-]+mass",
    "IM-MS": r"ion mobility|\bTIMS\b|TWIMS|\bIMS\b",
    "affinity_proteomics": r"Olink|SomaScan|proximity extension",
    "gel_based": r"\b2-?DE\b|two-dimensional gel|2D[\s-]gel|\bDIGE\b",
    "ICP-MS": r"\bICP[\s-]*(?:Q[\s-]*|SF[\s-]*|TQ[\s-]*)?MS\b|inductively coupled plasma[\s-]+(?:\w+[\s-]+){0,2}mass spectrometry",
    "DI-MS": r"direct[\s-]infusion|flow[\s-]injection (?:analysis|mass|high)|\bFIA[\s-]*MS\b|\bDI[\s-]*MS\b",
    "ambient-MS": r"\bDESI\b|\bREIMS\b|\bDART[\s-]*(?:MS|mass)|direct analysis in real time|paper[\s-]spray",
    "LC-optical": r"\bHPLC[\s/-]*(?:UV|DAD|PDA|FLD)\b|diode[\s-]array detect|HILIC[\s-]*FLD|evaporative light[\s-]scattering|charged aerosol detect",
    "CE-LIF": r"\bCE[\s-]*LIF\b|laser[\s-]induced fluorescence|\bxCGE\b",
    "vibrational_spectroscopy": r"\bFTIR\b|\bATR[\s-]*IR\b|infrared spectroscop|\bRaman (?:spectr|microscop|imag)|\bSERS\b",
    "microarray": r"lectin (?:micro)?array|glycan (?:micro)?array|protein microarray|antibody (?:micro)?array|reverse[\s-]phase protein (?:micro)?array|\bRPPA\b",
    "mass_cytometry": r"\bCyTOF\b|mass cytometry",
}
ORGANISM_PATTERNS = {
    "human": r"\bpatients?\b|participants?|\bwomen\b|\bmen\b|children|infants?|volunteers|\bhuman\b|cohort|pregnan",
    "animal": r"\bmice\b|\bmouse\b|\brats?\b|cattle|\bcows?\b|goats?|sheep|\bdogs?\b|chickens?|poultry|\bfish\b|mosquito|tsetse|\bticks?\b|camels?|\bpigs?\b|wildlife|hyena"
              r"|\bsnakes?\b|venoms?\b|\bvipers?\b|\bcobras?\b|\bNaja\b|\bEchis\b|\bBitis\b|scorpions?|\bAnopheles\b|\bAedes\b|\bCulex\b"
              r"|\bsnails?\b|\bbats?\b|primates?|monkeys?(?! (?:oranges?|bread|puzzle|nuts?|apples?|pods?))\b|baboons?|chimpanzees?|\binsects?\b|\bbees?\b|\blocusts?\b|\bcrocodiles?\b",
    "plant": r"\bplants?\b|leaf|leaves|\bseeds?\b|cultivars?|\broots?\b|cassava|maize|sorghum|cowpea|\byam\b|cocoa|\bkola\b|medicinal plant",
    "microbe": r"bacteri|\bstrains?\b|plasmodium|mycobacteri|fung(i|al)|yeast|trypanosom|leishmania|\bvirus\b|isolates?",
    "food": r"\bfermented\b|beverage|\bfood\b|\bmilk products?\b|\bhoney\b",
    "environmental": r"\bsoil\b|sediment|wastewater|river water|groundwater",
}
REVIEW_PATTERN = r"\breview\b|\boverview\b|\bperspective\b|meta-analysis|systematic|state of the art|\bprospects\b"


def reconstruct_abstract(inverted: dict | None) -> str:
    if not inverted:
        return ""
    positions = [(pos, word) for word, idxs in inverted.items() for pos in idxs]
    return " ".join(word for _, word in sorted(positions))


# Patterns that stop shorter names matching inside longer ones
# (Niger in Nigeria/Nigerian, Guinea in Guinea-Bissau, Sudan in South Sudan).
COUNTRY_GUARDS = {
    "NER": r"\bNiger(?!ia)(?:ien|iens)?\b(?![- ]Delta)",
    "GIN": r"(?<!Equatorial )(?<!New )\bGuinea(?!-Bissau)(?:n|ns)?\b",
    "SDN": r"(?<!South )\bSudan(?:ese)?\b",
}


def country_regex(iso3: str, names: list[str]) -> re.Pattern:
    if iso3 in COUNTRY_GUARDS:
        return re.compile(COUNTRY_GUARDS[iso3])
    alts = "|".join(re.escape(n) for n in names)
    return re.compile(r"\b(?:" + alts + r")(?:n|ns|an|ans|ian|ians|ese)?\b")


def guess_fields(text: str, african_names: dict[str, list[str]]) -> dict:
    omics = [k for k, pat in OMICS_PATTERNS.items() if re.search(pat, text, re.I)]
    if "glycoproteomics" in omics and "proteomics" in omics and not re.search(r"(?<!glyco)proteom", text, re.I):
        omics.remove("proteomics")
    platforms = [k for k, pat in PLATFORM_PATTERNS.items() if re.search(pat, text, re.I)]
    scores = {k: len(re.findall(pat, text, re.I)) for k, pat in ORGANISM_PATTERNS.items()}
    organism = max(scores, key=scores.get) if any(scores.values()) else None
    from pipeline import terms as _T
    plain = _T.strip_species_names(text)
    countries = [iso3 for iso3, names in african_names.items() if country_regex(iso3, names).search(plain)]
    return {"omics_types": omics, "platforms": platforms, "organism_group": organism,
            "sample_countries_mentioned": countries}


# ------------------------------------------------------------ authorship parse

def _iso3(iso2: str | None, iso2_to_3: dict[str, str]) -> str | None:
    return iso2_to_3.get((iso2 or "").upper()) if iso2 else None


def country_from_text(raw: str, name_to_iso3: dict[str, str]) -> str | None:
    """Country named last in an affiliation string (addresses end with the country)."""
    best, best_pos = None, -1
    for name, code in name_to_iso3.items():  # longest names first
        for m in re.finditer(r"\b" + re.escape(name) + r"\b", raw):
            if m.start() > best_pos and not any(
                    m.start() >= s and m.end() <= e for s, e in _spans(raw, name_to_iso3, name)):
                best, best_pos = code, m.start()
    return best


def _spans(raw: str, name_to_iso3: dict[str, str], shorter: str):
    """Spans of longer country names that contain `shorter` (Guinea inside Guinea-Bissau)."""
    for name in name_to_iso3:
        if len(name) > len(shorter) and shorter in name:
            for m in re.finditer(re.escape(name), raw):
                yield m.start(), m.end()


def person_from_authorship(au: dict, iso2_to_3: dict[str, str], name_to_iso3: dict[str, str]) -> dict:
    """Ordered affiliation countries for one author; the first is the primary affiliation."""
    inst_country = {i.get("id"): i.get("country_code") for i in au.get("institutions") or []}
    countries: list[str] = []

    def add(code):
        if code and code not in countries:
            countries.append(code)

    for aff in au.get("affiliations") or []:
        found = False
        for iid in aff.get("institution_ids") or []:
            code = _iso3(inst_country.get(iid), iso2_to_3)
            if code:
                add(code)
                found = True
        if not found:
            add(country_from_text(aff.get("raw_affiliation_string") or "", name_to_iso3))
    if not countries:
        for cc in au.get("countries") or []:
            add(_iso3(cc, iso2_to_3))
    institution = next((i.get("display_name") for i in au.get("institutions") or [] if i.get("display_name")), None)
    person = {"name": (au.get("author") or {}).get("display_name") or au.get("raw_author_name") or "Unknown",
              "countries": countries}
    orcid = ((au.get("author") or {}).get("orcid") or "").rsplit("/", 1)[-1]
    if re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcid):
        person["orcid"] = orcid
    if institution:
        person["institution"] = institution
    return person


def work_to_candidate(work: dict, ctx: dict, query_label: str) -> dict:
    authorships = work.get("authorships") or []
    people = [person_from_authorship(a, ctx["iso2_to_3"], ctx["name_to_iso3"]) for a in authorships]
    ids = work.get("ids") or {}
    doi = (work.get("doi") or "").replace("https://doi.org/", "") or None
    pmid = (ids.get("pmid") or "").rsplit("/", 1)[-1] or None
    pmcid = (ids.get("pmcid") or "").rsplit("/", 1)[-1] or None
    if pmcid and not pmcid.startswith("PMC"):
        pmcid = "PMC" + pmcid
    loc = work.get("primary_location") or {}
    source = loc.get("source") or {}
    title = work.get("display_name") or ""
    text = title + " " + reconstruct_abstract(work.get("abstract_inverted_index"))
    flags = []
    if re.search(REVIEW_PATTERN, title, re.I):
        flags.append("possible_review")
    if source.get("type") == "repository":
        flags.append("repository_or_preprint")
    if not work.get("abstract_inverted_index"):
        flags.append("no_abstract")
    africa = ctx["africa"]
    return {
        "openalex": (work.get("id") or "").rsplit("/", 1)[-1],
        "doi": doi, "pmid": pmid, "pmcid": pmcid,
        "title": title, "year": work.get("publication_year"),
        "journal": source.get("display_name"), "openalex_type": work.get("type"),
        "first_author": people[0] if people else None,
        "senior_author": people[-1] if people else None,
        "corresponding_authors": [p for p, a in zip(people, authorships) if a.get("is_corresponding")],
        "author_count": len(people),
        "authors_with_african_affiliation": sum(1 for p in people if p["countries"] and p["countries"][0] in africa),
        "guesses": guess_fields(text, ctx["african_names"]),
        "flags": flags,
        "matched_queries": [query_label],
        "harvested": dt.date.today().isoformat(),
    }



def build_context() -> dict:
    countries = lib.load_countries()
    iso2_to_3 = {c["iso2"]: c["iso3"] for c in countries}
    import pycountry
    for c in pycountry.countries:
        iso2_to_3.setdefault(c.alpha_2, c.alpha_3)
    african_names = {c["iso3"]: [c["name"], *COUNTRY_ALIASES.get(c["iso3"], [])] for c in countries}
    name_to_iso3 = {}
    for c in pycountry.countries:
        name_to_iso3[getattr(c, "common_name", None) or c.name] = c.alpha_3
    for iso3, names in african_names.items():
        for n in names:
            name_to_iso3[n] = iso3
    name_to_iso3.update({"USA": "USA", "United States of America": "USA", "U.S.A.": "USA",
                         "UK": "GBR", "United Kingdom": "GBR", "England": "GBR", "Scotland": "GBR",
                         "Wales": "GBR", "People's Republic of China": "CHN", "PR China": "CHN",
                         "Korea": "KOR", "Russia": "RUS", "Iran": "IRN", "Turkey": "TUR",
                         "Czech Republic": "CZE", "The Netherlands": "NLD", "Vietnam": "VNM"})
    # Longest names first, so "Niger" never shadows "Nigeria" and "Guinea" never shadows "Guinea-Bissau".
    name_to_iso3 = dict(sorted(name_to_iso3.items(), key=lambda kv: -len(kv[0])))
    return {"africa": lib.african_iso3(), "iso2_to_3": iso2_to_3, "african_names": african_names,
            "name_to_iso3": name_to_iso3, "countries": countries}
