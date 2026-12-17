"""Verify batch 9: forty records checked field by field against the relevant article sections
(candidates/verify/second batch_8.zip export (40 records), reviewed 12 December 2026).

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
 "AOA000007": dict(sample_origin=so(["ZAF"], ["Wild Salvia africana-lutea populations along the South African coast"]),
   measurement=ms(["FRA", "ZAF"], ["NMR Biomedical Laboratory, Toulouse III University", "PROMEC Unit, Medical Research Council, Tygerberg", "Central Analytical Facility, Stellenbosch University"],
                  note="From the acknowledgements: NMR at Toulouse III; work partly at the MRC PROMEC unit; Central Analytical Facility staff assisted. Which platform ran where is not stated."),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["National Research Foundation", "Division of Research Development, Stellenbosch University"]),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "ZAF"}], note="Collection permit from CapeNature (acknowledgements)."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of leaf extracts"), assay("metabolomics", "LC-MS", "UPLC-QTOF-MS (Waters SYNAPT G2)"), assay("metabolomics", "NMR", "1H NMR (Bruker Avance 500)")]),
 "AOA000009": dict(sample_origin=so(["ZAF"], ["Bolahlakgomo area, Lepelle-Nkumpi Municipality, Limpopo"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["South African Medical Research Council (South African National Treasury funds)"]),
   ethics=eth(note="Plant extract tested on cultured cell lines."), assays=[assay("proteomics", "gel_based", "2D gel proteomics of extract-treated cancer cells")]),
 "AOA000071": dict(sample_origin=so(["EGY"], ["Rice Research Department, Sakha, Kafr El-Sheikh (cultivar seed)"]), measurement=ms([], note=NG + " Agilent 7890B/5977A GC-MS."),
   data=data("supplement_only", "Data in the article; datasets on reasonable request."), funding=fund([], note=OA_ONLY),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "Tissue-specific GC-MS metabolomics of rice under drought")]),
 "AOA000072": dict(sample_origin=so(["EGY"], ["Orman Botanical Garden, Cairo"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund(["EGY"], ["Ain Shams University"], note="Ain Shams University is named in the publisher's funding metadata; the funding statement itself names only open-access support (STDF with EKB)."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of flower hexane extracts and oils"), assay("metabolomics", "LC-MS", "LC-MS/MS of methanol extracts")]),
 "AOA000100": dict(sample_origin=so(["NGA", "ZAF"], ["Markets in southwestern Nigeria", "Tshwane municipalities, Gauteng"]), measurement=ms([], note=NG + " Waters Xevo TQ-S, Quattro Premier XE and SYNAPT G2."),
   data=data("not_stated", NODATA),
   funding=fund(["BEL", "ITA", "KEN", "ZAF"], ["Organization for Women in Science for the Developing World", "DST-NRF Centre of Excellence in Food Security (University of Pretoria and University of the Western Cape)", "African Women in Agricultural Research and Development", "MYTOX-SOUTH, Ghent University", "Hercules infrastructure funding (AUGE/13/13)", "Special Research Fund, Ghent University"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Secondary metabolite and mycotoxin profiling of food-borne fungi")]),
 "AOA000220": dict(sample_origin=so(["EGY"], ["Tanta University Hospital, Tanta"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS105"}]), funding=fund(["USA"], ["National Institutes of Health (R01CA143420)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Tanta University Ethical Committee", "EGY", "113/03/10")]),
   assays=[assay("metabolomics", "GC-MS", "Untargeted GC-TOF-MS and targeted GC-qMS plasma metabolomics")]),
 "AOA000222": dict(sample_origin=so(["EGY"], ["National Heart Institute, Giza"]),
   measurement=ms([], note=NG + " The acknowledgements thank the Humboldt Foundation for providing SPME-GC/MS and the Leibniz Institute of Plant Biochemistry for NMR assistance."),
   data=data("not_stated", NODATA), funding=fund(["DEU"], ["Alexander von Humboldt Foundation"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Review Committee, German University in Cairo", "EGY")]),
   assays=[assay("metabolomics", "GC-MS", "GC/MS serum metabolite and fatty acid profiling"), assay("metabolomics", "NMR", "1H NMR serum fingerprinting")]),
 "AOA000228": dict(sample_origin=so(["KEN"], ["International Livestock Research Institute, Kenya"]),
   measurement=ms(["GBR"], ["Target Discovery Institute Mass Spectrometry Laboratory"]),
   data=data("not_stated", NODATA + " Proteins are listed in the supplementary tables."),
   funding=fund(["GBR", "KEN", "USA"], ["CGIAR Research Program on Livestock and Fish (Kenya)", "USAID Feed the Future and USDA-ARS Norman Borlaug Commemorative Research Initiative (58-5348-2-117F)", "Department for International Development, UK", "Bill & Melinda Gates Foundation (OPP1078791)"],
              note="The CGIAR programme is recorded under Kenya as the article states."),
   ethics=eth("approved", "not_applicable", "not_applicable", approvals=[ap("ILRI Institutional Animal Care and Use Committee", "KEN", "2014.01")]),
   assays=[assay("proteomics", "LC-MS", "Theileria parva sporozoite proteome (Q Exactive)")]),
 "AOA000231": dict(sample_origin=so(["SLE"], ["Kenema Government Hospital, Lassa Fever Ward"]),
   measurement=ms(["USA"], ["Mass Spectrometry Core, Montana State University"], note="From the acknowledgements."),
   data=data("public_repository", "Raw data in XCMS Public, searchable by the project name.",
             deposits=[{"repository": "XCMS Online (XCMS Public)", "accession": "Lassa_Serum_PLOS_NTD", "operator_country": "USA"}]),
   funding=fund(["USA"], ["National Institutes of Health", "Bill & Melinda Gates Foundation", "Paul G. Allen Family Foundation"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Tulane University Institutional Review Board", "USA"), ap("Sierra Leone Ethics and Scientific Research Committee", "SLE")],
              note="Parents or guardians consented for children."),
   assays=[assay("metabolomics", "LC-MS", "Untargeted serum metabolomics of Lassa fever patients")]),
 "AOA000235": dict(sample_origin=so(["AUS", "JPN", "NOR", "USA", "ZAF"], ["Perth", "Chiba", "Oslo", "Detroit", "Cape Town"]),
   measurement=ms(["CAN"], ["The Metabolomics Innovation Centre, Edmonton"]), data=data("not_stated", NODATA),
   funding=fund(["CAN", "CHE", "USA"], ["Worldwide Universities Network", "Canadian Institutes of Health Research", "Medela AG (unrestricted grant)"],
              note="The Worldwide Universities Network is recorded under the address given in the article (USA)."),
   ethics=eth("approved", "not_stated", "not_applicable", approvals=[ap("Human Research Ethics Committee, The University of Western Australia", "AUS"), ap("Human Research Ethics Committee, Princess Margaret Hospital", "AUS"),
              ap("Committee on Human Research, Chiba University", "JPN"), ap("Institutional Review Board, Henry Ford Health System", "USA"), ap("Regional Committees for Medical and Health Research Ethics", "NOR"), ap("Human Research Ethics Committee, University of Cape Town", "ZAF")]),
   assays=[assay("metabolomics", "NMR", "1H NMR of human milk (Varian 500 MHz)")]),
 "AOA000238": dict(sample_origin=so(["EGY"], ["Medical Research Institute Hospital, Alexandria University"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Committee, Medical Research Institute, Alexandria University", "EGY")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS plasma metabolomics")]),
 "AOA000241": dict(sample_origin=so(["GMB", "ZAF"], ["Adolescent Cohort Study, South Africa (discovery)", "GC6-74 household contacts, The Gambia (validation)"]),
   measurement=ms([], note=NG + " SomaLogic Assay Services are thanked for assistance with the assay."),
   data=data("supplement_only", "Within the manuscript and supporting information."),
   funding=fund(["USA", "ZAF"], ["Bill & Melinda Gates Foundation (OPP1091720; OPP1023483; OPP1065330; OPP1177290; GC6-74 37772; GC12 37885)", "SAMRC Strategic Health Innovation Partnerships (Department of Science and Technology funds)", "National Institutes of Health (U01AI115619)", "National Research Foundation (86535)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, University of Cape Town", "ZAF", "045/2005"), ap("Joint MRC and Gambian Government Ethics Committee", "GMB", "SCC.1141vs2")],
              note="Adolescents: parental consent with written assent."),
   assays=[assay("proteomics", "affinity_proteomics", "SOMAscan plasma proteomics")]),
 "AOA000245": dict(sample_origin=so(["ZAF"], ["African-PREDICT study, Hypertension Research and Training Clinic, North-West University"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["GBR", "ZAF"], ["South African Medical Research Council", "SARChI, Department of Science and Technology and National Research Foundation (UID86895)", "SAMRC SHIP (National Department of Health funds)", "GlaxoSmithKline R&D Africa NCD Open Lab", "UK Medical Research Council and Newton Fund", "Pfizer (South Africa)", "Novartis (South Africa)", "Medi Clinic Hospital Group", "Roche Diagnostics (in kind)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00001-12-A1")]),
   assays=[assay("metabolomics", "NMR", "1H NMR"), assay("metabolomics", "LC-MS", "LC-MS/MS"), assay("metabolomics", "GC-MS", "GC-TOF-MS")]),
 "AOA000252": dict(sample_origin=so(["EGY"], ["Experimental Station of Medicinal and Aromatic Plants, Faculty of Pharmacy, Cairo University, Giza"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-HRMS (Exactive) of plant extracts")]),
 "AOA000255": dict(platforms=["LC-MS", "NMR", "sequencing"], sample_origin=so(["ZAF"], ["Telperion Nature Reserve, Mpumalanga"]),
   measurement=ms(["ZAF"], ["Inqaba Biotechnology, Pretoria (16S and ITS sequencing)"], note="Location of the NMR and LC-MS instruments not given."),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/59c4853by5.1"}]),
   funding=fund(["ZAF"], ["National Research Foundation (11282)", "E Oppenheimer and Sons"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of soil"), assay("metabolomics", "LC-MS", "LC-MS of soil"), assay("metagenomics", "sequencing", "16S rRNA and ITS amplicon sequencing (Illumina MiSeq)")]),
 "AOA000258": dict(sample_origin=so(["ESP", "MOZ"], ["Complexo Hospitalario Universitario de Pontevedra", "Maputo Region"]),
   measurement=ms(["ESP"], ["Proteomics Facility, University of Vigo (CACTI)"]),
   data=data("public_repository", deposits=[{"repository": "MassIVE", "accession": "MSV000083645"}]),
   funding=fund(["BEL"], ["European Union Horizon 2020, EMI-TB (643558)"], note=EU),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Spanish National Bioethics Committee", "ESP"), ap("Mozambican National Bioethics Committee", "MOZ", "298/CNBS/15")]),
   assays=[assay("proteomics", "LC-MS", "Serum shotgun proteomics (LTQ-Orbitrap Elite)")]),
 "AOA000263": dict(sample_origin=so(["MAR"], ["Microalgae from Moroccan aquatic ecosystems (MAScIR collection); tomato plants grown in a phytotron"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["MAR"], ["MESRSFC and CNRST Morocco (PPR2)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of tomato leaf metabolites")]),
 "AOA000264": dict(sample_origin=so(["ZWE"], ["Madziwa"]), measurement=ms(["JPN"], ["Human Metabolome Technologies, Yamagata"]),
   data=data("public_repository", "Raw metabolite data in Edinburgh DataShare.", deposits=[{"repository": "Edinburgh DataShare", "accession": "10.7488/ds/2930", "operator_country": "GBR"}]),
   funding=fund(["CHE", "GBR", "USA"], ["Thrasher Research Fund (12440)", "Wellcome Trust (108061/Z/15/Z)", "Oak Foundation", "Darwin Trust of Edinburgh", "NIHR Global Health Research programme (16/136/33)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Medical Research Council of Zimbabwe", "ZWE", "MRCZ/A/1964"), ap("University of Edinburgh", "GBR", "fmutapi-0002")],
              note="Consent from parents or guardians."),
   assays=[assay("metabolomics", "CE-MS", "CE-TOF-MS serum metabolomics")]),
 "AOA000286": dict(measurement=ms([], note=NG + " LECO Pegasus GC-HRTOF-MS."), data=data("supplement_only", "In the article, supplementary material or cited sources."),
   funding=fund(["ZAF"], ["National Research Foundation (120751)", "NRF National Equipment Programme (99047)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-HRTOF-MS of Bambara groundnut and dawadawa")]),
 "AOA000359": dict(platforms=["GC-MS", "LC-MS", "NMR"], sample_origin=so(["ZAF"], ["Horticulture Centre, University of South Africa, Gauteng"]),
   measurement=ms(["ZAF"], ["CSIR NMR and Proteomics laboratories"], note="From the acknowledgements."),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/fzygvnzbw7.2"}]),
   funding=fund([], ["Crop Microclimate Management Inc."], note="The funder's country is not given in the article."),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of soybean leaves"), assay("metabolomics", "GC-MS", "GC-MS of soybean leaves"), assay("proteomics", "LC-MS", "Leaf proteomics")]),
 "AOA000361": dict(sample_origin=so(["ZAF"], ["Masiphumelele and Ocean View, Cape Town"]), measurement=ms([], note=NG + " Pegasus 4D GCxGC-TOFMS."),
   data=data("public_repository", deposits=[{"repository": "BioStudies", "accession": "S-BSST1726", "operator_country": "GBR"}]),
   funding=fund(["USA", "ZAF"], ["National Research Foundation (129871)", "South African Medical Research Council (MRC-RFA-UFSP-01-2013/CCAMP)", "NIAID, National Institutes of Health (R01AI147347)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, North-West University", "ZAF", "NWU-00355-20-A1; sub-study NWU-00355-20-A1-04"), ap("Human Research Ethics Committee, University of Cape Town", "ZAF", "680/2013")]),
   assays=[assay("metabolomics", "GC-MS", "Untargeted urine GCxGC-TOFMS")]),
 "AOA000365": dict(sample_origin=so(["NGA"], ["AADM longitudinal sub-study site, Ibadan"]),
   measurement=ms(["USA"], ["Metabolon"]),
   data=data("controlled_access", deposits=[{"repository": "dbGaP", "accession": "phs001844.v1.p1"}]),
   funding=fund(["USA"], ["Intramural Research Program, National Institutes of Health (NHGRI, NIDDK, Center for Information Technology, Office of the Director)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("NIH/NHGRI Institutional Review Board", "USA", "09-HG-N070"), ap("National Health Research Ethics Committee of Nigeria", "NGA", "NHREC/01/01/2007-26/01/2023F")]),
   assays=[assay("metabolomics", "LC-MS", "Untargeted plasma metabolomics (Metabolon)")]),
 "AOA000375": dict(platforms=["DI-MS", "LC-MS"], sample_origin=so(["UGA"], ["EMBLEM study, two districts in Uganda"]),
   measurement=ms(["USA"], ["Trans-NIH Metabolomics Core Facility"], note="From the acknowledgements."),
   data=data("on_request", "Covariate data on request from the corresponding author; study forms on the EMBLEM website."),
   funding=fund(["CHN", "USA"], ["Intramural Research Program, Division of Cancer Epidemiology and Genetics, NCI (HHSN261201100063C; HHSN261201100007I)", "NIAID, NIEHS and NIA intramural programmes", "National Natural Science Foundation of China (82100949)", "Hunan Province Outstanding Young Investigator Award (2022JJ10094)", "Central South University (2023QYJC008)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Uganda Virus Research Institute", "UGA", "GC/127"), ap("Uganda National Council for Science and Technology", "UGA", "HS816"), ap("National Cancer Institute", "USA", "10-C-N133")],
              note="Guardian consent, with assent from children aged seven or older."),
   assays=[assay("metabolomics", "LC-MS", "Targeted plasma metabolomics (Biocrates kit, 6500+ QTRAP)"), assay("metabolomics", "DI-MS", "Flow injection analysis-MS/MS")]),
 "AOA000482": dict(sample_origin=so(["GHA", "USA"], ["Market in Tamale, northern Ghana", "Common bean flour from ADM Edible Bean Specialties (comparator)"]),
   measurement=ms(["USA"], ["ARC-BIO, Colorado State University, Fort Collins", "Metabolon, Durham, NC"]),
   data=data("not_stated", NODATA), funding=fund(["USA"], ["USAID Feed the Future Innovation Lab for Legume Systems Research (7200AA18LE00003)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Non-targeted metabolomics on two platforms")]),
 "AOA000508": dict(sample_origin=so(["ZAF"], ["Moringa farm, Lebowakgomo, Limpopo"]), measurement=ms([], note=NG + " Waters Synapt UHPLC-HDMS."),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["University of Johannesburg", "NEP/RISP programme (instrument)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-QTOF-MS of pressurised hot water extracts")]),
 "AOA000521": dict(organism_group="plant", sample_origin=so(["ZAF"], ["Taung Experimental Farm, North West Department of Agriculture and Rural Development"]),
   measurement=ms(["ZAF"], ["LCMS Lab, Stellenbosch University"], note="From the acknowledgements."),
   data=data("on_request", "Available on request from the corresponding author."), funding=fund(["ZAF"], ["National Research Foundation (118245)", "University of South Africa"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS of Amaranthus cruentus grains")]),
 "AOA000567": dict(sample_origin=so(["BEN"], ["Cashew nut sampling sites in Benin"]),
   measurement=ms(["DNK"], ["DTU Metabolomics Platform, Technical University of Denmark"], note="From the acknowledgements (access to the UHPLC-QTOF instrument)."),
   data=data("supplement_only", "Within the paper and supporting information."),
   funding=fund(["BEL"], ["European Commission FP7 project MycoRed (KBBE-2007-222690-2)"], note=CONFLICT + " " + EU),
   ethics=eth(note="Sampling with the permission of IITA Benin and the Beninese Government; no other permissions were required (as stated)."),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-QTOF secondary metabolite profiling of Aspergillus section Nigri")]),
 "AOA000570": dict(sample_origin=so(["GMB", "NGA"], ["Royal Victoria Teaching Hospital, Bansang Hospital and MRC Unit Fajara", "Jos University Teaching Hospital"]),
   measurement=ms([], note=NG), data=data("not_stated", NODATA),
   funding=fund(["BEL", "GBR", "USA"], ["Medical Research Council (The Gambia)", "EU FP7 Prolifica (265994)", "National Cancer Institute (N02CP40521)", "American Cancer Society (MRSG-07-284-01-CCE)", "NIHR Oxford Biomedical Research Centre", "NIHR Biomedical Facility, Imperial College London"],
              note="MRC The Gambia is recorded under the United Kingdom. " + EU),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Joint Gambia Government/MRC Unit and LSHTM Scientific Coordinating and Ethics Committees", "GMB", "1154"), ap("Research and Ethics Committee, University of Jos", "NGA")]),
   assays=[assay("proteomics", "LC-MS", "Label-free plasma proteomics (Q-TOF Premier)")]),
 "AOA000572": dict(sample_origin=so(["ZAF"], ["Brooklyn Chest Hospital, Cape Town"]), measurement=ms([], note=NG), data=data("not_stated", NODATA),
   funding=fund(["BEL", "GBR", "ZAF"], ["South African Medical Research Council", "National Research Foundation (64760; 64787; 85858; 96841)", "Wellcome Trust (098316; 084323; 088316)", "European Union FP7 (305578; IRSES)"], note=EU),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, University of Cape Town", "ZAF", "049/2009")]),
   assays=[assay("proteomics", "LC-MS", "PBMC proteomics (LTQ Orbitrap Velos)")]),
 "AOA000573": dict(sample_origin=so(["DZA"], ["Durum wheat fields, Bou-Saada region"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA + " The strain's genome sequence is deposited in GenBank."), funding=fund(["DZA"], ["Algerian Ministry of Higher Education and Scientific Research"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "HPLC-HRMS (LTQ Orbitrap) of bacterial metabolites"), assay("metabolomics", "GC-MS", "GC-MS of volatile organic compounds")]),
 "AOA000574": dict(sample_origin=so(["RWA"], ["University Teaching Hospital of Kigali", "University Teaching Hospital of Butare"]),
   measurement=ms(["SWE"], ["Proteomics Core Facility, Sahlgrenska Academy, University of Gothenburg"]),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD029798"}]),
   funding=fund(["SWE"], ["Assar Gabrielsson Foundation (FB19-59)", "Gosta Milton Donation Foundation", "Serena Ehrenstrom and Torsten och Sara Jansson foundations", "Swedish International Development Cooperation Agency", "Wilhelm and Martina Lundgren Foundation (2019-2833)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board, College of Medicine and Health Sciences, University of Rwanda", "RWA"), ap("Regional Ethical Review Board in Gothenburg", "SWE")]),
   assays=[assay("proteomics", "LC-MS", "Quantitative cervical proteomics")]),
 "AOA000576": dict(sample_origin=so(["KEN", "MWI"], ["Kilifi County Hospital; Coast General Teaching and Referral Hospital, Mombasa", "Queen Elizabeth Central Hospital"]),
   measurement=ms(["CAN"], ["The Metabolomics Innovation Centre (metabolomics)"], note="Location of the proteomics instrument not given."),
   data=data("public_repository", deposits=[{"repository": "MassIVE", "accession": "PXD022792"}]),
   funding=fund(["BEL", "CAN", "GBR", "USA"], ["Bill & Melinda Gates Foundation (OPP1131320)", "Thrasher Research Fund (9403; 15122)", "MRC/DfID/Wellcome Trust Global Health Trials Scheme (MR/M007367/1)", "Research Foundation Flanders", "VLIR-UOS Ghent University Global Minds Fund", "Canadian Institutes of Health Research (156307)", "Hospital for Sick Children and Ontario Graduate Scholarship"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("College of Medicine Research and Ethics Committee, University of Malawi", "MWI"), ap("KEMRI Scientific Ethical Review Committee", "KEN"), ap("Oxford Tropical Research Ethics Committee", "GBR"), ap("Hospital for Sick Children, Toronto", "CAN")],
              note="Consent from parents or caregivers."),
   assays=[assay("metabolomics", "LC-MS", "Targeted serum metabolomics (Biocrates p180)"), assay("metabolomics", "DI-MS", "Flow injection analysis (Biocrates p180)"), assay("proteomics", "LC-MS", "Untargeted plasma proteomics (Q Exactive)")]),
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
BY_HAND = {k: [{"surname": s, "given": g, "countries": c} for g, s, c in v] for k, v in {
    "AOA000359": [("Mhlonipheni Nhlakanipho", "Msomi", _Z), ("Gerhard", "Prinsloo", _Z), ("Noluyolo", "Nogemane", _Z)],
}.items()}

HOLD = {"AOA000011": "data availability statement not in the exported text", "AOA000305": "funding statement not in the exported text",
        "AOA000313": "data availability statement not in the exported text", "AOA000479": "funding statement not in the exported text",
        "AOA000519": "data availability statement not in the exported text", "AOA000490": "Figshare dataset named without its DOI"}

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
