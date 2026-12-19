"""Verify batch 10: records checked field by field against the relevant article sections
(candidates/verify/full_302.zip export, first tranche, reviewed 19 December 2026).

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
 "AOA000008": dict(sample_origin=so(["NLD", "ZAF"], ["Tygerberg Hospital, Cape Town (patients)", "Radboud University Medical Centre, Nijmegen (second control group)"]),
   measurement=ms(["NLD"], ["NMR facility, Laboratory for Genetic, Endocrine and Metabolic Diseases, Radboud University Medical Centre, Nijmegen"]),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["Technological Innovation Agency, Department of Science and Technology"], note="The first author held a Desmond Tutu-NRF-VU doctoral fellowship (South Africa and the Netherlands)."),
   ethics=eth("approved", "not_stated", "not_applicable", approvals=[ap("Human Research Ethics Committee, Stellenbosch University", "ZAF")]),
   assays=[assay("metabolomics", "NMR", "1H NMR of cerebrospinal fluid (Bruker DRX Avance 500 MHz)")]),
 "AOA000015": dict(platforms=["GC-MS", "LC-MS"], sample_origin=so(["EGY"], ["Qaliubiya, Sharkia, Gharbia, Kafr El-Sheikh and Giza Governorates"]),
   measurement=ms([], note=NG + " Orbitrap XL and Exactive (Thermo)."), data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("lipidomics", "LC-MS", "LC-MS lipid profiling of flaxseed"), assay("metabolomics", "GC-MS", "GC-MS of polar metabolites"), assay("metabolomics", "LC-MS", "LC-MS of semi-polar metabolites")]),
 "AOA000017": dict(sample_origin=so(["EGY"], ["Al-Orman Botanical Garden, Giza"]),
   measurement=ms([], note=NG + " The acknowledgements thank two named individuals for help with the LC-MS measurement."),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"), ethics=eth(),
   assays=[assay("metabolomics", "LC-MS", "LC-HRMS metabolic profiling of leaves, fruits and pollen")]),
 "AOA000025": dict(platforms=["DI-MS"], sample_origin=so(["EGY"], ["Baheya Hospital, Giza"]), measurement=ms([], note=NG + " AB Sciex 4000 QTRAP."),
   data=data("supplement_only", "All data are in the article."), funding=fund(["EGY"], ["National Research Centre (E120504)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Bioethical Committee, National Research Centre", "EGY", "19382")]),
   assays=[assay("metabolomics", "DI-MS", "Direct-injection MS serum metabolite profiling (AB Sciex 4000 QTRAP)")]),
 "AOA000026": dict(sample_origin=so(["EGY"], ["Botanical garden, Nasr City, Cairo"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund(["SAU"], ["King Saud University (RSP-2021/103)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of n-hexane leaf oils")]),
 "AOA000027": dict(sample_origin=so(["EGY"], ["Wadi Om Nefa'a, Hurghada, Red Sea Governorate (soil)"]), measurement=ms([], note=NG + " Bruker Avance III 700 MHz and Thermo TRACE GC Ultra ISQ."),
   data=data("supplement_only", "All data are included in the article."), funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University (PNURSP2022R83)"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H and 2D NMR of the polar fungal extract"), assay("metabolomics", "GC-MS", "GC-MS of the non-polar extract")]),
 "AOA000031": dict(sample_origin=so(["EGY"], ["Collection sites listed in the article (Table 1)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "The molecular network is shared as a GNPS job link; the raw data are not deposited in a repository."),
   funding=fund(["DEU"], ["Alexander von Humboldt Foundation (Georg Forster Research Fellowship)"], note=CONFLICT),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS feature-based molecular networking of Centaurea extracts")]),
 "AOA000033": dict(organism_group="plant", sample_origin=so(["CMR"], ["Yaoundé"]), measurement=ms([], note=NG + " Agilent 7890A/5975C GC-MS."),
   data=data("not_stated", NODATA), funding=fund(["ITA", "PAK"], ["The World Academy of Sciences (Sandwich Postgraduate Fellowship 3240287193)", "International Center for Chemical and Biological Sciences, University of Karachi"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of stem bark extract"), assay("metabolomics", "LC-MS", "LC-MS of stem bark extract")]),
 "AOA000034": dict(sample_origin=so(["EGY"], ["Mediterranean coast, Alexandria (fungal isolate)"]), measurement=ms([], note=NG + " Thermo TRACE GC Ultra with ISQ."),
   data=data("supplement_only", "All data are included in the article."), funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University (PNURSP2023R83)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of the non-polar fungal extract")]),
 "AOA000035": dict(organism_group="plant", platforms=["GC-MS"], sample_origin=so(["EGY"], ["Botanic Garden, Faculty of Science, Alexandria University", "Al-Zohriya garden, Giza", "Aswan Botanical Garden"]),
   measurement=ms([], note=NG), data=data("supplement_only", "All data are in the article."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolic profiling of Podocarpus leaf extracts")]),
 "AOA000036": dict(sample_origin=so(["EGY"], ["Medicinal, Aromatic and Poisonous Plants Experimental Station, Faculty of Pharmacy, Cairo University"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Data are in the article."), funding=fund(["SAU"], ["Deanship of Scientific Research, King Abdulaziz University (RG-38-166-43)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, Faculty of Pharmacy, Future University in Egypt", "EGY", "REC-FPFUE-17/135")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MS metabolic profiling of root extract")]),
 "AOA000037": dict(sample_origin=so(["EGY"], ["Wild populations including Wadi Hagul and Alkom Alakhdar Island, El Burullus"]), measurement=ms([], note=NG + " Thermo GC-TSQ."),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of volatile leaf components")]),
 "AOA000038": dict(sample_origin=so(["ZAF"], ["UNISA Horticulture Centre (open field and greenhouse)"]),
   measurement=ms(["ZAF"], ["CSIR"], note="From the acknowledgements, which thank the CSIR and a named individual for running the NMR analysis."),
   data=data("on_request", "Available from the corresponding author on request; not public for privacy reasons."),
   funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("UNISA-CAES Health Research Ethics Committee, University of South Africa", "ZAF", "2021/CAES_HREC/131")]),
   assays=[assay("metabolomics", "NMR", "1H NMR of Amaranthus leaves")]),
 "AOA000041": dict(sample_origin=so(["ZAF"], ["Chris Hani Baragwanath Academic Hospital, Johannesburg"]), measurement=ms([], note=NG + " Evosep One with SWATH acquisition."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD029877"}]),
   funding=fund(["ZAF"], ["Council for Scientific and Industrial Research", "Faculty Research Council, University of the Witwatersrand"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, University of the Witwatersrand", "ZAF", "M190555; M160640")]),
   assays=[assay("proteomics", "LC-MS", "SWATH proteomics of gallbladder tissue and plasma")]),
 "AOA000042": dict(organism_group="animal", omics_types=["metabolomics", "metagenomics"], platforms=["LC-MS", "sequencing"], sample_origin=so(["MUS"], ["Pereybere", "Flic en Flac"]),
   measurement=ms(["ZAF"], ["Division of Chemical and Systems Biology, University of Cape Town", "Inqaba Biotechnology, Pretoria (16S sequencing)"], note="LC-MS site from the acknowledgements, which thank UCT staff for assistance with the metabolic profiling."),
   data=data("on_request", "Available from the corresponding author on request."),
   funding=fund(["ITA", "NLD", "ZAF"], ["National Research Foundation", "Medical Research Council", "Poliomyelitis Research Foundation", "ICGEB WE-STAR fellowship (WS/MUS22-01)", "EDCTP2 programme (TMA2018SF-2446)"]),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "MUS"}], note="Collection permission from the Albion Fisheries Research Centre, Mauritius (acknowledgements)."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS of soft coral extracts (Q Exactive Plus)"), assay("metagenomics", "sequencing", "16S rRNA amplicon sequencing of the coral microbiome (Illumina)")]),
 "AOA000043": dict(sample_origin=so(["ZAF"], ["Agricultural Research Council-Small Grain Institute (seed, rust isolates and experimental facilities)"], note="'Morocco' is the name of a wheat variety, not a sampling country."),
   measurement=ms(["ZAF"], ["University of Venda"], note="From the acknowledgements, which thank University of Venda staff for assistance with the LC-MS analysis."),
   data=data("on_request", "The raw data will be made available by the authors."), funding=fund(["ZAF"], ["National Research Foundation, Thuthuka grant (TTK190323424245)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of wheat seedlings infected with stem rust")]),
 "AOA000044": dict(organism_group="plant", sample_origin=so(["TUN"], ["Hinchir Naam arboretum, Siliana"]), measurement=ms([], note=NG + " Agilent 7890B GC-MS."),
   data=data("not_stated", "The data availability section contains only the journal's template text."),
   funding=fund([], note="The article states that the research received no specific grant."), ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of Eucalyptus leaf essential oils")]),
 "AOA000045": dict(sample_origin=so(["EGY"], ["Kasr El-Ainy Hospital, Cairo", "Alexandria University Hospital"]), measurement=ms([], note=NG + " AB Sciex instrument."),
   data=data("public_repository", "Shared on OSF through a view-only link.", deposits=[{"repository": "OSF", "accession": "hdjub"}]),
   funding=fund(["EGY"], ["American University in Cairo (Bartlett Fund for Critical Challenges 2021; Faculty Support Grants 2021)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board, American University in Cairo", "EGY", "2021-2022-058; 2021-2022-203")]),
   assays=[assay("metabolomics", "LC-MS", "Untargeted plasma metabolomics")]),
 "AOA000046": dict(sample_origin=so(["EGY"], ["Mareii farm, Gamgara, Banha, Qalyubia", "Zoo Garden, Giza"]), measurement=ms([], note=NG + " AB Sciex TripleTOF 5600+."),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund([], note="The article states that no funding was received."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS/MS of fruit and leaf extracts (TripleTOF 5600+)")]),
 "AOA000047": dict(sample_origin=so(["EGY"], ["North coast of Egypt"]),
   measurement=ms(["EGY"], ["Central Laboratories Network, National Research Centre, Giza (GC-MS/MS)"], note="Location of the LC-MS/MS instrument (TripleTOF 5600+) not given."),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund([], note="The article states that the research received no specific grant; open-access support from STDF with the Egyptian Knowledge Bank only."),
   ethics=eth("approved", "not_applicable", "permits_held", approvals=[ap("Ethical Committee, Faculty of Pharmacy, Cairo University", "EGY", "MP 1841")],
              permits=[{"kind": "research_or_collection_permit", "country": "EGY"}], note="Plant collection with permission from the Desert Research Center, Cairo."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS/MS profiling (TripleTOF 5600+)"), assay("metabolomics", "GC-MS", "GC-MS/MS of the petroleum ether fraction")]),
 "AOA000048": dict(sample_origin=so(["EGY"], ["Western Desert", "Wadi El-Natrun, Beheira Governorate (soil)"]), measurement=ms([], note=NG + " Thermo TRACE GC Ultra with ISQ."),
   data=data("supplement_only", "All data are in the article."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of fungal extract")]),
 "AOA000051": dict(sample_origin=so(["ZAF"], ["Community clinics, northern suburbs of Cape Town (ALERT study)"]), measurement=ms([], note=NG + " Bruker Avance III HD 500 MHz."),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund(["USA", "ZAF"], ["National Institutes of Health, NIAID (R01AI116039)", "National Research Foundation (SRUG2204062208)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "N13/05/064A"), ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00336-21-S1")]),
   assays=[assay("metabolomics", "NMR", "Untargeted 1H NMR urine metabolomics (Bruker Avance III HD 500)")]),
 "AOA000052": dict(sample_origin=so(["ZAF"], ["Masiphumelele and Ocean View, Cape Town"]), measurement=ms([], note=NG + " LECO Pegasus 4D GCxGC-TOFMS."),
   data=data("public_repository", deposits=[{"repository": "BioStudies", "accession": "S-BSST1397", "operator_country": "GBR"}]),
   funding=fund(["ZAF"], ["National Research Foundation (129871)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, North-West University", "ZAF", "NWU-00355-20-A1-03"), ap("Research Ethics Committee, University of Cape Town", "ZAF", "680/2013")]),
   assays=[assay("metabolomics", "GC-MS", "Untargeted GCxGC-TOFMS urine metabolomics")]),
 "AOA000053": dict(sample_origin=so(["ZAF"], ["Fondwe village, Limpopo"]), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."),
   funding=fund(["KEN", "ZAF"], ["National Research Foundation", "Sasol Foundation", "University of Venda Research and Publications Committee", "Grand Challenges Africa, African Academy of Sciences (GCA/DD/rnd3/032)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of seasonal leaf, stem bark and root extracts")]),
 "AOA000055": dict(sample_origin=so(["ZAF"], ["Tygerberg Hospital, Cape Town (paediatric CSF)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Within the article and its supporting information."), funding=fund([], note="The article states that the work received no specific funding."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "N16/11/142"), ap("Health Research Ethics Committee, North-West University", "ZAF")],
              note="Written informed consent and/or assent; also approved by the Western Cape Provincial Government."),
   assays=[assay("metabolomics", "NMR", "1H NMR of CSF"), assay("metabolomics", "GC-MS", "GCxGC-TOFMS of CSF (reprocessed with a new library)")]),
 "AOA000058": dict(sample_origin=so(["ZAF"], ["Tygerberg Hospital, Cape Town"]),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University, Potchefstroom"], note="Samples were sent to the Centre for Human Metabolomics, which the acknowledgements thank for assistance."),
   data=data("supplement_only", "In the article and supplementary material."),
   funding=fund(["NLD", "ZAF"], ["Mr Willem Backhuys Roozeboomstichting", "National Research Foundation", "Dutch Organisation for Internationalisation in Education (NUFFIC) (UID 120209)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "N16/11/142; N11/03/061"), ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00063-18-A1-01")],
              note="Written consent from parents and assent from children older than 7."),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics (Bruker Avance III HD 500)")]),
 "AOA000059": dict(sample_origin=so(["ZAF"], ["PURE study, rural and urban North West province"]), measurement=ms([], note=NG + " Agilent 6470 triple quadrupole."),
   data=data("supplement_only", "In the supplementary material; viral sequences in GenBank."),
   funding=fund(["ZAF"], ["National Research Foundation (Thuthuka TTK22031652; Postgraduate Scholarship 140524)", "Poliomyelitis Research Foundation (23/84; 23/24)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00106-22-A1")]),
   assays=[assay("metabolomics", "LC-MS", "Targeted LC-MS/MS of tryptophan-kynurenine metabolites in plasma")]),
 "AOA000060": dict(sample_origin=so(["ZAF"], ["Apel village, Ga-Sekhukhune, Limpopo"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Data are in the article."), funding=fund(["ZAF"], ["University Research Committee, University of Johannesburg (075432)", "National Research Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of endophyte secondary metabolites")]),
 "AOA000061": dict(sample_origin=so(["EGY"], ["Kasr El Ainy Hospital, Cairo"]), measurement=ms([], note=NG + " Thermo GC with Turbomass MS."),
   data=data("not_stated", "The data availability statement says that no data were used."),
   funding=fund(["EGY"], ["Cairo University", "National Research Centre"], note="The funding declaration says the work received no financial support; the acknowledgements thank these institutions for financial support and facilities."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, Faculty of Medicine, Cairo University", "EGY"), ap("Research Ethics Committee, National Research Centre", "EGY", "19-013")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS plasma metabolomics")]),
 "AOA000062": dict(sample_origin=so(["EGY"], ["El-Orman botanical garden, Giza"]),
   measurement=ms([], note=NG + " The acknowledgements thank the Alexander von Humboldt Foundation in connection with the LC-MS/MS analysis."),
   data=data("on_request", "Available from the corresponding authors on request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "EGY"}], note="Collected with permission from the Agricultural Research Center, Giza."),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-PDA-ESI-QTOF-MS of flowers, leaves and stems")]),
 "AOA000063": dict(sample_origin=so(["EGY", "SAU"], ["Commercial date syrups from five Egyptian and two Saudi producers"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS aroma and primary metabolite profiling"), assay("metabolomics", "LC-MS", "UHPLC-MS of date syrups")]),
 "AOA000064": dict(sample_origin=so(["DZA"], ["Sand dunes, Algerian Sahara (32°44′ N, 0°35′ W)"]),
   measurement=ms(["DZA"], ["Genomics Technology Platform, Higher School of Biological Sciences of Oran"], note="The acknowledgements state that all the work was performed there."),
   data=data("supplement_only", "In the article and supplementary materials."), funding=fund(["DZA"], ["Directorate General for Scientific Research and Technological Development (DGRSDT)"]),
   ethics=eth(), assays=[assay("proteomics", "MALDI-MS", "MALDI-TOF MS protein profiling of isolates (Bruker Biotyper)")]),
 "AOA000065": dict(sample_origin=so(["ETH"], ["Menz Mama Midir district, North Shewa Zone"]),
   measurement=ms(["ZAF"], ["Sefako Makgatho Health Sciences University", "University of Venda"], note="From the acknowledgements, which thank these universities for technical and facility support. Thermo Q Exactive."),
   data=data("not_stated", NODATA), funding=fund(["ETH"], ["Addis Ababa University Thematic Research Grant (TR/025/2021)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted UPLC-MS/MS of raw and roasted seed extracts (Q Exactive)")]),
 "AOA000066": dict(sample_origin=so(["EGY"], ["Marsa Matruh"]), measurement=ms([], note=NG + " Bruker Avance III 600 MHz."),
   data=data("not_stated", NODATA), funding=fund(["BEL", "EGY"], ["Science, Technology & Innovation Funding Authority (STDF) (47051)", "PRIMA Programme, European Union Horizon 2020 (Oli4food, 1854)"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-MS/MS of olive oil, mill wastewater and pomace"), assay("metabolomics", "NMR", "NMR profiling (Bruker Avance III 600)")]),
 "AOA000067": dict(sample_origin=so(["EGY"], ["El-Zohraya Garden, Giza"]), measurement=ms([], note=NG + " Waters UPLC-ESI-MS/MS."),
   data=data("on_request", "Available from the first author on request."), funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS/MS of leaves and fruits")]),
 "AOA000069": dict(sample_origin=so(["ZAF"], ["Tygerberg Hospital, Cape Town (paediatric CSF, 2009-2018)"]), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."), funding=fund(["ZAF"], ["National Research Foundation (150174)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, North-West University", "ZAF", "NWU-00063-18-A1-03"), ap("Human Research Ethics Committee, Stellenbosch University", "ZAF", "N16/11/142")],
              note="Written consent and/or assent."),
   assays=[assay("metabolomics", "GC-MS", "GCxGC-TOFMS of CSF")]),
 "AOA000070": dict(sample_origin=so(["ZAF"], ["UNISA Horticulture Centre (open field and greenhouse)"]),
   measurement=ms(["ZAF"], ["CSIR"], note="From the acknowledgements, which thank the CSIR and a named individual for running the NMR samples."),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("UNISA-CAES Health Research Ethics Committee, University of South Africa", "ZAF", "2021/CAES_HREC/131")]),
   assays=[assay("metabolomics", "NMR", "1H NMR of Solanum nigrum leaves")]),
 "AOA000075": dict(sample_origin=so(["ZAF"], ["Random Harvest Nursery, Krugersdorp"]),
   measurement=ms(["ZAF"], ["Biochemistry Department, University of Venda"], note="From the acknowledgements, which thank the department for access to its Shimadzu LCMS-9030."),
   data=data("supplement_only", "Processing files and results on Zenodo (10.5281/zenodo.20112661); spectral data shared as a GNPS job link in the supplementary files."),
   funding=fund(["ZAF"], ["National Research Foundation (bursary)"], note="The funding statement names only open-access support from the University of Johannesburg; the acknowledgements name the NRF bursary."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS computational metabolomics of Plectranthus leaves (Shimadzu LCMS-9030)")]),
 "AOA000077": dict(sample_origin=so(["ZAF"], ["Hartbeespoort, North West Province"]), measurement=ms([], note=NG + " Thermo UPLC-MS/MS."),
   data=data("supplement_only", "In the article and supplementary material."),
   funding=fund(["ZAF"], ["National Research Foundation (MND210524603403)", "Sefako Makgatho Health Sciences University", "South African Medical Research Council, Division of Research Capacity Development"]),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "ZAF"}], note="Collected under permit CF6-0234 (Department of Agriculture and Rural Development, Nature Conservation); commercial cell lines only."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MS/MS metabolomics of plant extracts")]),
 "AOA000078": dict(sample_origin=so(["ZAF"], ["Hospitals and community clinics, Western Cape"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the author on reasonable request."), funding=fund(["ZAF"], ["National Research Foundation (SRUG2204062208)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "N13/05/064"), ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00096-23-A1-02")]),
   assays=[assay("metabolomics", "GC-MS", "Untargeted GCxGC-TOFMS urine metabolomics")]),
 "AOA000079": dict(organism_group="plant", sample_origin=so(["MAR"], ["INRA experimental station, Bouareg, Nador"]),
   measurement=ms(["FRA"], ["Bordeaux Metabolome Platform (MetaboHUB), Bordeaux"]),
   data=data("supplement_only", "Included in the article."),
   funding=fund(["ITA", "MAR"], ["National Institute of Agronomic Research, Oujda", "Laboratory of Bioresources, Biotechnologies, Ethnopharmacology and Health, Mohammed First University", "Italian National Recovery and Resilience Plan, NextGenerationEU (National Biodiversity Future Center, CN_00000033)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Institutional Review Board, Faculty of Sciences, Oujda", "MAR")], note="Animal experiments for genotoxic safety."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomic profiling of cladode extracts")]),
 "AOA000080": dict(sample_origin=so(["ZAF"], ["Cederberg, Citrusdal and Groot Winterhoek, Western Cape"]),
   measurement=ms(["ZAF"], ["Central Analytical Facilities, Stellenbosch University"], note="From the acknowledgements, which thank the Stellenbosch Central Analytical Facilities."),
   data=data("supplement_only", "In the article and supplementary materials."), funding=fund(["ZAF"], ["Department of Agriculture (VIM012403000094)"]),
   ethics=eth(note="Collected under CapeNature's harvesting protocols."), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS (MSE) of leaves from three sites")]),
 "AOA000082": dict(sample_origin=so(["ZAF"], ["PURE-SA study, rural and urban North West province"]), measurement=ms([], note=NG + " Agilent 6470 triple quadrupole."),
   data=data("on_request", "Available from the corresponding author on reasonable request and with ethical approval."),
   funding=fund(["CAN", "NLD", "ZAF"], ["South Africa-Netherlands Research Programme on Alternatives in Development (SANPAD)", "National Research Foundation", "South African Medical Research Council", "North-West University", "Population Health Research Institute, Canada"],
              note="SANPAD is a South Africa-Netherlands programme, recorded under both countries."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00016-10-A1; NWU-00002-07-A2; NWU-00106-22-A1")]),
   assays=[assay("metabolomics", "LC-MS", "Targeted LC-MS/MS of kynurenine pathway metabolites")]),
 "AOA000087": dict(omics_types=["lipidomics", "metabolomics"], sample_origin=so(["ZAF"], ["Chris Hani Baragwanath Academic Hospital, Johannesburg"]),
   measurement=ms(["ZAF"], ["Centre for Human Metabolomics, North-West University, Potchefstroom"]),
   data=data("public_repository", "NMR spectra in MetaboLights; other data on request.", deposits=[{"repository": "MetaboLights", "accession": "MTBLS9776"}]),
   funding=fund(["ZAF"], ["National Research Foundation (121277)", "Faculty Research Committee, University of the Witwatersrand"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee (Medical), University of the Witwatersrand", "ZAF", "M190407")]),
   assays=[assay("metabolomics", "NMR", "1H NMR serum metabolite and lipoprotein profiling (Bruker Avance III HD 500)")]),
 "AOA000091": dict(sample_origin=so(["DZA"], ["Naâma", "Abadla, Béchar (raw camel milk)"]), measurement=ms([], note=NG + " Applied Biosystems Voyager DE STR MALDI-TOF."),
   data=data("not_stated", NODATA),
   funding=fund(["ESP"], ["Spanish Ministry of Science and Innovation (AGL2010-19646; INNPACTO IPT-2011-1290-010000)", "Spanish Agency for International Development Cooperation (A1/0338133/11)"]),
   ethics=eth(), assays=[assay("proteomics", "MALDI-MS", "MALDI-TOF MS phyloproteomic profiling of Leuconostoc isolates")]),
 "AOA000117": dict(sample_origin=so(["EGY"], ["Faculty of Science parks, Zagazig University", "Zohria Trial Gardens, Gezira, Giza", "Orman Botanic Garden, Giza"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request; ITS sequences in GenBank."),
   funding=fund(["EGY"], ["Academy of Scientific Research and Technology"], note="Open-access support from STDF with the Egyptian Knowledge Bank is also named."),
   ethics=eth(benefit="permits_held", permits=[{"kind": "other", "country": "EGY"}], note="Plants obtained with permission from Zagazig University and the Orman and Zohria gardens."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolic profiling of leaf extracts")]),
 "AOA000119": dict(sample_origin=so(["EGY"], ["Agricultural Experiment and Research Station, Cairo University (soil)"]), measurement=ms([], note=NG + " Agilent 6545 Q-TOF."),
   data=data("not_stated", "The data availability statement reads 'Not applicable'."), funding=fund(["SAU"], ["King Saud University (RSP2023R208)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted LC-QTOF-MS/MS metabolomics of the isolate grown on two media")]),
 "AOA000123": dict(sample_origin=so(["ZAF"], ["Donald Gordon Hospital, Parktown", "Chris Hani Baragwanath Academic Hospital, Soweto"]),
   measurement=ms(["SWE"], ["Karolinska Institutet"], note="The Swedish Ethics Review Authority approved the laboratory studies of the South African specimens at Karolinska Institutet."),
   data=data("on_request", "Data are available on request."), funding=fund(["NLD"], ["EDCTP (RIA2020EF-3008)"], note="The article processing charge was paid by the Imperial College APC Fund."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, University of the Witwatersrand", "ZAF", "200711"), ap("Swedish Ethics Review Authority", "SWE", "2021-06076")]),
   assays=[assay("proteomics", "affinity_proteomics", "Olink Inflammation panel on plasma and nasal swabs")]),
 "AOA000127": dict(organism_group="plant", sample_origin=so(["EGY"], ["Private garden, Shibin Al Kawm, Minufiyah"]), measurement=ms([], note=NG + " Shimadzu GC/MS-QP2010."),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of peel essential oils from three isolation methods")]),
 "AOA000129": dict(organism_group="plant", sample_origin=so(["DZA"], note="Two Algerian regions, as the title states; the exported methods text does not name the sites."), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article; other data on request."), funding=fund(["SAU"], ["King Saud University (RSP2023R111)"], note=CONFLICT),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS profiling of tubers from two regions")]),
 "AOA000130": dict(sample_origin=so(["EGY"], ["Seed provided by the Ministry of Agriculture and Land Reclamation, Giza"]), measurement=ms([], note=NG + " Agilent 1200 with ESI-QTOF-MS."),
   data=data("supplement_only", "In the article and supplementary material."),
   funding=fund(["BEL", "ESP", "SAU"], ["King Saud University (RSP2024R344)", "Erasmus Mundus Al Idrisi II programme (European Union)", "Ministry of Science and Innovation, Spain (Ramón y Cajal RYC2020-030546-I)", "European Social Fund"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "RP-HPLC-DAD-ESI-QTOF-MS/MS of fenugreek seeds")]),
 "AOA000132": dict(omics_types=["metabolomics", "metagenomics"], platforms=["GC-MS", "sequencing"], sample_origin=so(["TUN"], ["Chetoui olive grove, northern Tunisia (36°41′ N, 10°18′ E) (soil consortia)"]),
   measurement=ms(["DEU"], ["GenXPro, Frankfurt am Main (sequencing)"], note="Location of the GC-MS instrument not given."),
   data=data("public_repository", "Sequences in SRA; other data in the article.", deposits=[{"repository": "SRA", "accession": "PRJNA986119"}]),
   funding=fund(["ESP"], ["Spanish Research Council (CSIC)"]), ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "Untargeted GC-MS of olive leaves under drought"), assay("metagenomics", "sequencing", "16S amplicon sequencing of root and soil microbiota (MiSeq)")]),
 "AOA000137": dict(sample_origin=so(["DZA"], ["Stora, Skikda, and a second site on the north-eastern Algerian coast"]), measurement=ms([], note=NG + " Agilent 6460 triple quadrupole."),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS phenolic profiling of Posidonia oceanica")]),
 "AOA000138": dict(platforms=["GC-MS", "LC-MS"], sample_origin=so(["EGY"], ["Agricultural soil, Egypt"]), measurement=ms([], note=NG + " SCIEX Triple Quad 5500+ and Thermo GC-TSQ."),
   data=data("not_stated", "The data availability statement gives only the GenBank accession of the isolate."),
   funding=fund(["EGY"], ["National Research Centre"], note="The funding statement names only open-access support (STDF with EKB); the acknowledgements thank the National Research Centre for its financial contribution."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS of the violet pigment"), assay("metabolomics", "GC-MS", "GC-MS of the pigment extract")]),
 "AOA000141": dict(organism_group="microbe", sample_origin=so(["MAR"], ["High Atlas near Marrakech", "Middle Atlas near Azrou"]), measurement=ms([], note=NG + " Thermo Q Exactive."),
   data=data("supplement_only", "Included in the article."),
   funding=fund(["BEL", "ESP"], ["MICIU/AEI and FEDER (PID2023-147444OB-I00)", "European Union Horizon 2020 TOXICROP (823860)", "Spanish Ministry of Science and Innovation (PRE2020-094412)", "Spanish Ministry of Universities (FPU2019-01247)"], note=EU),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "MAR"}], note="Collection permission from the Direction Provinciale des Eaux et Forêts, Azrou; lichen extract tested on a commercial cell line."),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-Q Exactive MS/MS profiling of lichen extracts")]),
 "AOA000146": dict(sample_origin=so(["EGY"], ["Kasr Al Ainy Hospital, Cairo University"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund([], note="The article states that it received no funding from government, private or non-profit organisations; open-access support from STDF with EKB only."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, Faculty of Pharmacy, Cairo University", "EGY", "BC 2984")]),
   assays=[assay("metabolomics", "LC-MS", "Untargeted serum metabolomics with targeted validation")]),
 "AOA000218": dict(sample_origin=so([], note="Laboratory tobacco cell suspension culture; no field sampling."), measurement=ms([], note=NG + " Bruker AVIII-400, Waters SYNAPT G1 HDMS and GC-MS."),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["National Research Foundation (IPRR2011032400055)"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of cell extracts"), assay("metabolomics", "GC-MS", "GC-MS of cell extracts"), assay("metabolomics", "LC-MS", "UHPLC-HDMS (SYNAPT G1)")]),
 "AOA000232": dict(platforms=["LC-MS"], sample_origin=so(["ZAF"], ["Venda region, Limpopo"]), measurement=ms([], note=NG + " Waters SYNAPT G1 HDMS."),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["University of Johannesburg", "National Research Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS of pressurised hot water extracts")]),
 "AOA000269": dict(measurement=ms([], note=NG + " LC-TripleTOF-MS/MS."), data=data("supplement_only", "Data are in the article."),
   funding=fund(["EGY", "SAU"], ["Deanship of Scientific Research, Prince Sattam Bin Abdulaziz University", "Suez Canal University"], note=CONFLICT),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, Chemistry Department, Faculty of Science, Suez Canal University", "EGY", "REC-09-2021")], note="Animal study."),
   assays=[assay("metabolomics", "LC-MS", "LC-TripleTOF-MS/MS metabolic profiling of the crude extract")]),
 "AOA000283": dict(sample_origin=so([], note="Strains isolated earlier from an oil refinery effluent and a river water sample; the article text does not give the country."),
   measurement=ms(["ZAF"], ["LCMS unit, Central Analytical Facility, Stellenbosch University"]),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["ZAF"], ["Water Research Commission (K5/2728//3)", "National Research Foundation (113849)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MSE molecular networking of Serratia marcescens metabolites (Waters Synapt G2)")]),
 "AOA000285": dict(sample_origin=so(["ZAF"], ["Plants grown from commercial seed (Starke Ayres, Bredell); pathogen from the ARC Plant Protection Institute, Pretoria"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS2904"}]),
   funding=fund(["ZAF"], ["National Research Foundation (95818)"], note="Fellowship support to the first author from the NRF, Shimadzu and the University of Johannesburg is also acknowledged."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-MSE metabolomics of roots, stems and leaves")]),
 "AOA000289": dict(sample_origin=so(["CRI"], ["Organic turmeric from Upala, Costa Rica, supplied by BIO-COMPANY GmbH, Berlin"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary information."),
   funding=fund(["BEL", "EGY"], ["Ministry of Higher Education, Egypt (postdoctoral fellowship)", "European Union Horizon 2020 (PlantaSYST)"], note=EU + " Open access through Projekt DEAL."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolite profiling of fresh and dried turmeric")]),
 "AOA000290": dict(organism_group="plant", sample_origin=so(["EGY"], ["Private farm, Anshase, Sharqia Governorate"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Raw data in the supplementary file."),
   funding=fund(["EGY"], ["National Research Centre in-house project (11010318)"], note="The funding statement names only open-access support (STDF with EKB); the acknowledgements name the in-house project."),
   ethics=eth("approved", "not_applicable", "permits_held", approvals=[ap("Ethics Committee, National Research Centre", "EGY", "16/138")],
              permits=[{"kind": "research_or_collection_permit", "country": "EGY"}], note="Permission obtained for plant collection; animal study."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of banana waste extracts"), assay("metabolomics", "NMR", "NMR of banana waste extracts")]),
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
"AOA000040": "PRIDE deposit named without its accession",
"AOA000073": "the article reports only qualitative phytochemical colour tests; no omics measurement found, so its scope needs rechecking",
"AOA000233": "data availability statement not in the exported text",
"AOA000276": "data availability statement not in the exported text",
"AOA000278": "data availability statement not in the exported text",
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
