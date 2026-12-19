"""Verify batch 13: records checked field by field against the relevant article sections
(candidates/verify/full_302.zip export, fourth tranche, reviewed 19 December 2026).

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
 "AOA000444": dict(organism_group="plant", sample_origin=so(["ETH"], ["Moyale, Dawa zone, Somali Region"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["ETH"], ["Armauer Hansen Research Institute (AHRI)"]),
   ethics=eth("approved", "not_applicable", "permits_held", approvals=[ap("AHRI/ALERT Ethics Review Committee", "ETH", "PO-37-21")], permits=[{"kind": "research_or_collection_permit", "country": "ETH"}],
              note="Permission to collect the plants was obtained from AHRI."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of stem extracts")]),
 "AOA000448": dict(organism_group="plant", sample_origin=so(["EGY"], ["Commercial farm, Al-Qanatir Al-Khayriyyah, Qalyubia"]), measurement=ms([], note=NG + " Sciex TripleTOF 5600+."),
   data=data("supplement_only", "In the article and its supplementary information."), funding=fund([], note="The article text that was checked has no funding statement.", evidence="not_stated"),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, Faculty of Pharmacy, Cairo University", "EGY", "MI (3694)")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS profiling of the spear extract")]),
 "AOA000449": dict(sample_origin=so(["EGY"], ["El Orman Garden, Giza"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["SAU"], ["Deanship of Research and Graduate Studies, King Khalid University (RGP1/132/46)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethical committee, Faculty of Pharmacy, Ain Shams University", "EGY", "ENREC-ASU-133")], note="Animal study."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of essential oils from four plant organs")]),
 "AOA000452": dict(sample_origin=so(["ZAF"], ["Greenhouse, UNISA Florida Campus, Johannesburg"]), measurement=ms([], note=NG + " Varian 600 MHz."),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note="The article states that the study received no external funding."),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of tomato fruit, leaf and stem")]),
 "AOA000453": dict(organism_group="environmental", omics_types=["metabolomics", "metagenomics"], platforms=["GC-MS", "sequencing"],
   sample_origin=so(["ZAF"], ["Petroleum refinery sludge, Durban", "University of Pretoria farm (manures)", "Farm soil, Tembisa, Gauteng"]),
   measurement=ms(["ZAF"], ["University of South Africa, Florida Campus (sequencing)"], note="Location of the GC-MS instrument not given."),
   data=data("public_repository", "Sequences in SRA; other data in the article.", deposits=[{"repository": "SRA", "accession": "PRJNA794053"}]),
   funding=fund(["ZAF"], ["National Research Foundation (PSTD2205035794)", "University of South Africa (APC)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("College of Agriculture and Environmental Sciences Health Research Ethics Committee, University of South Africa", "ZAF")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolite profiling during co-composting"), assay("metagenomics", "sequencing", "16S amplicon sequencing of compost communities (MiSeq)")]),
 "AOA000454": dict(sample_origin=so(["ZAF"], ["ARC, Mbombela", "Mkhuhlu, Bushbuckridge, Mpumalanga"]),
   measurement=ms(["ZAF"], ["Centre of Excellence in Mass Spectrometry for Southern Africa (CEMSSA), University of Venda"]),
   data=data("supplement_only", "Included in the article."), funding=fund(["ZAF"], ["National Research Foundation (scholarship PMDS22062728217)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS (Shimadzu LCMS-9030) with molecular networking")]),
 "AOA000456": dict(sample_origin=so(["ZAF"], ["Tshakhuma", "Ha-Masia", "University of Venda, Limpopo"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["ZAF"], ["National Research Foundation, Thuthuka (TTK22052313694)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS of plant-based soft porridge")]),
 "AOA000457": dict(sample_origin=so(["NGA"], ["Ofatedo Village, Lagelu LGA, Ibadan"]),
   measurement=ms(["ZAF"], ["University of Johannesburg (Waters SYNAPT XS HDMS)"], note="Location of the LECO Pegasus GC-TOF-MS not given."),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note="The funding statement reads 'The authors have nothing to report'.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-HDMS of leaf extracts"), assay("metabolomics", "GC-MS", "GC-TOF-MS of leaf extracts")]),
 "AOA000460": dict(sample_origin=so(["ZAF"], ["Amanzi Game Reserve, Brandfort, Free State"]), measurement=ms([], note=NG + " Agilent 6475 LC-MS/MS."),
   data=data("supplement_only", "In the supplementary information."), funding=fund(["ZAF"], ["National Research Foundation (85939)", "University of the Free State (27241)"]),
   ethics=eth("approved", "not_applicable", "permits_held", approvals=[ap("Animal Research Ethics Committee, University of the Free State", "ZAF", "UFS-AED2023/0082")],
              permits=[{"kind": "research_or_collection_permit", "country": "ZAF"}], note="DESTEA permit 202404000015454 and Section 20 permission under the Animal Diseases Act."),
   assays=[assay("metabolomics", "LC-MS", "Targeted LC-MS/MS of amino and organic acids in giraffe milk")]),
 "AOA000461": dict(sample_origin=so([], note="Laboratory knockout and wild-type mice; no field sampling."), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."),
   funding=fund(["USA", "ZAF"], ["National Research Foundation (several grants)", "South African Medical Research Council (doctoral fellowship; Self-Initiated Research Grant)", "CIDRI-Africa", "Fogarty International Center, National Institutes of Health"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Research Ethics Committee, University of Cape Town", "ZAF", "022/024")], note="Animal study."),
   assays=[assay("metabolomics", "GC-MS", "Untargeted GC-TOFMS of bronchoalveolar lavage fluid")]),
 "AOA000463": dict(organism_group="plant", sample_origin=so(["MAR"], ["Guenfouda, Jerada Province"]), measurement=ms(["FRA"], ["Bordeaux Metabolome Platform (MetaboHUB), Bordeaux"]),
   data=data("supplement_only", "Included in the article."),
   funding=fund(["ITA", "MAR"], ["Laboratory of Bioresources, Biotechnologies and Sustainable Development, Mohammed First University", "Italian National Recovery and Resilience Plan, NextGenerationEU (CN_00000033)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Institutional Ethics Committee, Mohammed First University", "MAR", "044/2024")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS (Orbitrap IQ-X) profiling of cladode extract")]),
 "AOA000464": dict(sample_origin=so(["ZAF"], ["Local market, Durban (white corn)"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request; not public."), funding=fund(["ZAF"], ["University of KwaZulu-Natal Research Office (224198855)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of fermented white corn steep liquor")]),
 "AOA000465": dict(sample_origin=so(["MAR"], ["MAScIR experimental farm, Rabat"]), measurement=ms([], note=NG + " Agilent 7890A GC-MS."),
   data=data("on_request", "The raw data will be made available by the authors."), funding=fund([], note="The article states that no financial support was received."),
   ethics=eth(), assays=[assay("lipidomics", "GC-MS", "GC-MS fatty acid profiling of durum wheat grain")]),
 "AOA000466": dict(sample_origin=so(["ZAF"], ["Tygerberg Hospital, Cape Town (paediatric CSF, 2010-2017)"]),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University"], note="From the acknowledgements, which thank Centre staff for analytical assistance."),
   data=data("on_request", "Available on request."), funding=fund(["ZAF"], ["Poliomyelitis Research Foundation (25/64)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "N16/11/142"), ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00063-18-A1")]),
   assays=[assay("metabolomics", "NMR", "1H NMR of CSF (Bruker Avance III HD 500)"), assay("metabolomics", "GC-MS", "GCxGC-TOF/MS of CSF")]),
 "AOA000468": dict(sample_origin=so(["ZAF"], ["ARC Vegetable, Industrial and Medicinal Plants gene bank (root tubers)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Processed feature data in the supplementary information."),
   funding=fund(["ZAF"], ["Water Research Commission (C2021/2022-00829)", "National Research Foundation (PMDS22062828389)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS of Pelargonium sidoides roots by harvest age")]),
 "AOA000469": dict(sample_origin=so(["ZAF"], ["Fruit vendors, Johannesburg (soursop)"]), measurement=ms([], note=NG + " Agilent 6890/5973 GC-MS."),
   data=data("supplement_only", "Included in the article."), funding=fund(["ZAF"], ["National Research Foundation, Incentives for Rated Researchers"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Ethics Committee, University of KwaZulu-Natal", "ZAF", "AREC/00002347/2021")], note="Animal study."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of gut microbiota-derived metabolites from soursop extracts")]),
 "AOA000470": dict(sample_origin=so(["ZAF"], ["Neuropathology archive, Tygerberg Hospital, Cape Town (FFPE brain tissue, 1975-2012)"]), measurement=ms([], note=NG),
   data=data("on_request", "Will be made available on request."), funding=fund([], note="The article states that no funding was received; open-access support from North-West University only."),
   ethics=eth("approved", "not_stated", "not_applicable", approvals=[ap("Ethics Committee, North-West University", "ZAF", "NWU-00482-20-A1"), ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "S12/11/298; N09/07/185")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of FFPE postmortem brain tissue")]),
 "AOA000471": dict(sample_origin=so(["ZAF"], ["Seed from the South African Barley Breeding Institute, Bredasdorp"]), measurement=ms([], note=NG + " Waters Synapt XS."),
   data=data("public_repository", deposits=[{"repository": "Metabolomics Workbench", "accession": "ST004579"}]),
   funding=fund([], note="The funding statement reads 'The authors have nothing to report'.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS of germinating barley tissues")]),
 "AOA000472": dict(sample_origin=so(["ZAF"], ["Germplasm collection, Department of Plant and Soil Sciences, University of Venda"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary files; raw mzML files on request."), funding=fund(["ZAF"], ["National Research Foundation (PMDS240601223016)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("CAES Health Research Ethics Committee, University of South Africa", "ZAF", "2025/CAES_HREC/8441")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of EMS-mutagenised finger millet")]),
 "AOA000473": dict(sample_origin=so(["ZAF"], ["Two Oceans Aquarium, Cape Town"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["ZAF"], ["National Research Foundation"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Research Ethics Committee, University of KwaZulu-Natal", "ZAF", "AREC/030/016")], note="Written consent from the animals' owner."),
   assays=[assay("metabolomics", "GC-MS", "GCxGC-TOF-MS of fish dried blood spots")]),
 "AOA000474": dict(sample_origin=so(["ZAF"], ["UKZN Botanical Garden, Pietermaritzburg"]), measurement=ms([], note=NG + " Waters UPLC-MSE."),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note="The article states that no funding was received from public agencies."),
   ethics=eth(benefit="no_permit_required", note="Collected on institutional land with the horticulturist's permission; no government permit required."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MSE profiling of two medicinal plants")]),
 "AOA000480": dict(sample_origin=so(["EGY"], ["Sponge collected north of Hurghada, Red Sea"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["SAU"], ["Deanship of Scientific Research, Princess Nourah bint Abdulrahman University (Fast-track Research Funding Program)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-HRMS metabolomics of the actinomycete with N-acetylglucosamine induction")]),
 "AOA000484": dict(sample_origin=so(["SAU", "TUN"], ["Local markets and farms in Saudi Arabia (Medina, Qassim, Hail) and Tunisia"]),
   measurement=ms(["SAU"], ["Core Labs, King Abdullah University of Science and Technology"], note="From the acknowledgements, which thank KAUST for access to its Core Labs."),
   data=data("public_repository", "LC-MS and GC-MS data in MetaboLights.", deposits=[{"repository": "MetaboLights", "accession": "MTBLS5988"}, {"repository": "MetaboLights", "accession": "MTBLS6437"}]),
   funding=fund(["SAU"], ["KAUST Smart Health Initiative (SHI REI 4447) and baseline funds"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of date flesh and seeds"), assay("metabolomics", "LC-MS", "UHPLC-MS of dates"), assay("metabolomics", "GC-MS", "GC-MS of date volatiles")]),
 "AOA000510": dict(sample_origin=so(["MLI"], ["HIV clinical care centres and Point G Teaching Hospital, Bamako"]),
   measurement=ms(["USA"], ["University of Illinois at Chicago Sequencing Core"]),
   data=data("public_repository", "Sequences in NCBI; other data on request with ethics committee permission.", deposits=[{"repository": "SRA", "accession": "PRJNA1257948"}]),
   funding=fund(["FRA", "USA"], ["National Institutes of Health (D43TW010543; R21AI148033; NCI D43CA260658 and others)", "Northwestern University Institute for Global Health", "ANRS MIE"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("FMOS/FPH Ethics Committee, University of Sciences, Techniques and Technologies of Bamako", "MLI", "2017/157/CE/FMPOS")]),
   assays=[assay("metagenomics", "sequencing", "Gut microbiome sequencing before and during ART")]),
 "AOA000512": dict(sample_origin=so(["BEN"], ["Lagune Mother and Child Hospital, Cotonou", "Saint-Joseph Hospital, Sô-Ava", "Calavi area hospital"]),
   measurement=ms(["FRA"], ["Proteom'IC core facility, Institut Cochin, Paris"], note="From the acknowledgements, which thank the facility for technical help throughout the project."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD043033"}, {"repository": "PRIDE", "accession": "PXD042503"}]),
   funding=fund(["FRA"], ["Agence Nationale de la Recherche (ANR-17-CE17-0001)", "Mérieux Research Grant"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Ethics Committee, Faculty of Health Science, University of Abomey-Calavi", "BEN"), ap("Comité National d'Ethique pour la recherche en santé", "BEN"), ap("Comité d'Ethique Institutionnel du CREC", "BEN")],
              note="Written consent from the children's guardians."),
   assays=[assay("proteomics", "LC-MS", "LC-MS/MS proteomics of infected erythrocytes and plasma")]),
 "AOA000514": dict(sample_origin=so(["KEN"], ["Kilifi County Hospital and homes in coastal Kenya"]), measurement=ms([], note=NG + " Thermo Q Exactive."),
   data=data("public_repository", "The article gives the ProteomeXchange accession as 'PDX009403'.", deposits=[{"repository": "PRIDE", "accession": "PXD009403"}]),
   funding=fund(["GBR"], ["Wellcome Trust fellowship (WT105882MA)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("KEMRI Scientific and Ethical Review Unit", "KEN")], note="Written consent from parents or guardians."),
   assays=[assay("proteomics", "LC-MS", "TMT 10-plex airway proteomics of nasal and oropharyngeal samples")]),
 "AOA000520": dict(sample_origin=so(["EGY"], ["Private farm, Mansoriya district, Giza"]),
   measurement=ms([], note=NG + " The acknowledgements thank a named metabolomics team for providing facilities and software."),
   data=data("not_stated", "The data availability section contains only the journal's template text."),
   funding=fund(["EGY"], ["National Research Centre-STF-STDF programme (24259)"], note="Open-access support from STDF with EKB is also named."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Institutional Ethical Committee", "EGY", "12/106")], note="Animal experiments."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of Annona cultivars"), assay("lipidomics", "LC-MS", "LC-MS lipid profiling")]),
 "AOA000522": dict(sample_origin=so(["GHA"], ["Tamale Teaching, Tamale West and Tamale Central hospitals and Bilpella Health Centre, northern Ghana"]),
   measurement=ms(["DEU"], ["Department of Clinical Chemistry and Laboratory Medicine, Jena University Hospital"], note="From the acknowledgements, which thank staff there for technical assistance with the metabolome analysis."),
   data=data("supplement_only", "In the article and supplementary information; datasets on request."),
   funding=fund(["DEU", "GBR", "KEN", "ZAF"], ["DELTAS Africa Initiative, African Academy of Sciences (DEL-15-007)", "NEPAD Agency", "Wellcome Trust (107755/Z/15/Z)", "UK Government", "German Ministry of Education and Research (01 EO 1002)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Tamale Teaching Hospital Ethical Committee", "GHA", "TTHERC/21/04/16/02"), ap("Navrongo Health Research Centre Institutional Review Board", "GHA", "NHRCIRB4O2")]),
   assays=[assay("metabolomics", "LC-MS", "Targeted serum metabolomics with the AbsoluteIDQ p180 kit (LC-MS/MS and FIA)")]),
 "AOA000523": dict(sample_origin=so([], note="The article text does not say where the olive leaves were collected."), measurement=ms([], note=NG),
   data=data("on_request", "Available from the first author on request."), funding=fund(["EGY"], ["Science and Technology Development Fund (25448)"], note="Open-access support from STDF with EKB is also named."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "HPLC-PDA-ESI-MS/MS of leaves from twelve olive cultivars in two seasons")]),
 "AOA000527": dict(organism_group="human", omics_types=["metabolomics", "metagenomics"], platforms=["GC-MS", "LC-MS", "NMR", "sequencing"],
   sample_origin=so(["ZAF"], ["Khayelitsha, Cape Town (urban)", "Zithulele Hospital, Eastern Cape (rural)"]), measurement=ms([], note=NG),
   data=data("public_repository", "Sequencing data in SRA and ENA; metabolomics data in the supplementary file.", deposits=[{"repository": "SRA", "accession": "PRJNA1066974"}, {"repository": "ENA", "accession": "PRJEB67451"}]),
   funding=fund(["DEU", "USA", "ZAF"], ["National Research Foundation (SRG210331591524)", "Stellenbosch University Rector's Strategic Research Fund", "National Institutes of Health (R01 CA204403)", "German Federal Ministry of Education and Research (01KA2103)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, Stellenbosch University", "ZAF")]),
   assays=[assay("metabolomics", "NMR", "1H NMR of urine and faecal water"), assay("metabolomics", "LC-MS", "LC-MS/MS of faecal amino acids and food"), assay("metabolomics", "GC-MS", "GC-MS of faecal short-chain fatty acids"),
           assay("metagenomics", "sequencing", "Faecal bacteriome and virome sequencing")]),
 "AOA000528": dict(sample_origin=so(["ZAF"], ["Tshwane District Hospital, Gauteng"]), measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University, Potchefstroom"]),
   data=data("on_request", "Data will be made available on request."),
   funding=fund(["ZAF"], ["National Health Laboratory Service Trust Fund (PR2223704)", "University of Pretoria School of Medicine Research Committee"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Faculty of Health Sciences Research Ethics Committee, University of Pretoria", "ZAF", "390/2021")]),
   assays=[assay("metabolomics", "NMR", "Untargeted 1H NMR of plasma")]),
 "AOA000535": dict(sample_origin=so(["CMR"], ["Nkolondom, near Yaoundé (mosquito larvae)"]), measurement=ms([], note=NG + " Thermo Q Exactive."),
   data=data("not_stated", NODATA), funding=fund(["USA"], ["National Institutes of Health (U19AI181594)", "Bill & Melinda Gates Foundation (INV-006003)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-HRMS of permethrin-resistant mosquitoes")]),
 "AOA000536": dict(sample_origin=so(["EGY"], ["Red Sea coast, Hurghada (seaweed host)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."), funding=fund([], note="The article text that was checked has no funding statement.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS molecular networking of fungal extracts"), assay("metabolomics", "NMR", "NMR of isolated compounds")]),
 "AOA000538": dict(organism_group="plant", platforms=["LC-MS"], sample_origin=so(["EGY"], ["South Sinai"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-HRMS/MS profiling of three Salvia species")]),
 "AOA000539": dict(sample_origin=so(["ZAF"], ["Chris Hani Baragwanath Academic Hospital, Johannesburg"]), measurement=ms([], note=NG + " Evosep One with timsTOF HT."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD074950"}]),
   funding=fund(["ZAF"], ["South African Medical Research Council", "University of the Witwatersrand", "South African Agency for Science and Technology Advancement (CSRP240407212642)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee (Medical), University of the Witwatersrand", "ZAF", "M220735"), ap("CSIR Ethics Committee", "ZAF", "361/2021")]),
   assays=[assay("proteomics", "LC-MS", "Mag-Net extracellular vesicle plasma proteomics (timsTOF HT)")]),
 "AOA000541": dict(sample_origin=so(["EGY"], ["Farms in Sharqia, Suez, Ismailia and Giza"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of mango kernels from several cultivars and regions")]),
 "AOA000553": dict(sample_origin=so(["EGY"], ["Agricultural Research Center garden, Giza"]),
   measurement=ms(["EGY"], ["Pharmacognosy Department, Faculty of Pharmacy, Ain Shams University (GC-MS)"], note="Location of the UPLC-MS/MS instrument not given."),
   data=data("supplement_only", "In the article and supplementary information."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of leaf volatiles"), assay("metabolomics", "LC-MS", "UPLC-MS/MS of leaf extract")]),
 "AOA000562": dict(sample_origin=so(["BWA", "TZA", "ZAF"], ["Venoms of cobras from Tanzania, Botswana and South Africa, supplied by SA Venom Suppliers"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["ZAF"], ["National Research Foundation (137972)"]),
   ethics=eth("not_stated", "not_applicable", "not_stated", note="The ethics statement reads 'The authors have nothing to report'; venoms were bought from a supplier."),
   assays=[assay("proteomics", "LC-MS", "Label-free LC-MS/MS of fractionated cobra venoms")]),
 "AOA000565": dict(sample_origin=so(["ETH"], ["Lake Karum, Danakil Depression, Afar"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "SRA", "accession": "PRJNA1371326"}]),
   funding=fund(["BEL", "GBR"], ["Research England, Expanding Excellence in England (124.18)", "NERC CENTA doctoral training partnership (NE/S007350/1)", "Europlanet 2020 and 2024 RI, European Union (654208; 871149)"], note=EU),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "ETH"}], note="Research permits from the Afar regional state mine resource development bureau."),
   assays=[assay("metagenomics", "sequencing", "Amplicon and metagenomic sequencing of lake water and sediment")]),
 "AOA000578": dict(sample_origin=so(["ZAF"], ["Plant extract repository, Biodiscovery Center, University of Pretoria"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["ZAF"], ["Department of Science and Innovation (DST/CON 0061/2020)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted UPLC-HRMS of plant fractions with quorum sensing inhibition")]),
 "AOA000580": dict(omics_types=["metabolomics", "metagenomics"], platforms=["LC-MS", "sequencing"], sample_origin=so(["MLI"], ["University Clinical Research Center and Point-G Teaching Hospital, Bamako"]),
   measurement=ms([], note=NG), data=data("public_repository", "Sequences in NCBI.", deposits=[{"repository": "SRA", "accession": "PRJNA1002577"}]),
   funding=fund(["USA"], ["Havey Institute for Global Health, Northwestern University", "National Institutes of Health (R21AI148033; D43TW010543; D43CA260658)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Committee, University of Sciences, Techniques and Technologies of Bamako", "MLI", "2014/04 CE/FMPOS")]),
   assays=[assay("metabolomics", "LC-MS", "Plasma metabolomics during TB treatment"), assay("metagenomics", "sequencing", "Shotgun stool metagenomics")]),
 "AOA000582": dict(sample_origin=so([], note="The article does not say where the chia seeds were obtained."), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority (STDF) (43260)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS DDA profiling of chia seed extract")]),
 "AOA000583": dict(sample_origin=so(["ZAF"], ["Napier farm, Cape Agulhas", "Glasshouse experiment"]),
   measurement=ms(["ZAF"], ["Central Analytical Facility, Stellenbosch University"], note="The acknowledgements credit the facility with the LC-MS/MS analysis."),
   data=data("on_request", "Available from the corresponding authors on request."),
   funding=fund(["ZAF"], ["Department of Science and Technology (DST/CON 00029/2019)", "National Research Foundation (137990)"]),
   ethics=eth(), assays=[assay("proteomics", "LC-MS", "LC-MS/MS proteomics of honeybush leaves under water deficit")]),
 "AOA000587": dict(sample_origin=so(["ZMB"], ["Phase I vaccine trial participants, Zambia"]), measurement=ms(["USA"], ["Antigen Discovery Inc."]),
   data=data("public_repository", deposits=[{"repository": "GEO", "accession": "GSE220814"}]),
   funding=fund(["NLD", "USA", "ZMB"], ["Centre for Infectious Disease Research in Zambia", "Bill & Melinda Gates Foundation (array development)", "EDCTP (main clinical study)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("University of Zambia Biomedical Research Ethics Committee", "ZMB")], note="Written consent from parents or guardians."),
   assays=[assay("proteomics", "microarray", "Pan-pathotype E. coli proteome microarray for IgG reactivity")]),
 "AOA000592": dict(sample_origin=so(["MOZ"], ["Fusarium strains M1 and M2 isolated in Mozambique"], note="The reference strain II5 is also used; its origin is not stated in the article text."), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary data; genome assemblies in SRA."),
   funding=fund(["CHN", "NLD", "USA"], ["Bill & Melinda Gates Foundation (AG-4425)", "China Scholarship Council", "Dioraphte Foundation (20 04 04 02)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted LC-MS exometabolomics of Fusarium strains")]),
 "AOA000598": dict(sample_origin=so(["ZAF"], ["Buffelskloof Private Nature Reserve, Mpumalanga"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."),
   funding=fund(["ZAF"], ["DST-NRF South African Research Chair (98406)", "National Research Foundation (Innovation PhD scholarship)"], note="A Harold Crossley scholarship is also named."),
   ethics=eth(benefit="permits_held", permits=[{"kind": "other", "country": "ZAF"}], note="Collected with permission from the reserve's owner and managers."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of leaves during desiccation-driven senescence")]),
 "AOA000602": dict(sample_origin=so(["EGY"], ["Campus of Minia University"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["SAU"], ["Deanship of Scientific Research, Umm Al-Qura University (23UQU4290565DSR123)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "Headspace GC-MS of flowers of three Chorisia species")]),
 "AOA000606": dict(sample_origin=so(["DZA"], ["Ticks from dogs, camels, goats and tortoises across northern Algeria, including Algiers and Tipaza"]), measurement=ms([], note=NG + " Thermo Exploris 480."),
   data=data("on_request", "Available on reasonable request."), funding=fund(["BEL"], ["LeiSHield-MATI RISE project, European Union Horizon 2020 (778298)"], note=EU),
   ethics=eth("not_stated", "not_applicable", "permits_held", permits=[{"kind": "export_or_import_permit", "country": "DZA"}],
              note="Verbal consent from animal owners; samples collected under the Pasteur Institute of Algeria; transport authorised by the Algerian Ministry of Health."),
   assays=[assay("proteomics", "LC-MS", "Metaproteomics of tick microbiomes (nanoLC-MS/MS)")]),
 "AOA000607": dict(sample_origin=so(["EGY"], ["Soil from two sites in Giza Governorate"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of entomopathogenic fungal metabolites")]),
 "AOA000608": dict(sample_origin=so(["EGY"], ["Antoniades Garden, Smouha, Alexandria"]), measurement=ms([], note=NG),
   data=data("on_request", "Not public; available from the corresponding author on reasonable request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "EGY"}], note="The article states that all necessary permits for collection were obtained."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MS of leaves and suspension cultures"), assay("metabolomics", "GC-MS", "GC-MS of volatile oil")]),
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
"AOA000450": "data availability statement not in the exported text",
"AOA000485": "the only link to Africa is the species name (Senegalese sole); fish were farmed in Spain, so the scope needs rechecking",
"AOA000487": "the only link to Africa is the species name (Egyptian fruit bat); tissue came from Copenhagen Zoo, so the scope needs rechecking",
"AOA000490": "Figshare dataset named without its DOI",
"AOA000524": "ethics statement not in the exported text",
"AOA000537": "data availability statement not in the exported text",
"AOA000581": "data availability statement not in the exported text",
"AOA000605": "sample origin and data availability statement not in the exported text",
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
