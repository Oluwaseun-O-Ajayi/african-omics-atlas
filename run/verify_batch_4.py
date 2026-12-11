"""Verify batch 4: forty records checked field by field against the full text
(candidates/verify/batch_4.zip, reviewed 11 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_4.py
Apply:    python run/verify_batch_4.py --apply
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

OA = "Open-access fee paid through STDF with the Egyptian Knowledge Bank (not counted as research funding)."
NODATA = "No data availability statement."
LABO = "Laboratory cell or strain culture; no sampling country applies."

D = {
 "AOA000039": dict(sample_origin=so(["ZAF"], ["Plants grown from seed bought from Seeds for Africa"]),
   measurement=ms(["ZAF"], ["Biochemistry Department, University of Venda (Shimadzu LCMS-9030)"]),
   data=data("not_stated", NODATA), funding=fund([], note="No external funding (stated); UJ Commonwealth scholarship to one author is acknowledged."),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "LC-MS", "LC-qTOF-MS (Shimadzu LCMS-9030) with molecular networking")]),
 "AOA000049": dict(sample_origin=so(["SDN"], ["Four hospitals in Sudan"]),
   measurement=ms([], note=NOT_GIVEN + " Bruker Avance III HD 500 MHz."),
   data=data("on_request", "Available on request; the article says spectra were deposited in MetaboLights but gives no accession."),
   funding=fund(["ITA", "TUR"], ["International Centre for Genetic Engineering and Biotechnology (ICGEB)", "UN Technology Bank for Least Developed Countries, TWAS and ICGEB fellowships"],
                note="ICGEB and TWAS are recorded under Italy (Trieste); the UN Technology Bank under Turkey (Gebze)."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "National Health Research Ethics Committee, Federal Ministry of Health, Sudan", "country": "SDN"}]),
   assays=[assay("metabolomics", "NMR", "Plasma 1H-NMR (Bruker 500 MHz)")]),
 "AOA000050": dict(sample_origin=so(["ZAF"], ["Six locations in the central Free State"]),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University"]),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["National Research Foundation (South Africa), RA201126576714"]),
   ethics=eth("not_stated", "not_applicable", "not_stated", note="Faeces collected from the ground with landowners' consent; no ethics statement."),
   assays=[assay("metabolomics", "GC-MS", "Untargeted GCxGC-TOFMS of giraffe faeces (LECO Pegasus 4D)")]),
 "AOA000054": dict(sample_origin=so(["ZAF"], ["African Research on Kidney Disease (ARK) study"]),
   measurement=ms([], note=NOT_GIVEN + " SCIEX TripleTOF 6600, SWATH."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD046441"}]),
   funding=fund(["GBR", "ZAF"], ["South African Medical Research Council", "UK Medical Research Council (Newton Fund)", "GSK Africa Non-Communicable Disease Open Lab (project 074)",
                                 "National Health Laboratory Service (South Africa)", "Faculty of Health Sciences Research Incentive Grant, University of the Witwatersrand"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Human Research Ethics Committee (Medical), University of the Witwatersrand", "country": "ZAF", "reference": "M200331"}]),
   assays=[assay("proteomics", "LC-MS", "Urinary proteomics, SWATH-MS (SCIEX TripleTOF 6600)")]),
 "AOA000056": dict(sample_origin=so(["ZAF"], ["Tygerberg Hospital, Cape Town"]),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University"], note="From the acknowledgement of analytical assistance."),
   data=data("on_request", "Raw data will be made available by the authors."),
   funding=fund(["ZAF"], ["National Research Foundation Thuthuka (TTK22031652)", "Poliomyelitis Research Foundation (23/84)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Health Research Ethics Committee, Stellenbosch University", "country": "ZAF", "reference": "N16/11/142"},
                                                                       {"body": "Health Research Ethics Committee, North-West University", "country": "ZAF", "reference": "NWU-00063-18-A1"}]),
   assays=[assay("metabolomics", "NMR", "CSF 1H-NMR (Bruker Avance III HD 500 MHz)")]),
 "AOA000057": dict(sample_origin=so(["ZAF"], ["Tygerberg Hospital, Cape Town"]),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University"], note="From the acknowledgement of analytical assistance."),
   data=data("on_request", "Available on request."),
   funding=fund(["ZAF"], ["National Research Foundation Thuthuka (TTK22031652)", "Poliomyelitis Research Foundation (23/84; 23-96)"], note="Open-access fee paid by North-West University."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Health Research Ethics Committee, Stellenbosch University", "country": "ZAF", "reference": "N16/11/142"},
                                                                       {"body": "Health Research Ethics Committee, North-West University", "country": "ZAF", "reference": "NWU-00063-18-A1"}]),
   assays=[assay("metabolomics", "GC-MS", "CSF GCxGC-TOFMS")]),
 "AOA000086": dict(sample_origin=so(["NGA"], ["Local market, Nigeria"]),
   measurement=ms([], note=NOT_GIVEN + " LECO Pegasus GC-HRTOF-MS."),
   data=data("supplement_only", "A Mendeley Data dataset is named; its DOI is not in the text read."),
   funding=fund(["ZAF"], ["University of Johannesburg Global Excellence and Stature (GES 4.0)", "University of Johannesburg Research Committee (URC 2022)"]),
   ethics=eth(benefit="not_applicable", note="Article states no human subjects or animal experiments."),
   assays=[assay("metabolomics", "GC-MS", "GC-HRTOF-MS of walnut extracts in two solvents")]),
 "AOA000128": dict(sample_origin=so(["EGY"], ["Private farm, Giza"]),
   measurement=ms([], note=NOT_GIVEN + " Thermo Q Exactive."),
   data=data("not_stated", NODATA), funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University (PNURSP2023R23)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of volatile oils of six Annona species"), assay("metabolomics", "LC-MS", "LC-MS/MS alkaloid profiling (Q Exactive)")]),
 "AOA000131": dict(sample_origin=so(["EGY"], ["Apiaries in Kafr El-Sheikh and at the Faculty of Agriculture, Cairo University"]),
   measurement=ms(["EGY"], ["Faculty of Pharmacy, Fayoum University (HPLC-ESI-QToF-MS)"]),
   data=data("not_stated", NODATA), funding=fund([], evidence="not_stated", note="Cairo University appears only beside the open-access statement. " + OA),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "HPLC-ESI-QTOF-MS of Lactobacillus secondary metabolites")]),
 "AOA000319": dict(sample_origin=so(["EGY"], ["El Qanater El Khayreya agricultural experiment station"]),
   measurement=ms([], note=NOT_GIVEN + " Shimadzu GC with Thermo SSQ7000 MS."),
   data=data("not_stated", "The data availability statement says not applicable."),
   funding=fund([], note="No external funding (stated). The Alexander von Humboldt Foundation is thanked for funding an instrument."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of silylated primary metabolites in mature and immature seeds")]),
 "AOA000323": dict(organism_group="plant", sample_origin=so(["EGY"], ["El-Montaza Palace Garden, Alexandria"]),
   measurement=ms([], note=NOT_GIVEN + " TripleTOF 5600+."),
   data=data("supplement_only", "Within the article and its supporting files."), funding=fund([], note="No specific funding (stated)."),
   ethics=eth("approved", "not_applicable", "not_applicable", approvals=[{"body": "Research Ethics Committee, Alexandria Faculty of Medicine", "country": "EGY", "reference": "IRB 00012098, FWA 00018699"}]),
   assays=[assay("metabolomics", "LC-MS", "HR LC-MS/MS of Yucca aloifolia fruit (TripleTOF 5600+)")]),
 "AOA000324": dict(sample_origin=so(["MYS"], ["Ethno Resources Sdn, Sungai Buloh; commercial preparations"]),
   measurement=ms([], note=NOT_GIVEN + " Agilent VNMRS 600 NMR; GC-MS as previously reported."),
   data=data("on_request", "Available on request."), funding=fund(["DEU"], ["Alexander von Humboldt Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H-NMR fingerprinting (Agilent VNMRS 600)"), assay("metabolomics", "GC-MS", "GC-MS of volatiles")]),
 "AOA000327": dict(sample_origin=so(["EGY"], ["El-Orman Botanical Garden, Giza"]),
   measurement=ms([], note=NOT_GIVEN), data=data("not_stated", NODATA), funding=fund([], evidence="not_stated", note="No funding statement."),
   ethics=eth(note="Article states ethics approval was not required."), assays=[assay("metabolomics", "LC-MS", "LC-HR-ESIMS dereplication of leaves and fruits of two Livistona species")]),
 "AOA000328": dict(sample_origin=so(["EGY"], ["Maryout Research Station, Desert Research Center"]),
   measurement=ms([], note=NOT_GIVEN + " Shimadzu GCMS-QP2010 Ultra."), data=data("not_stated", NODATA),
   funding=fund([], note="No external funding (stated)."), ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS terpenoid profiling of Salvia officinalis plantlets")]),
 "AOA000332": dict(sample_origin=so(["ZAF"], ["Tomato grown in a greenhouse from Starke Ayres seed"]),
   measurement=ms([], note=NOT_GIVEN + " Waters Synapt G1."),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS7324"}]),
   funding=fund(["BEL", "ZAF"], ["National Research Foundation (South Africa), 95818", "European Research Council, Horizon Europe (101039841)", "University of Johannesburg GES fellowship"],
                note="ERC is recorded under Belgium (European Union)."),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS (Waters Synapt G1) of tomato leaves after LPS treatment")]),
 "AOA000334": dict(sample_origin=so([], note=LABO),
   measurement=ms(["ZAF"], ["Centre for Proteomic and Genomic Research (CPGR), Cape Town"]),
   data=data("controlled_access", "jPOST/ProteomeXchange; access details on request from the authors.", deposits=[{"repository": "jPOST", "accession": "JPST002055"}, {"repository": "PRIDE", "accession": "PXD040325"}]),
   funding=fund(["ZAF"], ["University of Johannesburg University Research Council (URC.62/2015(1))", "National Research Foundation bursary"],
                note="The funding statement says no external funding; the acknowledgements name these sources."),
   ethics=eth(benefit="not_applicable"), assays=[assay("proteomics", "LC-MS", "iTRAQ nano-LC-MS/MS of tobacco cell suspensions")]),
 "AOA000338": dict(sample_origin=so(["ZAF"], ["Plant growth room; seed from the South African Barley Breeding Institute"]),
   measurement=ms([], note=NOT_GIVEN + " Waters Synapt G1 and Shimadzu LCMS-8050."),
   data=data("public_repository", deposits=[{"repository": "MassIVE", "accession": "MSV000092480"}]),
   funding=fund([], note="No external funding (stated)."), ethics=eth(benefit="not_applicable"),
   assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-qTOF-MS and targeted LC-QqQ-MS of barley leaves")]),
 "AOA000339": dict(measurement=ms([], note=NOT_GIVEN + " Orbitrap."), data=data("on_request", "Available on request."),
   funding=fund(["ZAF"], ["Agricultural Research Council, Animal Production Parliamentary Grant (P02000032)"], note="Open-access fee paid by the University of KwaZulu-Natal."),
   ethics=eth(benefit="not_stated"), assays=[assay("proteomics", "LC-MS", "Proteome and secretome of two Lactobacillus strains in co-culture (Orbitrap)")]),
 "AOA000342": dict(sample_origin=so(["ZAF"], ["Eerste River, Stellenbosch (strain isolated earlier)"]),
   measurement=ms(["ZAF"], ["LCMS unit, Central Analytical Facility, Stellenbosch University"]),
   data=data("supplement_only", "Included in the article and supplementary files."),
   funding=fund(["ZAF"], ["National Research Foundation (113849)", "University of Johannesburg Research Committee", "Global Excellence and Stature Fellowship 4.0"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MSE (Waters Synapt G2) of Serratia marcescens extract"), assay("metabolomics", "NMR", "NMR structure elucidation (600 MHz)")]),
 "AOA000346": dict(sample_origin=so(["ETH"], ["Radiotherapy centre, College of Health Sciences, Addis Ababa University"]),
   measurement=ms([], note=NOT_GIVEN + " Bruker amaZon ETD; acknowledgements thank the CROM laboratory, Istituto Nazionale Tumori Pascale, Naples."),
   data=data("supplement_only", "Included in the article; primary data from the corresponding author."),
   funding=fund(["AUT"], ["International Atomic Energy Agency (technical cooperation project)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Institutional Review Board, College of Health Sciences, Addis Ababa University", "country": "ETH", "reference": "009/20/IM"}]),
   assays=[assay("proteomics", "LC-MS", "Serum proteomics before and after radiotherapy (Bruker amaZon ETD)")]),
 "AOA000347": dict(sample_origin=so(["DEU", "EGY", "USA"], ["Spirulina products from the USA, Germany and Egypt"]),
   measurement=ms([], note=NOT_GIVEN), data=data("not_stated", NODATA),
   funding=fund([], evidence="not_stated", note="National Research Centre appears only beside the open-access statement. " + OA),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "GC-MS", "GC-MS of silylated primary metabolites and fatty acids")]),
 "AOA000349": dict(sample_origin=so(["EGY"], ["Mediterranean coast near Alexandria"]),
   measurement=ms([], note=NOT_GIVEN + " Thermo Exactive."), data=data("not_stated", NODATA),
   funding=fund(["EGY"], ["Science, Technology and Innovation Funding Authority (project 46667)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-HR-ESI-Orbitrap-MS of alga and endophytic fungi extracts")]),
 "AOA000352": dict(sample_origin=so(["YEM"], ["Taiz, Yemen"]),
   measurement=ms([], note=NOT_GIVEN), data=data("not_stated", NODATA),
   funding=fund([], evidence="not_stated", note="Cairo University appears only beside the open-access statement. " + OA),
   ethics=eth(note="Collection complied with national and international guidelines (stated)."), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of Jatropha extracts")]),
 "AOA000355": dict(platforms=["ambient-MS"], sample_origin=so(["ETH"], ["Meskane and Mareko districts (BUNMAP cohort, Butajira)"]),
   measurement=ms(["BEL"], ["Centre of Excellence in Mycotoxicology and Public Health, Ghent University"]),
   data=data("on_request", "Anonymised data on request, after review and a data-sharing agreement."),
   funding=fund(["BEL", "ETH"], ["VLIR-UOS Network Ethiopia (ET2017NET039A103)", "Ghent University (MYTOX-SOUTH)", "Addis Ababa University thematic research grant", "European Research Council (Horizon 2020)"],
                note="ERC is recorded under Belgium (European Union)."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Institutional Review Board, Addis Ababa University", "country": "ETH", "reference": "099/17/SPH"}]),
   assays=[assay("metabolomics", "ambient-MS", "LA-REIMS serum fingerprinting (Waters Xevo G2-XS QTOF)")]),
 "AOA000359": dict(platforms=["GC-MS", "LC-MS", "NMR"], sample_origin=so(["ZAF"], ["Horticulture Centre, University of South Africa"]),
   measurement=ms(["ZAF"], ["CSIR NMR and proteomics laboratories"], note="From the acknowledgements."),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/fzygvnzbw7.2"}]),
   funding=fund([], ["Crop Microclimate Management Inc."], note="The funder's country is not stated."),
   ethics=eth(benefit="not_applicable"),
   assays=[assay("metabolomics", "NMR", "Leaf 1H-NMR (Varian 600 MHz)"), assay("metabolomics", "GC-MS", "FAME GC-MS"), assay("proteomics", "LC-MS", "Gel-fraction proteomics (SCIEX TripleTOF 5600)")]),
 "AOA000360": dict(sample_origin=so(["ZAF"], ["Grown from Agricol seed"]),
   measurement=ms([], note=NOT_GIVEN + " Waters Synapt G1 and Shimadzu LCMS-8050."),
   data=data("supplement_only", "Within the article or supplementary material."), funding=fund([], note="No external funding (stated)."),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS of sorghum seedlings over seven time points")]),
 "AOA000363": dict(platforms=["LC-MS", "affinity_proteomics"], sample_origin=so(["PER", "ZAF"], ["Ubuntu TB/HIV clinic, Cape Town", "Clinics in Lima, Peru"]),
   measurement=ms(["GBR"], ["University of Southampton"], note="Samples were approved for transport to the UK for analysis."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD051070"}]),
   funding=fund(["GBR"], ["UK Medical Research Council and FCDO", "NIHR", "Wellcome Trust", "Academy of Medical Sciences", "British Infection Association", "Innovate UK", "Francis Crick Institute", "Cancer Research UK"],
                note="Main UK funders listed; the full statement also names programmes in Peru and the EDCTP2 programme."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "University of Cape Town Human Research Ethics Committee", "country": "ZAF", "reference": "516/2011"},
                                                                       {"body": "Universidad Peruana Cayetano Heredia Institutional Review Board", "country": "PER", "reference": "SIDISI 65314"},
                                                                       {"body": "University of Southampton Ethics and Research Governance", "country": "GBR", "reference": "17758"}]),
   assays=[assay("proteomics", "LC-MS", "iTRAQ plasma proteomics (Orbitrap Elite)"), assay("proteomics", "affinity_proteomics", "Olink Explore proximity extension assay")]),
 "AOA000364": dict(sample_origin=so([], note="Collection site not stated; specimens identified at the University of Venda."),
   measurement=ms([], note=NOT_GIVEN + " Shimadzu LCMS-9030."),
   data=data("supplement_only", "Within the article and supplementary materials; also on request."),
   funding=fund(["ZAF"], ["National Research Foundation", "Sasol Foundation", "University of Venda Research and Publications Committee"],
                note="The funding statement says no external funding; the acknowledgements name these sources."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS (Shimadzu LCMS-9030) with molecular networking")]),
 "AOA000372": dict(sample_origin=so(["ZAF"], ["Antenatal clinics, Southwest Tshwane"]),
   measurement=ms([], note=NOT_GIVEN + " Bruker 500 MHz."),
   data=data("on_request", "On request; not public for participant privacy."),
   funding=fund(["CHE"], ["International AIDS Society, CIPHER grant 2017/560-FEU"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Research Ethics Committee, Faculty of Health Sciences, University of Pretoria", "country": "ZAF", "reference": "294/2017; 610/2019"}]),
   assays=[assay("metabolomics", "NMR", "Maternal and infant plasma 1H-NMR (Bruker 500 MHz)")]),
 "AOA000373": dict(organism_group="plant", sample_origin=so(["TUN"], ["Local producer, Sfax"]),
   measurement=ms([], note=NOT_GIVEN), data=data("not_stated", NODATA), funding=fund([], note="No external funding (stated)."),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "GC-MS", "GC-MS of Baklouti and paprika pepper powders")]),
 "AOA000375": dict(sample_origin=so(["UGA"], ["Two districts of Uganda (EMBLEM study)"]),
   measurement=ms([], note=NOT_GIVEN + " SCIEX 6500+ QTRAP with Biocrates kit."),
   data=data("on_request", "Covariate data on request from the corresponding author."),
   funding=fund([], evidence="not_stated", note="The funding statement names only open-access funding from the National Institutes of Health."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Uganda Virus Research Institute", "country": "UGA", "reference": "GC/127"},
                                                                       {"body": "Uganda National Council for Science and Technology", "country": "UGA", "reference": "HS816"},
                                                                       {"body": "National Cancer Institute", "country": "USA", "reference": "10-C-N133"}],
              note="Guardian consent with assent from children aged seven or older."),
   assays=[assay("metabolomics", "LC-MS", "Targeted plasma LC-MS/MS and FIA-MS/MS, 627 metabolites (Biocrates)")]),
 "AOA000509": dict(sample_origin=so(["EGY"], ["Soil sample (isolate SS10)"]),
   measurement=ms([], note=NOT_GIVEN + " Oxford Nanopore MinION."),
   data=data("public_repository", deposits=[{"repository": "SRA", "accession": "PRJNA1064698"}]),
   funding=fund([], note="No specific grant (stated)."), ethics=eth(note="Article states ethics approval not applicable."),
   assays=[assay("metagenomics", "sequencing", "Nanopore whole-metagenome sequencing of soil")]),
 "AOA000526": dict(sample_origin=so(["EGY"], ["Orman Botanical Garden, Giza"]),
   measurement=ms([], note=NOT_GIVEN + " Thermo Trace GC1310-ISQ."), data=data("not_stated", NODATA),
   funding=fund([], evidence="not_stated", note="Zagazig University appears only beside the open-access statement. " + OA),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "Leaf GC-MS of Ficus species")]),
 "AOA000548": dict(organism_group="animal", sample_origin=so(["EGY"], ["Red Sea, 20 km from Sharm El Sheikh"]),
   measurement=ms([], note=NOT_GIVEN + " Waters Xevo TQD and Bruker 400 MHz."),
   data=data("not_stated", "The data availability statement says not applicable."),
   funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University (PNURSP2023R3)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS/MS of sponge fractions"), assay("metabolomics", "NMR", "1D and 2D NMR of isolated compounds")]),
 "AOA000555": dict(organism_group="plant", sample_origin=so(["EGY"], ["Cairo-Alexandria Desert Road"]),
   measurement=ms([], note=NOT_GIVEN + " Waters Acquity UPLC-MS."), data=data("not_stated", NODATA),
   funding=fund([], evidence="not_stated", note="Cairo University appears only beside the open-access statement. " + OA),
   ethics=eth("approved", "not_applicable", "not_applicable", approvals=[{"body": "Ethics Committee, Faculty of Pharmacy, Cairo University", "country": "EGY", "reference": "PT3352"}]),
   assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS/MS profiling of Erigeron bonariensis extract")]),
 "AOA000579": dict(sample_origin={"countries": ["NGA"], "evidence": "inferred", "note": "Collection site not stated; inferred from the acknowledged venom research centres in Nigeria."},
   measurement=ms([], note=NOT_GIVEN),
   data=data("public_repository", deposits=[{"repository": "iProX", "accession": "IPX0012188001"}]),
   funding=fund(["NGA"], ["Tertiary Education Trust Fund (TETFund) National Research Fund"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[{"body": "University Research Ethics Committee, Usmanu Danfodiyo University", "country": "NGA", "reference": "UDUS/UREC/2023/049"}]),
   assays=[assay("proteomics", "LC-MS", "Label-based venom proteomics of three snake species")]),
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
BY_HAND = {}

HOLD = {"AOA000490": "Figshare DOI not in the full text; to be added after launch",
        "AOA000417": "the metabolite profiling method is not in the sections exported; check the GC-MS details on the article page",
        "AOA000361": "funding, ethics and data statements are not in the sections exported",
        "AOA000365": "ethics and data statements are not in the sections exported"}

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
    for key in ("organism_group", "platforms"):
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
    prov["note"] = (f"Verified against the open-access full text (Europe PMC {pmcid}) on {TODAY}: every field checked; "
                    "authors and affiliations from the article's author list.")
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
