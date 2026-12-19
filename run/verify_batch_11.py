"""Verify batch 11: records checked field by field against the relevant article sections
(candidates/verify/full_302.zip export, second tranche, reviewed 19 December 2026).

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
 "AOA000291": dict(sample_origin=so(["EGY", "KEN", "LBN", "MAR", "USA", "ZAF"], ["Commercial avocados of Egyptian, South African, Kenyan, Lebanese, US and Moroccan origin, purchased in June 2016"]),
   measurement=ms([], note=NG), data=data("supplement_only", "In the article and supplementary information."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(benefit="permits_held", permits=[{"kind": "other", "country": "EGY"}], note="Fruits collected and identified with permission from the Agriculture Research Center, Giza."),
   assays=[assay("metabolomics", "LC-MS", "HPLC-MS/MS of avocado seed and pulp"), assay("metabolomics", "GC-MS", "GC-MS of saponified and unsaponified seed fractions")]),
 "AOA000294": dict(sample_origin=so(["EGY"], ["Zoological garden, Giza (host plant leaves)"]), measurement=ms([], note=NG + " Agilent 6545 Q-TOF."),
   data=data("not_stated", "The data availability statement reads 'Not applicable'."), funding=fund(["SAU"], ["King Saud University (RSP-2021/359)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-QTOF-MS/MS profiling of the endophyte extract")]),
 "AOA000295": dict(organism_group="plant", sample_origin=so(["EGY"], ["Experimental station for medicinal and aromatic plants, Faculty of Pharmacy, Cairo University"]), measurement=ms([], note=NG + " Orbitrap HRMS."),
   data=data("supplement_only", "In the article and supplementary material."),
   funding=fund(["BEL", "EGY"], ["Academy of Scientific Research and Technology, Joint ASRT-BA Research Grants Program (1044)", "European Union Horizon 2020 (PlantaSYST)"], note=EU),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethical Committee for experimentation with laboratory animals, Faculty of Pharmacy, Cairo University", "EGY", "PT 2856")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-HRMS (Orbitrap) of hot and cold aqueous extracts")]),
 "AOA000296": dict(sample_origin=so(["EGY"], ["Soft coral off the coast of Hurghada, Red Sea"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University (PNURSP2022R15)"], note=CONFLICT),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-HRMS dereplication of extracts from three media")]),
 "AOA000297": dict(organism_group="plant", sample_origin=so([], note="The article does not say where the anise and star anise fruits were obtained."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University (PNURSP2022R25)", "Deanship of Scientific Research, Umm Al-Qura University (22UQU4290565DSR39)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of anise and star anise oils from three extraction methods")]),
 "AOA000298": dict(sample_origin=so(["ZAF"], ["Greenhouse, Florida Science Campus, University of South Africa"]),
   measurement=ms(["ZAF"], ["CSIR"], note="From the acknowledgements, which thank named individuals, including CSIR staff, for the NMR and LC-MS analyses."),
   data=data("not_stated", "The data availability statement reads 'Not applicable'."), funding=fund(["ZAF"], ["University of South Africa"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of potato tubers"), assay("metabolomics", "LC-MS", "LC-MS of potato tubers")]),
 "AOA000299": dict(sample_origin=so(["EGY"], ["Banks of the Nile, Helwan, Cairo (host plant)"]),
   measurement=ms(["USA"], ["NMR facilities supported by SC-INBRE and NSF HBCU-UP"], note="From the acknowledgements, which thank SC-INBRE (2 P20 GM103499) and NSF HBCU-UP (HRD-1332516) for providing NMR facilities."),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR metabolic profiling of fungal mycelia")]),
 "AOA000300": dict(sample_origin=so(["EGY"], ["Borg El Arab, Alexandria"]), measurement=ms([], note=NG + " UPLC-ESI-TQD-MS."),
   data=data("supplement_only", "In the article and supplementary information; gene sequences referenced to GenBank."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth("approved", "not_applicable", "permits_held", approvals=[ap("Research Ethics Committee, Pharos University in Alexandria", "EGY")],
              permits=[{"kind": "research_or_collection_permit", "country": "EGY"}], note="Plants collected with permission from the Agriculture Research Center, Giza; animal study."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MS/MS metabolic profiling of two Astragalus species")]),
 "AOA000303": dict(organism_group="plant", sample_origin=so(["EGY"], ["Burg El-Arab, Alexandria"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary materials."), funding=fund(["SAU"], ["Deanship of Scientific Research, King Abdulaziz University (RG-29-166-43)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethical Committee, Faculty of Pharmacy, Suez Canal University", "EGY", "201910M1")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS/MS metabolic profiling of the plant extract")]),
 "AOA000316": dict(sample_origin=so(["ZAF"], ["Dairy cattle feed from farms in the Free State and Limpopo"]), measurement=ms([], note=NG),
   data=data("on_request", "Raw data available from the corresponding authors on request."), funding=fund(["ZAF"], ["University of Johannesburg"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Committee, University of Johannesburg", "ZAF", "20160303")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of fungal metabolites on different substrates")]),
 "AOA000317": dict(omics_types=["metabolomics", "metagenomics"], platforms=["GC-MS", "NMR", "sequencing"], sample_origin=so(["GMB"], ["Faji Kunda Hospital and public health centres, Banjul region"]),
   measurement=ms([], note=NG), data=data("public_repository", "Sequence data in the European Nucleotide Archive.", deposits=[{"repository": "ENA", "accession": "PRJEB41404"}]),
   funding=fund(["GBR", "USA"], ["Wellcome Trust Clinical Research Training Fellowship (WT2015)", "Thrasher Research Fund (12250)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Gambian Government/MRC Joint Ethics Committee", "GMB", "SCC 1350.v4")], note="Written consent from mothers."),
   assays=[assay("metabolomics", "NMR", "1H NMR of breast milk"), assay("metabolomics", "GC-MS", "GC-MS of breast milk"), assay("metagenomics", "sequencing", "16S rRNA microbiota profiling of swabs and breast milk")]),
 "AOA000320": dict(sample_origin=so(["EGY"], ["Wadi Degla Protectorate, Cairo"]), measurement=ms([], note=NG),
   data=data("supplement_only", "All data are in the article."), funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University (PNURSP2023R23)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of leaf extracts")]),
 "AOA000321": dict(sample_origin=so(["ZAF"], ["DDT-sprayed area, Phongolo River floodplain (wild rats)"]),
   measurement=ms(["JPN"], ["Chiba University"], note="The acknowledgements thank staff for support with the LC-QTOF/MS quantification at Chiba University."),
   data=data("not_stated", NODATA),
   funding=fund(["JPN"], ["Ministry of Education, Culture, Sports, Science and Technology, Japan (Grants-in-Aid for Scientific Research)", "Japan Society for the Promotion of Science", "Environmental Restoration and Conservation Agency of Japan", "Sumitomo Foundation"]),
   ethics=eth("not_stated", "not_applicable", "not_stated", note="Wild rats; the article text does not state an ethics approval or permit."),
   assays=[assay("metabolomics", "LC-MS", "LC-QTOF/MS bile acid metabolomics of rat liver")]),
 "AOA000322": dict(sample_origin=so(["EGY"], ["Sponge collected off Hurghada, Red Sea"]), measurement=ms([], note=NG),
   data=data("not_stated", "The data availability statement covers only the strain's 16S rRNA sequence in GenBank."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-HRMS profiling of extracts from three media")]),
 "AOA000325": dict(sample_origin=so(["EGY", "GRC", "ITA"], ["Orange blossom honey and honeycomb from Greece, Italy and Egypt, plus Italian market samples"]), measurement=ms([], note=NG + " LTQ Orbitrap."),
   data=data("supplement_only", "All data are in the article."), funding=fund(["BEL"], ["PRIMA programme, European Union (1812/PLANT-B)"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-HRMS honey metabolomics"), assay("metabolomics", "GC-MS", "GC-MS of honey volatiles")]),
 "AOA000329": dict(organism_group="plant", sample_origin=so(["EGY"], ["Intertidal zone near the National Institute of Oceanography and Fisheries, Hurghada (macroalgae)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["KOR"], ["National Research Foundation of Korea, MSIT (2022R1A6A1A03054419)"]),
   ethics=eth(note="Algal extracts tested on cell lines."), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolic profiling of three Red Sea algae")]),
 "AOA000331": dict(sample_origin=so(["ZAF"], ["Tshepong Hospital, Klerksdorp", "Healthy adult volunteers"]), measurement=ms([], note=NG + " Dionex UltiMate 3000 nanoflow with SWATH-MS."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD043925"}]),
   funding=fund(["ZAF"], ["CSIR Parliamentary grant (V1YHM02)", "DIPLOMICS, Department of Science and Innovation", "National Research Foundation (PDP PhD scholarship)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("CSIR Research Ethics Committee", "ZAF", "58/2013; 271/2018"), ap("Human Research Ethics Committee, University of the Witwatersrand", "ZAF", "120612")]),
   assays=[assay("proteomics", "LC-MS", "Automated urine-HILIC sample preparation with SWATH-MS proteomics")]),
 "AOA000333": dict(sample_origin=so(["ZAF"], ["Seed and experimental facilities, ARC Grain Crops Institute, Potchefstroom"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS6972"}]),
   funding=fund(["ZAF"], ["University of South Africa Women in Research Support Programme", "National Research Foundation (MND2104145947060)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted LC-MS of rust-infected bean leaves")]),
 "AOA000335": dict(sample_origin=so(["ZAF"], ["Seed and rust spores from the ARC Small Grain Centre"]), measurement=ms([], note=NG + " Waters Synapt G1 Q-TOF."),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund(["ZAF"], ["National Research Foundation (129775)"], note="Fellowship support to the first author is also acknowledged."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-HDMS of wheat infected with stripe rust")]),
 "AOA000337": dict(sample_origin=so([], note="The article does not state where participants were recruited; ethics approval was given by the University of Pretoria."),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University"], note="The data availability statement says the raw data were generated there."),
   data=data("on_request", "Derived data available from the corresponding author on request."),
   funding=fund(["ZAF"], ["DIPLOMICS, Department of Science and Innovation", "National Research Foundation (scholarship)"]),
   ethics=eth("approved", "not_stated", "not_applicable", approvals=[ap("Ethics committee, University of Pretoria", "ZAF", "307/2016")]),
   assays=[assay("metabolomics", "LC-MS", "Targeted serum metabolomics with the Biocrates MxP Quant 500 kit (AB Sciex 5500 QTRAP)")]),
 "AOA000341": dict(organism_group="plant", sample_origin=so(["LSO"], ["Mohale's Hoek District"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."),
   funding=fund(["ZAF"], ["IKS Based Technology Innovation Unit, Department of Science and Innovation (DST/CON 0162/201; DST/CON 0206/2019/2020)", "University of the Free State (Incentives for Rated Researchers 2019060769)", "National Research Foundation Scarce Skills Postdoctoral Grant (132822)"]),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "LSO"}, {"kind": "other", "country": "ZAF"}],
              note="Collected under Lesotho permit 01/LS/2019/10/02-01; SAHPRA permit POS 248/2019/2020 to possess and study cannabis; commercial cell line."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of MCF-7 cells treated with a cannabis infusion")]),
 "AOA000343": dict(sample_origin=so(["ZAF"], ["Masiphumelele and Ocean View, Cape Town"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "BioStudies", "accession": "S-BSST1084", "operator_country": "GBR"}]),
   funding=fund(["ZAF"], ["National Research Foundation (129871; 122116)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Committee, University of Cape Town", "ZAF", "680/2013"), ap("Ethics Committee, North-West University", "ZAF", "NWU-00355-20-A1; NWU-00355-20-A1-01")]),
   assays=[assay("metabolomics", "GC-MS", "GCxGC-TOFMS serum metabolomics")]),
 "AOA000344": dict(sample_origin=so(["TUN"], ["Chemlali olive trees, Sfax region"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund(["TUN"], ["Ministry of Higher Education and Scientific Research (Laboratory LR14ES08)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-ESI-QTOF-MS/MS of olive root extracts")]),
 "AOA000346": dict(sample_origin=so(["ETH"], ["Radiotherapy Center, College of Health Sciences, Addis Ababa University"]),
   measurement=ms([], note=NG + " The acknowledgements thank the CROM laboratory, Istituto Nazionale Tumori IRCCS Fondazione G. Pascale, Naples, for support and collaboration."),
   data=data("supplement_only", "In the article; primary data from the corresponding author."), funding=fund(["AUT"], ["International Atomic Energy Agency technical cooperation project"], note="The IAEA is recorded under its seat in Vienna."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board, College of Health Sciences, Addis Ababa University", "ETH", "009/20/IM")]),
   assays=[assay("proteomics", "LC-MS", "Label-free quantitative serum proteomics before and after chemoradiotherapy")]),
 "AOA000348": dict(sample_origin=so(["EGY"], ["Agricultural Research Center, Giza (legume seeds)"]), measurement=ms([], note=NG + " Agilent 6545 Q-TOF."),
   data=data("supplement_only", "In the article and supplementary information."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-QTOF-MS/MS of five legume seeds")]),
 "AOA000350": dict(sample_origin=so([], note="Strain from the Actinobacteria Laboratory, Suez Canal University; its isolation site is not stated."), measurement=ms([], note=NG + " Sciex TripleTOF 5600+."),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund(["EGY"], ["Suez Canal University (1/2020)"], note="Open-access support from STDF with EKB is also named."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethical committees of the Agriculture Research Center, Plant Protection Research Institute, and Suez Canal University", "EGY")], note="Insect studies."),
   assays=[assay("metabolomics", "LC-MS", "Untargeted LC-QTOF-MS/MS of the actinobacterial extract")]),
 "AOA000351": dict(sample_origin=so(["EGY"], ["El-Orman Garden, Giza"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."),
   funding=fund([], note="The article states that the work received no specific grant; open-access support from STDF with EKB only."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of leaf volatiles from several extraction methods")]),
 "AOA000353": dict(sample_origin=so(["EGY"], ["National Center of Vegetable Research, Dokki, Giza"]),
   measurement=ms([], note=NG + " Agilent 6546 LC/QTOF; the acknowledgements mention a postdoctoral stay at the University of Barcelona Bioanalysis group."),
   data=data("on_request", "Data will be made available on reasonable request."),
   funding=fund(["EGY", "ESP"], ["Ministry of Higher Education, Egypt (postdoctoral stay)", "INSA-UB Maria de Maeztu Unit of Excellence (CEX2021-001234-M), MCIN/AEI/FEDER"], note="From the acknowledgements; the article has no separate funding statement."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS metabolomics and molecular networking of pea waste")]),
 "AOA000354": dict(sample_origin=so([], note="Cell line and laboratory rats; no field sampling."),
   measurement=ms(["EGY"], ["GC-MS system, National Research Centre, Cairo"]),
   data=data("not_stated", "The data availability statement says that no data were used."), funding=fund(["EGY"], ["National Research Centre internal projects (12020102)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Institutional Animal Ethics Committee, National Research Centre", "EGY", "19-293")], note="Animal study."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of MCF-7 cells")]),
 "AOA000356": dict(organism_group="plant", sample_origin=so(["EGY"], ["Mazhar Botanic Garden"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and its ESI."),
   funding=fund(["EGY"], ["Ministry of Higher Education, Egypt (postdoctoral stay)"], note="From the acknowledgements; the article has no separate funding statement."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, Faculty of Pharmacy, Cairo University", "EGY", "MP 3257")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS metabolite profiling of the fruit extract")]),
 "AOA000358": dict(sample_origin=so(["EGY"], ["Sponge collected off Hurghada, Red Sea"]), measurement=ms([], note=NG + " Thermo Trace GC Ultra/ISQ."),
   data=data("not_stated", "The data availability statement covers only the isolates' GenBank sequences."),
   funding=fund([], note="The funding statement reads 'Not applicable'; open-access support from STDF with EKB only.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of mono- and co-culture extracts")]),
 "AOA000362": dict(sample_origin=so(["MAR"], ["Pathonord pathology laboratory and University Hospital, Tangier"]),
   measurement=ms([], note=NG + " The acknowledgements thank the Canary Center at Stanford for help and support."),
   data=data("on_request", "Part of an ongoing study; available on reasonable request and to be deposited later."),
   funding=fund([], note="The article states that the research received no external funding; Fulbright support to the first author is acknowledged."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics Committee for Biomedical Research", "MAR", "CERB 86-22")]),
   assays=[assay("proteomics", "LC-MS", "Label-free shotgun proteomics of FFPE nasopharyngeal carcinoma tissue")]),
 "AOA000365": dict(sample_origin=so(["NGA"], ["AADM study site, Ibadan"]), measurement=ms(["USA"], ["Metabolon Inc."]),
   data=data("controlled_access", "In dbGaP.", deposits=[{"repository": "dbGaP", "accession": "phs001844.v1.p1"}]),
   funding=fund(["USA"], ["Intramural Research Program, National Institutes of Health (NHGRI, NIDDK and others)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board, NIH/NHGRI", "USA", "09-HG-N070"), ap("National Health Research Ethics Committee of Nigeria", "NGA")]),
   assays=[assay("metabolomics", "LC-MS", "Untargeted UPLC-MS/MS plasma metabolomics (Metabolon)")]),
 "AOA000366": dict(organism_group="animal", sample_origin=so(["TGO"], ["Experimental poultry unit, CERSA, University of Lomé"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of egg white and yolk from three breeds")]),
 "AOA000368": dict(sample_origin=so(["ZAF"], ["Masiphumelele and Ocean View, Cape Town"]),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University"], note="The acknowledgements thank the Centre for the urine amino acid analysis."),
   data=data("public_repository", deposits=[{"repository": "BioStudies", "accession": "S-BSST1402", "operator_country": "GBR"}]),
   funding=fund(["ZAF"], ["National Research Foundation (129871)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, North-West University", "ZAF", "NWU-00355-20-A1-02"), ap("Research Ethics Committee, University of Cape Town", "ZAF", "680/2013")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS/MS urinary acylcarnitine and amino acid profiling")]),
 "AOA000369": dict(omics_types=["metabolomics", "metagenomics"], platforms=["NMR", "sequencing"], sample_origin=so(["ZAF"], ["Haenertsburg", "Makapanstad, Limpopo"]),
   measurement=ms(["SGP"], ["Novogene sequencing facility, Singapore"], note="Location of the NMR instrument (Varian 600 MHz) not given."),
   data=data("public_repository", "Sequences in SRA.", deposits=[{"repository": "SRA", "accession": "PRJNA1098075"}]),
   funding=fund(["ZAF"], ["National Research Foundation", "Department of Agriculture, Land Reform and Rural Development"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of endophyte extracts"), assay("metagenomics", "sequencing", "16S rRNA metabarcoding of Aloe endophytes (MiSeq)")]),
 "AOA000371": dict(sample_origin=so(["ZAF"], ["Doornfontein Campus, University of Johannesburg (host plant)"]), measurement=ms([], note=NG + " LECO GC-HRTOF-MS and LC-QTOF-MS."),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["ZAF"], ["University Research Committee, University of Johannesburg (075432)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-HRTOF-MS of endophyte extracts"), assay("metabolomics", "LC-MS", "LC-QTOF-MS of endophyte extracts")]),
 "AOA000375": dict(sample_origin=so(["UGA"], ["Two districts in Uganda (EMBLEM study)"]),
   measurement=ms(["USA"], ["Trans-NIH Metabolomics Core Facility"], note="The acknowledgements thank the facility for generating and analysing the metabolomics data."),
   data=data("on_request", "Covariate data available from the corresponding author on request."),
   funding=fund(["CHN", "USA"], ["Intramural Research Programs of the National Cancer Institute, NIAID, NIEHS and NIA, National Institutes of Health", "National Natural Science Foundation of China (82100949)", "Hunan Province Outstanding Young Investigator Award (2022JJ10094)", "Central South University (2023QYJC008)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Uganda Virus Research Institute", "UGA", "GC/127"), ap("Uganda National Council for Science and Technology", "UGA", "HS816"), ap("National Cancer Institute", "USA", "10-C-N133")],
              note="Written consent from guardians and assent from children aged seven or older."),
   assays=[assay("metabolomics", "LC-MS", "Targeted plasma metabolomics with the Biocrates MxP 500 kit (FIA-MS/MS and LC-MS/MS, 6500+ QTRAP)")]),
 "AOA000376": dict(sample_origin=so(["EGY"], ["Kobri Elkoba Hospital, Cairo"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS11640"}]),
   funding=fund(["EGY"], ["Armed Force College of Medicine", "Science, Technology & Innovation Funding Authority (STDF) (AI 42547)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethical board, Armed Force College of Medicine", "EGY", "91, 2021")]),
   assays=[assay("metabolomics", "LC-MS", "Faecal metabolomics of colorectal cancer")]),
 "AOA000377": dict(sample_origin=so(["EGY"], ["Private farm, Menoufia"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Included in the article."), funding=fund(["SAU"], ["Deanship of Research and Graduate Studies, King Khalid University (RGP1/132/46)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of leaf and peel n-hexane extracts")]),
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
"AOA000318": "funding and data availability statements not in the exported text",
"AOA000326": "data availability statement not in the exported text",
"AOA000336": "data availability statement not in the exported text",
"AOA000340": "data availability statement not in the exported text",
"AOA000345": "data availability statement not in the exported text",
"AOA000359": "funder named without a country (Crop Microclimate Management Inc.)",
"AOA000367": "funding and data availability statements not in the exported text",
"AOA000370": "data availability statement not in the exported text",
"AOA000374": "data availability statement not in the exported text",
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
