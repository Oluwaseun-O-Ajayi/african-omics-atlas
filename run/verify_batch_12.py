"""Verify batch 12: records checked field by field against the relevant article sections
(candidates/verify/full_302.zip export, third tranche, reviewed 19 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_9.py
Apply:    python run/verify_batch_9.py --apply
"""
import datetime as dt
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

TODAY = dt.date.today().isoformat()
CURATOR = "oluwaseun-o-ajayi"
cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
UA = {"User-Agent": f"AfricanOmicsAtlas-verify (mailto:{cfg.get('contact_email') or 'africanomicsatlas@gmail.com'})"}

NA = {"approval": "not_required", "consent": "not_applicable", "evidence": "stated"}


def so(countries, sites=None, note=None, material=None):
    d = {"countries": countries, "evidence": "stated" if countries else "not_stated"}
    if sites:
        d["sites"] = sites
    if note:
        d["note"] = note
    if material:
        d["material_origin"] = material
    return d


def ms(countries, facilities=None, note=None):
    d = {"countries": countries, "evidence": "stated" if countries else "not_stated"}
    if facilities:
        d["facilities"] = facilities
    if note:
        d["note"] = note
    return d


def data(status, note=None, deposits=None):
    d = {"status": status, "evidence": "stated"}
    if deposits:
        d["deposits"] = deposits
    if note:
        d["note"] = note
    return d


def fund(countries, funders=None, note=None, evidence="stated"):
    d = {"countries": countries, "evidence": evidence}
    if funders:
        d["funders"] = funders
    if note:
        d["note"] = note
    return d


def eth(approval="not_required", consent="not_applicable", benefit="not_stated", approvals=None, permits=None, note=None):
    d = {"approval": approval, "consent": consent, "benefit_sharing": benefit, "evidence": "stated"}
    if approvals:
        d["approvals"] = approvals
    if permits:
        d["permits"] = permits
    if note:
        d["note"] = note
    return d


def assay(omics, platform, label, note=None):
    a = {"omics_type": omics, "platform": platform, "label": label, "evidence": "stated"}
    if note:
        a["note"] = note
    return a


OA_ONLY = "The funding statement names only open-access publication support (STDF with the Egyptian Knowledge Bank); no research funder is named."
NOT_GIVEN = "The article does not say where the instrument is located."

NODATA = "No data availability statement."
CONFLICT = "The funding statement says no external funding; the acknowledgements name this support."
NG = NOT_GIVEN

NOFUND = "The article has no funding statement."
EU = "European Union funds are recorded under Belgium (European Commission, Brussels)."

def ap(body, country, ref=None):
    d = {"body": body, "country": country}
    if ref:
        d["reference"] = ref
    return d

D = {
 "AOA000378": dict(organism_group="plant", sample_origin=so(["EGY"], ["Orman Botanical Garden, Giza"]),
   measurement=ms([], note=NG + " Agilent 6546 LC/QTOF; NMR of isolated compounds at the Faculty of Pharmacy, Cairo University."),
   data=data("supplement_only", "In the article, supplementary material and ESI."),
   funding=fund(["EGY", "ESP"], ["Ministry of Higher Education, Egypt (postdoctoral stay)", "INSA-UB Maria de Maeztu Unit of Excellence, MCIN/AEI/FEDER"], note="From the acknowledgements; the funding statement names only open-access support (STDF with EKB)."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS metabolomics of three conifers")]),
 "AOA000380": dict(sample_origin=so([], note="Crimson Seedless grapes purchased; the article does not say where."), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding authors on request."),
   funding=fund(["SAU"], ["Ongoing Research Funding Program, King Saud University (ORF-2025-214)"], note="From the acknowledgements."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics and molecular networking of grapes during drying")]),
 "AOA000381": dict(sample_origin=so(["EGY"], ["Children's Cancer Hospital 57357, Cairo"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary materials."), funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority (STDF) (AI 42547)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board, Children's Cancer Hospital 57357", "EGY", "IRB-CCHE-57357-17-2020")], note="Consent signed by guardians."),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-MS/MS plasma metabolomics")]),
 "AOA000383": dict(sample_origin=so(["EGY"], ["Seed from the Crop Institute, Agricultural Research Center, Giza"]), measurement=ms([], note=NG + " Bruker Avance III 700 MHz."),
   data=data("supplement_only", "In the article and supplementary files."),
   funding=fund([], note="The article states that no funding was received; open-access support from STDF with EKB only."),
   ethics=eth(benefit="permits_held", permits=[{"kind": "other", "country": "EGY"}], note="Plant material planted after authorisation from the Agricultural Research Center."),
   assays=[assay("metabolomics", "NMR", "1H and 2D NMR of faba bean leaves")]),
 "AOA000385": dict(organism_group="plant", sample_origin=so(["EGY"], ["Haraz market, Cairo"]),
   measurement=ms(["EGY"], ["Central Laboratories Network, National Research Centre, Cairo (GC-MS)"], note="Location of the UPLC-HRMS instrument not given."),
   data=data("on_request", "Available on reasonable request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Committee, National Research Centre", "EGY", "19/209")], note="Animal study."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of oils and fatty acids"), assay("metabolomics", "LC-MS", "UPLC-HRMS of plant extracts")]),
 "AOA000386": dict(organism_group="plant", sample_origin=so(["EGY"], ["Mazhar Botanical Garden, Giza"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."),
   funding=fund(["EGY", "ESP"], ["Ministry of Higher Education, Egypt (postdoctoral stay)", "INSA-UB Maria de Maeztu Unit of Excellence, MCIN/AEI/FEDER"], note="From the acknowledgements; the funding statement names only open-access support (STDF with EKB)."),
   ethics=eth("approved", "not_applicable", "permits_held", approvals=[ap("Research Ethics Committee, Faculty of Pharmacy, Cairo University", "EGY", "MP 3118")],
              permits=[{"kind": "research_or_collection_permit", "country": "EGY"}], note="Collected with permission from the Agriculture Research Center; animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS metabolomics of the aerial parts")]),
 "AOA000387": dict(sample_origin=so(["EGY"], ["Private farm, Sadat City (Barki sheep)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article; raw data on reasonable request."), funding=fund(["EGY"], ["Postgraduate Studies and Research Sector, University of Sadat City (grant 22)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Ethics Committee, Faculty of Veterinary Medicine, University of Sadat City", "EGY", "VUSC-028-1-22")], note="Written consent from the farm owner."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS serum metabolomics of pneumonic sheep")]),
 "AOA000388": dict(sample_origin=so(["EGY"], ["Al Qalyubia", "Suez"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."),
   funding=fund(["EGY"], ["Postgraduate Studies and Research Affairs, Faculty of Science, Ain Shams University"], note="Open-access support from STDF with EKB is also named."),
   ethics=eth(benefit="permits_held", permits=[{"kind": "other", "country": "EGY"}], note="The article states that all necessary agreements and permissions were obtained."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS leaf metabolomics of four species from two habitats")]),
 "AOA000390": dict(sample_origin=so(["MYS"], ["Fruits supplied by Universiti Kebangsaan Malaysia, Selangor"], note="The growing origin of the pepper is not stated."), measurement=ms([], note=NG + " Waters UPLC-MS/MS and GC-MS."),
   data=data("supplement_only", "In the article and its supplementary information."), funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority (STDF) (47051)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of black and white pepper"), assay("metabolomics", "LC-MS", "UPLC-MS/MS with molecular networking")]),
 "AOA000393": dict(organism_group="plant", sample_origin=so(["EGY"], ["Experimental Station of Medicinal Plants, Faculty of Pharmacy, Cairo University"]), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, National Research Centre", "EGY", "044121223")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS serum metabolomics of treated rats")]),
 "AOA000395": dict(organism_group="plant", sample_origin=so(["EGY"], ["Garden in Giza"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary files."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Medical Ethical Committee, National Research Centre", "EGY", "01420924")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics profiling of the leaf extract")]),
 "AOA000396": dict(organism_group="plant", platforms=["GC-MS", "LC-MS"], sample_origin=so(["EGY"], ["Agriculture Research Centre, Cairo"]), measurement=ms([], note=NG + " Agilent 7890B/5977A and Sciex TripleTOF 5600+."),
   data=data("supplement_only", "In the article and supplementary information."), funding=fund(["SAU"], ["Deanship of Research and Graduate Studies, King Khalid University (RGP1/68/46)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-ESI-TOF-MS of the root extract"), assay("metabolomics", "GC-MS", "GC-MS of root volatiles")]),
 "AOA000397": dict(sample_origin=so(["EGY"], ["Botany and Microbiology farm, Assiut University (shoot tips for in vitro culture)"]), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of cobalt-stressed in vitro shoots")]),
 "AOA000398": dict(organism_group="plant", sample_origin=so(["EGY"], ["Alexandria"]), measurement=ms([], note=NG + " Waters Xevo TQD."),
   data=data("not_stated", "The data availability statement says that no datasets were generated or analysed."),
   funding=fund(["EGY"], ["Alexandria University (partial)"], note="From the acknowledgements; the funding statement names only open-access support (STDF with EKB)."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS/MS of the extract and fractions")]),
 "AOA000401": dict(sample_origin=so(["EGY"], ["Agricultural Research Centre, Cairo University (seeds)"]), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of raw, germinated and processed mustard seeds")]),
 "AOA000402": dict(organism_group="animal", sample_origin=so([], note="Laboratory mice infected with Leishmania donovani; no field sampling."), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "BioStudies", "accession": "S-BSST2167", "operator_country": "GBR"}]),
   funding=fund(["GBR", "ITA", "ZAF"], ["University of Cape Town (Science Faculty PhD fellowship; Enabling Grant)", "Poliomyelitis Research Foundation (19/70; 19/12)", "National Research Foundation (113446; 120407; 129871)", "Wellcome CIDRI-Africa (203135/Z/16/Z)", "Department of Science and Technology, South African Research Chairs Initiative", "International Centre for Genetic Engineering and Biotechnology"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Faculty of Health Sciences Animal Ethics Committee, University of Cape Town", "ZAF", "018/034")], note="Animal study."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS serum metabolomics of infected and treated mice")]),
 "AOA000404": dict(sample_origin=so(["ZAF"], ["Seed from the ARC Small Grain Institute, Bethlehem"]),
   measurement=ms(["ZAF"], ["Biochemistry Department, University of Venda"], note="From the acknowledgements, which thank the department for access to its Shimadzu LCMS-9030."),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-qTOF-MS seed metabolomics of five wheat cultivars")]),
 "AOA000406": dict(sample_origin=so(["ZAF"], ["Walter Sisulu National Botanical Garden, Gauteng (host plant)"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["ZAF"], ["University Research Committee, University of Johannesburg (075432)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of fungal endophyte extracts")]),
 "AOA000409": dict(sample_origin=so(["ZAF"], ["Chris Hani Baragwanath Academic Hospital, Johannesburg"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the authors on reasonable request."), funding=fund(["ZAF"], ["South African Medical Research Council (Wits Common Epithelial Cancer Research Centre)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee (Medical), University of the Witwatersrand", "ZAF", "M230780; M160640")]),
   assays=[assay("metabolomics", "NMR", "1H NMR serum metabolite and lipoprotein profiling")]),
 "AOA000411": dict(sample_origin=so(["ZAF"], ["Near Aggeneys, Northern Cape (seed)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the supplementary materials."),
   funding=fund(["ZAF"], ["Department of Science and Innovation-National Research Foundation South African Research Chair (98406)"], note="The first author's Mastercard scholarship is also named; its country is not stated."),
   ethics=eth(benefit="permits_held", permits=[{"kind": "other", "country": "ZAF"}], note="Seed collected with permission from the land manager."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolite profiling during desiccation and recovery")]),
 "AOA000412": dict(sample_origin=so(["ZAF"], ["Pot experiment with garlic from the Johannesburg fresh produce market"]), measurement=ms([], note=NG),
   data=data("supplement_only", "All data are in the article."), funding=fund([], note="The funding statement reads 'The authors have nothing to report'.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-qTOF-MS metabolomics of treated tomato leaves")]),
 "AOA000421": dict(sample_origin=so(["ZAF"], ["Masiphumelele and Ocean View, Cape Town"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "BioStudies", "accession": "S-BSST1874", "operator_country": "GBR"}]),
   funding=fund(["USA", "ZAF"], ["National Research Foundation (129871)", "South African Medical Research Council (MRC-RFA-UFSP-01-2013/CCAMP)", "National Institute of Allergy and Infectious Diseases (R01AI147347)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, North-West University", "ZAF", "NWU-00355-20-A1-05"), ap("Research Ethics Committee, University of Cape Town", "ZAF", "680/2013")]),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics")]),
 "AOA000423": dict(sample_origin=so(["TUN"], ["La Rabta Public Teaching Hospital, Tunis"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the first author."), funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board, University of Tunis El Manar", "TUN", "HRT_IRB_2017_0034")]),
   assays=[assay("proteomics", "gel_based", "Two-dimensional gel electrophoresis of depleted plasma")]),
 "AOA000424": dict(sample_origin=so(["EGY"], ["Agricultural Research Centre, Cairo University (seeds)"]), measurement=ms([], note=NG),
   data=data("on_request", "Not public; available from the corresponding author on reasonable request."),
   funding=fund([], note="The article states that no funds, grants or other support were received; open-access support from STDF with EKB only."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of bioprimed and germinated lentil seeds")]),
 "AOA000425": dict(sample_origin=so(["EGY"], ["Barley Research Department, Field Crops Research Institute (cultivar Giza 132)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("proteomics", "gel_based", "2-DE proteomics of drought-stressed barley")]),
 "AOA000426": dict(organism_group="plant", sample_origin=so([], note="The article text does not say where the tomatoes were obtained."),
   measurement=ms(["EGY"], ["Proteomics and Metabolomics Research Program, Children's Cancer Hospital 57357"], note="The acknowledgements thank the programme for performing the LC-MS/MS analysis."),
   data=data("supplement_only", "In the supplementary information."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("proteomics", "LC-MS", "LC-MS/MS proteomics of tomato exosomes (TripleTOF 5600+)")]),
 "AOA000427": dict(sample_origin=so(["EGY"], ["Gardens of the British University in Egypt"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(benefit="no_permit_required", note="Not a protected species; collection on campus needed no permit."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS/MS metabolomic profiling of leaf extracts")]),
 "AOA000428": dict(sample_origin=so(["EGY"], ["Fish landing site, Anfoushy, Alexandria", "El-Saqala fishing area, Hurghada"]), measurement=ms([], note=NG),
   data=data("on_request", "Raw files available on request."),
   funding=fund([], note="The article states that the research did not receive funding; open-access support from STDF with EKB only."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Committee for the use of animal subjects, Faculty of Pharmacy, Ain Shams University", "EGY", "REC 413")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of caviar and fish roe")]),
 "AOA000431": dict(sample_origin=so(["GHA"], ["Sunyani Regional Hospital"]),
   measurement=ms(["USA"], ["Proteomic and Flow Cytometry Core Facilities, Indiana University School of Medicine"]),
   data=data("not_stated", NODATA), funding=fund(["GHA"], ["Office of Research, Innovation and Development, University of Ghana"]),
   ethics=eth("not_stated", "not_stated", "not_applicable", note="The article text does not state an ethics approval."),
   assays=[assay("proteomics", "LC-MS", "2D LC-MS proteomics of malaria-derived microparticles")]),
 "AOA000433": dict(sample_origin=so(["EGY"], ["Baheya Centre for Early Detection and Treatment of Breast Cancer, Giza"]), measurement=ms([], note=NG + " Sciex TripleTOF 5600+."),
   data=data("supplement_only", "Within the article and its supporting information."), funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority (STDF) (46282)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Baheya Research Ethics Committee", "EGY", "202204260017")]),
   assays=[assay("proteomics", "LC-MS", "DDA proteomics of plasma small extracellular vesicles")]),
 "AOA000434": dict(sample_origin=so(["EGY"], ["Agricultural Research Centre, Cairo University (seeds)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of melatonin-primed mustard sprouts")]),
 "AOA000435": dict(measurement=ms([], note=NG + " Agilent GC-MS."), data=data("supplement_only", "In the article; datasets on reasonable request."),
   funding=fund([], note=OA_ONLY, evidence="not_stated"), ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of rice cultivars under salt stress")]),
 "AOA000436": dict(organism_group="food", sample_origin=so(["EGY"], ["Oil Center, National Research Centre, Cairo (edible oils)"]), measurement=ms([], note=NG),
   data=data("not_stated", "The data availability statement says that no data were generated or analysed."), funding=fund(["EGY"], ["STDF, PRIMA project (47051)"]),
   ethics=eth("not_stated", "not_stated", "not_applicable", note="Faecal sample from one adult donor in a previously established cohort; no approval is stated in the article text."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of oils after ex vivo gut microbiota fermentation"), assay("metabolomics", "LC-MS", "UPLC-HRMS/MS of fermented oils")]),
 "AOA000441": dict(sample_origin=so(["EGY"], ["National Liver Institute and Faculty of Medicine, Menoufia University"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Processed data in the supplementary tables; data and code from the corresponding author."), funding=fund([], note="The article states that no financial support was received."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Committee, Faculty of Medicine, Menoufia University", "EGY", "6/2025 INT")]),
   assays=[assay("metabolomics", "GC-MS", "Targeted GC-MS of urinary organic acids with blood amino acids and acylcarnitines")]),
 "AOA000443": dict(sample_origin=so([], note="Soft white cheese manufactured for the experiment; the place is not stated."), measurement=ms([], note=NG),
   data=data("supplement_only", "All data are in the article."), funding=fund(["EGY"], ["National Research Centre (13050306)"], note="From the acknowledgements."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolic profiling of cheese with S. aureus in a polymicrobial system")]),
 "AOA000445": dict(sample_origin=so(["AGO"], ["Condo Benza, Uíge Province"]), measurement=ms([], note=NG + " Bruker Avance III HD 500 and Thermo Q Exactive Plus."),
   data=data("supplement_only", "In the article and supplementary materials."),
   funding=fund(["DEU", "ZAF"], ["German Federal Ministry of Education and Research (BMBF), SASSCAL", "National Research Foundation", "Central University of Technology"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of leaf, root and stem bark extracts"), assay("metabolomics", "LC-MS", "UHPLC-Q Exactive Orbitrap MS")]),
 "AOA000447": dict(sample_origin=so(["EGY"], ["Mangrove rhizosphere soil, Red Sea coast of Upper Egypt"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information; ITS sequence in GenBank."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "Untargeted GC-MS of the fungal extract")]),
}


# ---------- author check from the article's own author list ----------
import pycountry  # noqa: E402

NAMES = {}
for c in pycountry.countries:
    for n in (c.name, getattr(c, "common_name", None), getattr(c, "official_name", None)):
        if n:
            NAMES[n.lower()] = c.alpha_3
NAMES.update({"usa": "USA", "u.s.a.": "USA", "united states of america": "USA", "uk": "GBR", "england": "GBR",
              "scotland": "GBR", "wales": "GBR", "ivory coast": "CIV", "cote d'ivoire": "CIV", "south korea": "KOR",
              "republic of korea": "KOR", "russia": "RUS", "iran": "IRN", "tanzania": "TZA", "vietnam": "VNM",
              "the netherlands": "NLD", "kingdom of saudi arabia": "SAU", "ksa": "SAU", "turkey": "TUR", "türkiye": "TUR",
              "democratic republic of the congo": "COD", "dr congo": "COD", "republic of the congo": "COG"})


def country_of(text):
    t = " ".join(text.split()).strip(" .;,").lower()
    if t in NAMES:
        return NAMES[t]
    for part in reversed([p.strip(" .;") for p in t.split(",")]):
        if part in NAMES:
            return NAMES[part]
    for name, code in sorted(NAMES.items(), key=lambda x: -len(x[0])):
        if len(name) > 3 and re.search(r"\b" + re.escape(name) + r"\b", t):
            return code
    return None


def text(el):
    return "".join(el.itertext()) if el is not None else ""


CACHE = ROOT / "candidates" / "verify" / "authors"


def fetch(url):
    """Fetch a URL with patient retries; Europe PMC refuses bursts, so wait longer each time."""
    last = ""
    for wait in (0, 5, 15, 30):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read(), ""
        except Exception as exc:  # noqa: BLE001
            last = str(exc)[:120]
    return None, last


def from_xml(body):
    root = ET.fromstring(body)
    meta = root.find(".//article-meta")
    affs = {}
    for a in meta.iter("aff"):
        c = a.find("country")
        affs[a.get("id")] = country_of(text(c)) if c is not None else country_of(text(a))
    out = []
    for contrib in meta.iter("contrib"):
        if contrib.get("contrib-type") != "author" or contrib.find("name") is None:
            continue
        nm = contrib.find("name")
        cs = []
        for x in contrib.iter("xref"):
            if x.get("ref-type") == "aff":
                for rid in (x.get("rid") or "").split():
                    if affs.get(rid) and affs[rid] not in cs:
                        cs.append(affs[rid])
        for a in contrib.iter("aff"):
            c = country_of(text(a.find("country")) if a.find("country") is not None else text(a))
            if c and c not in cs:
                cs.append(c)
        if not cs and len(affs) == 1:
            cs = [c for c in affs.values() if c]
        out.append({"surname": text(nm.find("surname")), "given": text(nm.find("given-names")), "countries": cs})
    return out


def from_search(body):
    res = ((json.loads(body).get("resultList") or {}).get("result") or [{}])[0]
    out = []
    for a in (res.get("authorList") or {}).get("author") or []:
        if not a.get("lastName"):
            continue
        cs = []
        for af in (a.get("authorAffiliationDetailsList") or {}).get("authorAffiliation") or []:
            c = country_of(af.get("affiliation") or "")
            if c and c not in cs:
                cs.append(c)
        out.append({"surname": a.get("lastName", ""), "given": a.get("firstName", ""), "countries": cs})
    return out


def article_authors(pmcid):
    """Author list with affiliation countries, from the article's full text; the Europe PMC
    record is used if the full text cannot be read. Results are kept so a rerun is quick."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f"{pmcid}.json"
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8")), "saved copy"
    reason = ""
    body, reason = fetch(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML")
    authors, source = None, ""
    if body:
        try:
            authors, source = from_xml(body), "full text"
        except Exception as exc:  # noqa: BLE001
            reason = f"full text unreadable ({str(exc)[:80]})"
    if not authors or not all(a["countries"] for a in (authors[0], authors[-1])):
        body, why = fetch("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=PMCID:" + pmcid
                          + "&resultType=core&format=json")
        if body:
            alt = from_search(body)
            if alt and all(a["countries"] for a in (alt[0], alt[-1])):
                authors, source = alt, "Europe PMC record"
        else:
            reason = reason or why
    if authors:
        cached.write_text(json.dumps(authors, ensure_ascii=False), encoding="utf-8")
        return authors, source
    return None, reason or "no author list returned"


def same_person(rec_name, a):
    s = re.sub(r"[^a-z]", "", a["surname"].lower())
    return bool(s) and s in re.sub(r"[^a-z]", "", (rec_name or "").lower())


# decided but not yet complete: left for one detail from the article page
# author lists read by hand from the Europe PMC record when the script cannot fetch them
_Z = ["ZAF"]
BY_HAND = {}

HOLD = {
"AOA000382": "data availability statement not in the exported text",
"AOA000405": "data availability statement not in the exported text",
"AOA000407": "data availability statement not in the exported text",
"AOA000410": "data availability statement not in the exported text",
"AOA000444": "data availability statement not in the exported text",
}

apply = "--apply" in sys.argv
africa = lib.african_iso3()
done, held = [], []
for rid, dec in D.items():
    path = lib.STUDIES_DIR / f"{rid}.yaml"
    if not path.exists():
        held.append((rid, "file not found"))
        continue
    if rid in HOLD:
        held.append((rid, HOLD[rid]))
        continue
    rec = lib.load_record(path)
    if rec.get("status") != "indexed":
        held.append((rid, f"status is {rec.get('status')}"))
        continue
    pmcid = (rec.get("identifiers") or {}).get("pmcid")
    print(f"checking {rid} authors ({pmcid}) ...", flush=True)
    authors, source = article_authors(pmcid) if pmcid else (None, "no PMCID")
    if not authors and rid in BY_HAND:
        authors, source = BY_HAND[rid], "author list checked by hand"
    print(f"   {'ok' if authors else 'failed'}: {source}", flush=True)
    time.sleep(2)
    if not authors:
        held.append((rid, f"author list not read ({source}); run the script again"))
        continue
    au = rec["authorship"]
    first, last = authors[0], authors[-1]
    problems = []
    if not same_person(au["first_author"].get("name"), first):
        problems.append(f"first author in article is {first['given']} {first['surname']}, record has {au['first_author'].get('name')}")
    if not same_person(au["senior_author"].get("name"), last):
        problems.append(f"last author in article is {last['given']} {last['surname']}, record has {au['senior_author'].get('name')}")
    if not first["countries"] or not last["countries"]:
        problems.append("affiliation country not found in the article for the first or last author")
    if problems:
        held.append((rid, "; ".join(problems)))
        continue
    changes = []
    for key, a in (("first_author", first), ("senior_author", last)):
        if au[key].get("countries") != a["countries"]:
            changes.append(f"{key} {au[key].get('countries')} -> {a['countries']}")
            au[key]["countries"] = a["countries"]
    au["author_count"] = len(authors)
    au["authors_with_african_affiliation"] = sum(1 for a in authors if any(c in africa for c in a["countries"]))
    au["evidence"] = "stated"
    for key in ("organism_group", "omics_types", "platforms"):
        if key in dec:
            if rec.get(key) != dec[key]:
                changes.append(f"{key} {rec.get(key)} -> {dec[key]}")
            rec[key] = dec[key]
    for key in ("sample_origin", "measurement", "data", "funding", "ethics"):
        if key in dec:
            rec[key] = dec[key]
    rec["assays"] = dec["assays"]
    rec["tags"] = [t for t in (rec.get("tags") or []) if t != "auto-indexed"] or None
    if rec["tags"] is None:
        rec.pop("tags")
    rec["status"] = "verified"
    prov = rec.setdefault("provenance", {})
    prov["last_reviewed"] = TODAY
    prov["curators"] = [CURATOR]
    prov["note"] = (f"Verified on {TODAY} against the relevant sections of the open-access article (Europe PMC {pmcid}): "
                    "author list and affiliations, methods, data availability, funding, ethics and acknowledgements; every field checked.")
    done.append((rid, changes))
    if apply:
        lib.dump_record(rec, path)

for rid, ch in done:
    print(f"{rid}: verified" + (f"  ({'; '.join(ch)})" if ch else ""))
if held:
    print("\nNot verified (left unchanged):")
    for rid, why in held:
        print(f"  {rid}: {why}")
print(f"\n{len(done)} records {'verified' if apply else 'would be verified'}." + ("" if apply else " Add --apply to make the changes."))
