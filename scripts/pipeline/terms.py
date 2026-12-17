"""Search vocabularies shared by every harvester.

Recall matters more than precision here: candidates are ranked and reviewed by people,
so a missed study is worse than an extra one to exclude. Terms cover English, French
and Portuguese, the main publication languages of African research.
"""
from __future__ import annotations

import functools
import re

# Omics terms (title/abstract level). Each is specific enough to search alone.
OMICS_TERMS = {
    "en": ["proteomics", "proteomic", "proteome", "metabolomics", "metabolomic", "metabolome",
           "metabonomics", "metabonomic", "lipidomics", "lipidomic", "lipidome", "glycomics",
           "glycomic", "glycome", "glycoproteomics", "glycoproteomic", "peptidomics", "peptidomic",
           "phosphoproteomics", "phosphoproteome", "metabolite profiling", "metabolic profiling",
           "metabolic fingerprinting", "lipid profiling", "N-glycan profiling", "glycan profiling",
           "untargeted mass spectrometry", "shotgun proteomics", "NMR-based metabolomics"],
    "fr": ["protéomique", "protéome", "métabolomique", "métabolome", "lipidomique", "glycomique",
           "profilage métabolique", "empreinte métabolique"],
    "pt": ["proteômica", "proteoma", "metabolômica", "metaboloma", "lipidômica", "glicômica",
           "perfil metabólico"],
}

# Analytical platforms; used in Methods-section searches together with a country name.
PLATFORM_TERMS = ["mass spectrometry", "LC-MS", "LC-MS/MS", "GC-MS", "UPLC-MS", "UHPLC", "Orbitrap",
                  "Q-TOF", "QTOF", "MALDI-TOF", "NMR spectroscopy", "ICP-MS", "CyTOF", "mass cytometry",
                  "capillary electrophoresis", "HILIC", "fluorescence detection", "FTIR", "Raman spectroscopy",
                  "lectin microarray", "protein microarray", "two-dimensional gel electrophoresis",
                  "spectrométrie de masse", "espectrometria de massas"]

# Wording used before the "-omics" names were common (proteome 1994, metabolome 1998).
# Added to searches for slices that start before LEGACY_UNTIL, so early African work is not missed.
LEGACY_UNTIL = 2005
LEGACY_TERMS = ["two-dimensional gel electrophoresis", "two-dimensional electrophoresis", "2-D gel electrophoresis",
                "2D-PAGE", "peptide mass fingerprinting", "protein profiling", "urinary organic acid profiling",
                "organic acid profiling", "pyrolysis mass spectrometry", "oligosaccharide profiling",
                "glycan analysis", "lipid profiling mass spectrometry", "NMR urinalysis",
                "multicomponent analysis", "electrophorèse bidimensionnelle", "profil des acides organiques",
                "ionomics", "metallomics", "exposomics"]


def all_omics_terms() -> list[str]:
    seen, out = set(), []
    for terms in OMICS_TERMS.values():
        for t in terms:
            if t.lower() not in seen:
                seen.add(t.lower())
                out.append(t)
    return out


def omics_terms_for(lo: int) -> list[str]:
    """Search terms for a slice starting in year lo: modern terms, plus legacy wording for early years."""
    terms = all_omics_terms()
    if lo < LEGACY_UNTIL:
        terms = terms + [t for t in LEGACY_TERMS if t.lower() not in {x.lower() for x in terms}]
    return terms


def quoted_or(terms: list[str]) -> str:
    return "(" + " OR ".join(f'"{t}"' if " " in t or "-" in t else t for t in terms) + ")"


# Extra names per country: English variants, demonyms, French and Portuguese names.
# The ISO English name from schema/vocab/countries.json is always added by country_names().
COUNTRY_EXTRA = {
    "DZA": ["Algerian", "Algérie", "Argélia"], "AGO": ["Angolan"], "BEN": ["Beninese", "Bénin"],
    "BWA": ["Botswanan", "Batswana"], "BFA": ["Burkinabe", "Burkinabè", "Burkina"],
    "BDI": ["Burundian"], "CPV": ["Cape Verde", "Cap-Vert", "Cape Verdean"],
    "CMR": ["Cameroonian", "Cameroun", "Camarões"], "CAF": ["Centrafrique", "République centrafricaine"],
    "TCD": ["Chadian", "Tchad"], "COM": ["Comorian", "Comores"],
    "COD": ["DR Congo", "DRC", "Democratic Republic of Congo", "République démocratique du Congo", "Kinshasa"],
    "COG": ["Congo-Brazzaville", "Republic of Congo", "Brazzaville"],
    "CIV": ["Ivory Coast", "Ivorian", "Cote d'Ivoire", "Côte-d'Ivoire"], "DJI": ["Djiboutian"],
    "EGY": ["Egyptian", "Égypte", "Egito"], "GNQ": ["Equatoguinean", "Guinée équatoriale"],
    "ERI": ["Eritrean", "Érythrée"], "SWZ": ["Swaziland", "Swazi"], "ETH": ["Ethiopian", "Éthiopie", "Etiópia"],
    "GAB": ["Gabonese"], "GMB": ["Gambia", "Gambian", "Gambie"], "GHA": ["Ghanaian"],
    "GIN": ["Guinean", "Guinée", "Guiné"], "GNB": ["Bissau-Guinean", "Guinée-Bissau", "Guiné-Bissau"],
    "KEN": ["Kenyan"], "LSO": ["Basotho", "Mosotho"], "LBR": ["Liberian"], "LBY": ["Libyan", "Libye"],
    "MDG": ["Malagasy"], "MWI": ["Malawian"], "MLI": ["Malian"], "MRT": ["Mauritanian", "Mauritanie"],
    "MUS": ["Mauritian", "Maurice"], "MAR": ["Moroccan", "Maroc", "Marrocos"],
    "MOZ": ["Mozambican", "Moçambique"], "NAM": ["Namibian", "Namíbia"], "NER": ["Nigerien"],
    "NGA": ["Nigerian"], "RWA": ["Rwandan"], "STP": ["Sao Tome", "São Tomé", "Santomean"],
    "SEN": ["Senegalese", "Sénégal"], "SYC": ["Seychellois"], "SLE": ["Sierra Leonean"],
    "SOM": ["Somali", "Somalie"], "ZAF": ["South African", "Afrique du Sud", "África do Sul"],
    "SSD": ["South Sudanese", "Soudan du Sud"], "SDN": ["Sudanese", "Soudan"],
    "TZA": ["Tanzanian", "Zanzibar", "Tanzanie"], "TGO": ["Togolese"], "TUN": ["Tunisian", "Tunisie"],
    "UGA": ["Ugandan", "Ouganda"], "ZMB": ["Zambian", "Zambie"], "ZWE": ["Zimbabwean"],
    "ESH": ["Sahrawi"],
}

# Names that are substrings of other names or common words. Searched only with guards.
AMBIGUOUS = {
    "NER": {"pattern": r"\bNiger(?!ia)(?:ien|iens)?\b(?![- ]Delta)"},
    # Not "guinea pig", "guinea fowl", "Guinea worm" or "guinea grass", which name animals, plants and parasites.
    "GIN": {"pattern": r"(?<!Equatorial )(?<!New )(?<!Papua New )\b[Gg]uinea(?!-Bissau)(?:n|ns)?\b"
                       r"(?![- ](?i:pigs?|fowls?|hens?|worms?|grass|corn|squash|pepper|plum|baboons?)\b)"},
    # Not the lipid stains Sudan III, Sudan IV, Sudan Black B and Sudan Red.
    "SDN": {"pattern": r"(?<!South )\bSudan(?:ese)?\b(?![- ](?i:I{1,3}|IV|black|red|orange|yellow|dyes?|stain)\b)"},
    "COG": {"pattern": r"\b(?:Republic of (?:the )?Congo|Congo-Brazzaville|Brazzaville)\b"},
    "COD": {"pattern": r"\b(?:Democratic Republic of (?:the )?Congo|DR ?Congo|DRC|Kinshasa)\b"},
}


@functools.lru_cache(maxsize=None)
def _country_names(iso3: str, iso_name: str) -> tuple[str, ...]:
    names = [iso_name, *COUNTRY_EXTRA.get(iso3, [])]
    seen, out = set(), []
    for n in names:
        if n.lower() not in seen:
            seen.add(n.lower())
            out.append(n)
    return tuple(out)


def country_names(iso3: str, iso_name: str) -> list[str]:
    return list(_country_names(iso3, iso_name))


@functools.lru_cache(maxsize=None)
def _country_regex(iso3: str, names: tuple[str, ...]) -> re.Pattern:
    if iso3 in AMBIGUOUS:
        return re.compile(AMBIGUOUS[iso3]["pattern"])
    alts = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    return re.compile(r"\b(?:" + alts + r")(?:n|ns|an|ans|ian|ians|ese)?\b")


def country_regex(iso3: str, names) -> re.Pattern:
    return _country_regex(iso3, tuple(names))


# Common names of species that contain a country adjective but say nothing about where samples came from.
SPECIES_NAMES = {
    "EGY": r"Egyptian (?:rousette|fruit[- ]bats?|cotton leafworm|mongoose|goose|geese|vultures?|cobras?|clover|broomrape)",
    "GMB": r"Gambian (?:giant )?pouched rats?",
    "SEN": r"Senegal (?:galagos?|bush ?babies|bushbab(?:y|ies)|parrots?|date palms?)",
    "ETH": r"Ethiopian wol(?:f|ves)",
    "SOM": r"Somali (?:sengis?|ostrich(?:es)?)",
    "MAR": r"Moroccan (?:locusts?|argan)",
    "ZAF": r"South African (?:clawed frogs?)",
}
_SPECIES_RE = {k: re.compile(r"\b" + v + r"\b", re.I) for k, v in SPECIES_NAMES.items()}


def strip_species_names(text: str) -> str:
    for rx in _SPECIES_RE.values():
        text = rx.sub(" ", text or "")
    return text


def species_name_countries(text: str) -> set[str]:
    """Countries whose adjective appears in text only as part of a species name."""
    return {k for k, rx in _SPECIES_RE.items() if rx.search(text or "")}


def mentioned_countries(text: str, countries: list[dict]) -> list[str]:
    """ISO3 codes of African countries mentioned in free text (species names such as Egyptian rousette excluded)."""
    out = []
    text = strip_species_names(text or "")
    for c in countries:
        if country_regex(c["iso3"], country_names(c["iso3"], c["name"])).search(text):
            out.append(c["iso3"])
    return out


CONSORTIUM_PATTERN = re.compile(
    r"\b(consorti(um|a)|collaborat\w*|groups?|networks?|investigators|study teams?|working part(y|ies)|initiative)\b", re.I)


def is_consortium(name: str) -> bool:
    """True for group authors such as 'EPIC-HIPC Consortium', which cannot be first or senior authors."""
    return bool(CONSORTIUM_PATTERN.search(name or ""))
