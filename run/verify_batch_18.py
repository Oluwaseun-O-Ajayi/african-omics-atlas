"""Verify batch 18: records checked field by field against the relevant article sections
(publisher PDFs in candidates/verify/pdfs.zip, ninth tranche, reviewed 19 December 2026).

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
 "AOA000113": dict(sample_origin=so(["EGY"], ["Sharqia Governorate", "Farmlands on the Cairo-Alexandria desert road (Nubaria)", "Ismailia Governorate"]), measurement=ms([], note=NG + " Dionex UltiMate 3000 with Bruker microTOF-Q."),
   data=data("on_request", "Available on request from the corresponding author."),
   funding=fund(["DEU"], ["Alexander von Humboldt Foundation", "Deutsche Forschungsgemeinschaft (Project-ID 172116086, SFB 926)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of mango fruit cultivars")]),
 "AOA000010": dict(platforms=["gel_based", "LC-MS"], sample_origin=so(["TUN"], ["Sebkha of Sidi El Hani, Sousse"], note="The alga was isolated there and then grown in culture."),
   measurement=ms(["FRA"], ["Laboratoire BRM-PBA, Ifremer, Nantes", "Plateforme de Spectrométrie de Masse et Protéomique, Centre de Biophysique Moléculaire, CNRS, Orléans"], note="Sites from the acknowledgements, which thank both for proteomic and mass spectrometry work."),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("proteomics", "gel_based", "2-DE of Dunaliella proteins under carotenogenic conditions"), assay("proteomics", "LC-MS", "nanoUHPLC-QTOF MS identification of differential spots")]),
 "AOA000019": dict(sample_origin=so(["MUS"], ["Gaulette serré, near Camp Thorel, Moka district"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Within the manuscript and its Supporting Information files."),
   funding=fund(["DEU", "MUS"], ["Mauritius Research and Innovation Council (National Research and Innovation Chair studentship)", "Alexander von Humboldt Foundation"]),
   ethics=eth(permits=[{"kind": "research_or_collection_permit", "country": "MUS"}], note="Permission to collect from the Mauritius National Parks and Conservation Service."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MS fingerprinting of leaf extract")]),
 "AOA000093": dict(sample_origin=so(["MOZ"], ["Niassa National Reserve", "Limpopo National Park"]),
   measurement=ms(["DEU"], ["Max Planck Institute of Molecular Plant Physiology, Potsdam-Golm"], note="Site from the acknowledgements, which thank the institute for access to its GC-TOF-MS platform."),
   data=data("not_stated", NODATA),
   funding=fund(["MOZ", "PRT"], ["Ministry of Science and Technology and Higher Education of Mozambique", "Camões Institute of Cooperation and Language", "Fundação para a Ciência e a Tecnologia (IF/00376/2012/CP0165/CT0003)", "ITQB NOVA R&D unit GreenIT"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-TOF-MS primary metabolite profiling of leaves")]),
 "AOA000097": dict(platforms=["LC-MS", "NMR"], sample_origin=so(["EGY"], ["Ihnasia City, Beni-Suef Governorate"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Within the paper and its Supporting Information files."),
   funding=fund(["EGY"], ["Missions Sector, Ministry of Higher Education of Egypt (scholarship)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "HRMS metabolomic profiling of actinomycete extracts"), assay("metabolomics", "NMR", "1H NMR profiling of extracts")]),
 "AOA000227": dict(organism_group="human", sample_origin=so(["ZAF"], ["Health Clinic, North-West University (Potchefstroom)"]), measurement=ms(["ZAF"], ["NMR facility, Centre for Human Metabolomics, North-West University"]),
   data=data("supplement_only", "Within the manuscript and Supporting Information file S2."),
   funding=fund(["ZAF"], ["Technology Innovation Agency, Department of Science and Technology", "National Research Foundation (postgraduate bursary)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Sciences Ethical Committee, North-West University", "ZAF", "NWU-00045-12-S1")]),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics (Bruker Avance III HD 500 MHz)")]),
 "AOA000233": dict(platforms=["LC-MS", "GC-MS"], sample_origin=so(["MWI"], ["Blantyre Malaria Project, Blantyre"]), measurement=ms(["USA"], ["Metabolon, Durham, NC"]),
   data=data("supplement_only", "Within the paper and its Supporting Information files."),
   funding=fund(["USA"], ["National Institute of Allergy and Infectious Diseases (1R011AI077623, 1RC1AI086224)", "NIH National Center for Advancing Translational Sciences, Einstein-Montefiore CTSA (UL1TR001073)", "Stable Isotope and Metabolomics Core Facility, Diabetes Research and Training Center, Albert Einstein College of Medicine"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("College of Medicine Research and Ethics Committee, University of Malawi", "MWI"), ap("Institutional Review Board, Michigan State University", "USA"), ap("Institutional Review Board, Albert Einstein College of Medicine", "USA")], note="Written consent from a parent or guardian."),
   assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-MS/MS plasma metabolomics (Metabolon)"), assay("metabolomics", "GC-MS", "GC-MS plasma metabolomics (Metabolon)")]),
 "AOA000234": dict(sample_origin=so(["ZAF"], ["Health Clinic, North-West University (Potchefstroom)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Within the paper and its Supporting Information files."),
   funding=fund(["ZAF"], ["Technology Innovation Agency, Department of Science and Technology"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Sciences Ethical Committee, North-West University", "ZAF", "NWU-00045-12-S1")]),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics")]),
 "AOA000239": dict(sample_origin=so(["EGY"], ["Orman Botanic Garden, Giza"]), measurement=ms([], note=NG + " Thermo Orbitrap Elite."),
   data=data("supplement_only", "All relevant data are contained within the paper."),
   funding=fund([], note="The article states that the authors received no specific funding."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Medical Research Ethics Committee, Faculty of Pharmacy, Cairo University", "EGY", "MP 1403")], note="Approval covers the rat study."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-Orbitrap-HRMS profiling of flower, leaf and bark extracts")]),
 "AOA000243": dict(sample_origin=so(["MUS"], ["Coastline of Bras D'Eau"]), measurement=ms([], note=NG + " Agilent 6550 iFunnel Q-TOF."),
   data=data("not_stated", NODATA), funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-QTOF profiling of mangrove organ extracts")]),
 "AOA000246": dict(sample_origin=so(["MWI", "NAM", "ZAF"], ["Buffelskloof Private Nature Reserve, South Africa"], note="Three populations in Namibia, South Africa and Malawi; only the South African site is named in the text."),
   measurement=ms(["ZAF"], ["Central Analytical Facility, Stellenbosch University"], note="Site from the acknowledgements, which recognise the facility for assistance with the LC-MS/MS analysis."),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["National Research Foundation Scarce Skills Development Fund (bursary)", "University of Cape Town (bursary)", "Department of Science and Technology and National Research Foundation (98406)"]),
   ethics=eth(permits=[{"kind": "research_or_collection_permit", "country": "MWI"}], note="The acknowledgements thank the National Herbarium and Botanic Gardens of Malawi for help with permits and field collection."),
   assays=[assay("metabolomics", "LC-MS", "Untargeted LC-QTOF-MS/MS phenolic profiling")]),
 "AOA000251": dict(sample_origin=so([], note="Potato cultivars grown in a greenhouse and inoculated with Spongospora from infected field tubers; no field sampling site is given."),
   measurement=ms(["ZAF"], ["LC-MS (SYNAPT) section, Chemistry Department, University of Pretoria"]),
   data=data("not_stated", NODATA),
   funding=fund(["USA", "ZAF"], ["National Research Foundation (SFH150713125561)", "Schlumberger Foundation (41167008)", "Potato Industry Development Trust of South Africa (scholarship)"], note="The Schlumberger Foundation operates through Schlumberger Foundation Inc. (USA) and the Schlumberger Stichting Fund (Netherlands); recorded under the USA."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-TOF-MS fingerprinting of roots and root exudates")]),
 "AOA000253": dict(sample_origin=so(["EGY"], ["Near Gamasa city, north Nile Delta (plant)", "Animal house, National Research Centre, Giza (rats)"]), measurement=ms([], note=NG + " Thermo Scientific GC-MS."),
   data=data("not_stated", NODATA),
   funding=fund(["SAU"], ["King Saud University Researchers Supporting Project (RSP-2020/173)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethical Committee, National Research Centre", "EGY", "18189")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS serum metabolomics in a rat colitis model")]),
 "AOA000256": dict(sample_origin=so(["USA", "ZAF"], ["Kruger National Park, South Africa", "New York City parks, USA", "Bok Tower Gardens, Florida, USA"]), measurement=ms([], note=NG + " Thermo Q Exactive Plus."),
   data=data("not_stated", NODATA),
   funding=fund(["USA", "ZAF"], ["National Institutes of Health (1R01AT008618-01)", "NIH National Center for Complementary and Integrative Health and Office of Dietary Supplements (P50AT002776-01)", "Rutgers University, NJ Agricultural Experiment Station", "Kruger National Park (additional support)"]),
   ethics=eth(permits=[{"kind": "research_or_collection_permit", "country": "ZAF"}, {"kind": "research_or_collection_permit", "country": "USA"}], note="Kruger National Park permit RASI1343; New York Parks & Recreation Natural Resources Group permit."),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-Orbitrap untargeted leaf metabolomics")]),
 "AOA000276": dict(sample_origin=so(["NGA"], ["Federal Medical Centre, Keffi, Nasarawa State"]),
   measurement=ms(["ITA"], ["Laboratory of Cutaneous Physiopathology, San Gallicano Dermatological Institute, Rome"], note="Site from the acknowledgements, which say the study used that laboratory's resources."),
   data=data("not_stated", NODATA),
   funding=fund(["FRA"], ["Fondation René Touraine (research grant)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, Federal Medical Centre, Keffi", "NGA")], note="Consent from participants or their guardians."),
   assays=[assay("lipidomics", "GC-MS", "GC-MS profiling of facial sebum lipids")]),
 "AOA000278": dict(sample_origin=so([], note="Microalgae strains in culture and tomato plants grown in a phytotron; no field sampling."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["MAR"], ["Ministère de l'Enseignement Supérieur, de la Recherche Scientifique et de la Formation des Cadres (MESRSFC) and CNRST (PPR2)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of tomato leaves after polysaccharide treatment")]),
 "AOA000288": dict(sample_origin=so(["TUN"], ["Institute Salah Azaïz, Tunis"]), measurement=ms([], note=NG + " Bruker 600 MHz AVANCE III."),
   data=data("not_stated", NODATA),
   funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Committee, Tunisian Association for the Fight against Cancer", "TUN", "Avis-01-2018 CE-ATCC")]),
   assays=[assay("metabolomics", "NMR", "1H NMR fecal metabolomics")]),
 "AOA000313": dict(sample_origin=so(["ZAF"], ["Florida Science Campus, University of South Africa"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["University of South Africa (partial funding)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS primary metabolite profiling of fruit")]),
 "AOA000318": dict(sample_origin=so(["EGY"], ["Wadi El Gemal National Park, Marsa Alam, Red Sea Governorate"]), measurement=ms([], note=NG + " Agilent VNMRS 600 NMR and Agilent 5977B GC/MSD."),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of five plant parts"), assay("metabolomics", "LC-MS", "UPLC-MS profiling with molecular networking"), assay("metabolomics", "GC-MS", "GC-MS of silylated primary metabolites")]),
 "AOA000340": dict(sample_origin=so(["TZA"], ["Mnazi Mmoja Hospital, Zanzibar"]), measurement=ms([], note=NG + " Thermo Orbitrap."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD029634"}]),
   funding=fund(["BEL", "NOR"], ["Research Council of Norway, Global Health and Vaccination Programme (234457)", "EDCTP2 programme, supported by the European Union"], note=EU),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Regional Committee for Medical and Health Research Ethics of Western Norway (REK Vest)", "NOR"), ap("Zanzibar Medical Research and Ethics Committee (ZAMREC)", "TZA")]),
   assays=[assay("proteomics", "LC-MS", "Label-free LC-MS/MS PBMC proteomics")]),
 "AOA000370": dict(organism_group="human", sample_origin=so(["ZAF"], ["African-PREDICT study, Hypertension Research and Training Clinic, North-West University"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["GBR", "ZAF"], ["South African Medical Research Council (with National Treasury and National Department of Health funds)", "SARChI, Department of Science and Technology and National Research Foundation (GUN 86895)", "National Research Foundation (UID 138499)", "GlaxoSmithKline R&D (Africa Non-Communicable Disease Open Lab grant)", "UK Medical Research Council and UK Government Newton Fund", "Corporate social investment grants (Pfizer, Boehringer-Ingelheim, Novartis, Medi Clinic, all South Africa)", "North-West University (open access)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00001-12-A1")]),
   assays=[assay("metabolomics", "LC-MS", "Targeted LC-MS/MS urinary metabolomics")]),
 "AOA000374": dict(organism_group="animal", sample_origin=so(["TUN"], ["Medfly rearing facility, National Centre of Nuclear Sciences and Technologies"]),
   measurement=ms(["TUN"], ["Analysis platform, Higher Institute of Biotechnology of Sidi Thabet"], note="Site from the acknowledgements, which thank the platform's technical staff."),
   data=data("supplement_only", "Within the manuscript and its Supporting Information files."),
   funding=fund([], note="The article states that the authors received no specific funding."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of medfly larvae, pupae and adults")]),
 "AOA000382": dict(sample_origin=so(["BEN", "FRA"], ["Ten Artemisia annua plantations in Benin, including Banigbé", "Conservatoire botanique de Soual, France"]), measurement=ms([], note=NG + " Dionex Ultimate 3000 UPLC-HRMS."),
   data=data("public_repository", "UPLC-HRMS chromatograms and metadata in the IRD institutional repository DataSuds.", deposits=[{"repository": "DataSuds (IRD)", "accession": "10.23708/HZ6LA1", "operator_country": "FRA"}]),
   funding=fund([], note="The article states that the authors received no specific funding."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, Institute of Applied Biomedical Sciences (CER-ISBA)", "BEN", "146")]),
   assays=[assay("metabolomics", "LC-MS", "Untargeted UPLC-HRMS metabolomics of A. annua teas")]),
 "AOA000407": dict(sample_origin=so(["ZAF"], ["Calvinia, Hantam district, Northern Cape"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["USA"], ["Cal Poly College of Agriculture, Food and Environmental Sciences Summer Undergraduate Research Program"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Committee, South African Medical Research Council", "ZAF", "ECO16-5/5/2015"), ap("Ethics Committee, Northern Cape Department of Health", "ZAF", "NC_2016RP47_96")], note="Written consent from legal guardians."),
   assays=[assay("lipidomics", "LC-MS", "LC-MS/MS oxylipin and lipid profiling"), assay("metabolomics", "LC-MS", "Untargeted serum metabolomics")]),
 "AOA000450": dict(sample_origin=so(["EGY"], ["Shehab Mazhar Botanic Garden, Giza (plant)", "Animal breeding facility, National Research Centre, Giza (rats)"]), measurement=ms([], note=NG + " Sciex TripleTOF 6600."),
   data=data("supplement_only", "Within the manuscript and its Supporting Information files."),
   funding=fund([], note="The article states that the authors received no specific funding."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Committee, National Research Centre", "EGY", "Vet CU 25122023834")]),
   assays=[assay("metabolomics", "LC-MS", "UPLC-qTOF-MS profiling of the butanol extract")]),
 "AOA000490": dict(organism_group="plant", sample_origin=so(["ZAF"], ["Doornfontein campus, University of Johannesburg"]), measurement=ms([], note=NG + " Bruker LC-QTOF-MS/MS."),
   data=data("public_repository", "Figshare dataset given as a sharing link, without a DOI.", deposits=[{"repository": "Figshare", "accession": "figshare.com/s/44bddec519e5116967c1", "url": "https://figshare.com/s/44bddec519e5116967c1"}]),
   funding=fund(["ZAF"], ["University of Johannesburg University Research Committee (075432)"]),
   ethics=eth(note="Plant material collected on the University of Johannesburg campus with institutional permission."),
   assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS profiling of ripe and green fruit coats")]),
 "AOA000515": dict(sample_origin=so(["ZAF"], ["Vhembe District, Limpopo", "Mopani District, Limpopo", "Waterberg District, Limpopo"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["Research and Publications Committee, University of Venda (SMNS/15/CHE/02)", "National Research Foundation", "South African Medical Research Council"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of root bark"), assay("metabolomics", "NMR", "1H NMR profiling of root bark")]),
 "AOA000516": dict(sample_origin=so(["ZAF"], ["Chris Hani Baragwanath Academic Hospital, Johannesburg"]), measurement=ms([], note=NG + " AB Sciex 6600 TripleTOF."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD019549"}]),
   funding=fund(["ZAF"], ["Council for Scientific and Industrial Research and South African Medical Research Council (Wits Common Epithelial Cancer Research Centre)", "SHIP grant, Department of Science and Technology and SAMRC", "Cancer Association of South Africa"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, University of the Witwatersrand", "ZAF", "M150778")]),
   assays=[assay("proteomics", "LC-MS", "SWATH-MS tumour proteomics")]),
 "AOA000569": dict(sample_origin=so(["ZAF"], ["Tshiombo irrigation scheme, Venda, Limpopo"]), measurement=ms([], note=NG + " Waters Synapt G2."),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["Department of Science and Technology and National Research Foundation (98352), Phytochemical Food Network"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS phenolic profiling of blanched cabbage")]),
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
"AOA000040": "PRIDE deposit named without an accession number, also in the full PDF",
"AOA000305": "scope recheck: the full PDF reports compound isolation and structure work, with no metabolome-wide profiling",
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
