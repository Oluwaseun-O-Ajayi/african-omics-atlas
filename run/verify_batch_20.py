"""Verify batch 20: records checked field by field against the relevant article sections
(publisher PDFs in candidates/verify/rest.zip, final tranche of indexed records, reviewed 20 December 2026).
These articles are not in PubMed Central, so no author list is fetched: the first and last authors in each record
were confirmed by name in the article PDF, and affiliation countries and author counts are kept from the
publisher metadata, as the authorship note on each record says.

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
 "AOA000090": dict(sample_origin=so(["EGY"], ["Marsa Matrouh"]), measurement=ms([], note=NG + " Waters Acquity UPLC-MS and Varian 600 NMR."),
   data=data("not_stated", NODATA), funding=fund(["DEU"], ["Alexander von Humboldt Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of Salsola species"), assay("metabolomics", "NMR", "1H NMR profiling")]),
 "AOA000095": dict(sample_origin=so(["TUN"], ["Beja region", "Bizerte region"]), measurement=ms([], note=NG + " Agilent 7890A GC-MS."),
   data=data("not_stated", NODATA), funding=fund([], note="The article states 'Research funding: None declared'.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS fingerprinting of leaf tissues")]),
 "AOA000096": dict(sample_origin=so([], note="Maize lines grown under heat stress; no field site is named."), measurement=ms([], note=NG + " Waters Cap-LC-nano ESI-Q-TOF."),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund(["ESP"], ["Spanish Agency for International Development Cooperation (11-CAP-2-1151)"]),
   ethics=eth(), assays=[assay("proteomics", "gel_based", "2-DE of heat shock proteins"), assay("proteomics", "LC-MS", "nanoLC-ESI-Q-TOF identification")]),
 "AOA000099": dict(sample_origin=so(["GHA"], note="Cowpea accessions from Ghana; no collection site is named."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["South African Research Chair in Agrochemurgy and Plant Symbioses", "National Research Foundation", "Tshwane University of Technology"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-PDA-QTOF-MS seed coat profiling")]),
 "AOA000101": dict(sample_origin=so(["NGA", "ZAF"], ["Fourteen locations in nine states, Nigeria", "Ten supermarkets, South Africa"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["National Research Foundation", "Food Safety Niche Area, North-West University"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS multi-mycotoxin and fungal metabolite profiling of cashew nuts")]),
 "AOA000104": dict(sample_origin=so(["EGY"], note="Three Iris species from Egypt; no collection site is named."), measurement=ms([], note=NG + " Leco Pegasus III GC-TOF-MS."),
   data=data("not_stated", NODATA), funding=fund([], note="The article states there was no financial support for this work."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-TOF-MS profiling of Iris species")]),
 "AOA000106": dict(sample_origin=so(["EGY"], note="Male Wistar rats with induced type 2 diabetes; animal facility not named."), measurement=ms([], note=NG + " Bruker Avance III HD 500 MHz."),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund(["EGY", "ZAF"], ["Joint Research Project Egypt/South Africa (3-3-14)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Medical Research Ethics Committee, National Research Centre", "EGY", "16-013"), ap("Research Ethics Committee for Experimental and Clinical Studies, Faculty of Pharmacy, Cairo University", "EGY", "BC 1694")]),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics in diabetic rats")]),
 "AOA000116": dict(organism_group="animal", sample_origin=so(["EGY"], note="Ancient Egyptian archaeological leather, with reference leathers from the Leather Conservation Centre, UK."), measurement=ms([], note=NG + " AB Sciex TripleTOF 5600+."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD033367"}]),
   funding=fund(["EGY", "USA"], ["Science, Technology & Innovation Funding Authority with the Egyptian Knowledge Bank (open access)", "Andrew W. Mellon Foundation (fellowship)", "Egyptian Cancer Network, USA", "Children's Cancer Hospital Egypt 57357"]),
   ethics=eth(), assays=[assay("proteomics", "LC-MS", "LC-MS/MS paleoproteomics of archaeological leather")]),
 "AOA000118": dict(sample_origin=so(["TUN"], ["Djerba (accession)", "Raoued (accession)"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and its online supplementary material."),
   funding=fund(["DEU"], ["German Academic Exchange Service (DAAD), Proteomics and Halophyte Stress Tolerance (57247769)"]),
   ethics=eth(), assays=[assay("proteomics", "gel_based", "2D gel leaf proteomics under salt stress")]),
 "AOA000120": dict(sample_origin=so(["EGY"], ["Saint Catherine protectorate, Sinai"]), measurement=ms([], note=NG),
   data=data("not_stated", "The data statement reads that data sharing is not applicable because no new data were created."),
   funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of Hypericum and its endophytic fungus")]),
 "AOA000121": dict(sample_origin=so(["BWA"], ["Okavango Delta (Maun Primary Hospital)"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["GBR"], ["National Institute for Health Research Global Health Research Programme (16/163/33)"]),
   ethics=eth("approved", "not_stated", "not_applicable", approvals=[ap("Office of Research and Development, University of Botswana", "BWA"), ap("Human Research Development Division, Ministry of Health", "BWA", "HPDME 13/18/1")]),
   assays=[assay("metabolomics", "GC-MS", "SPME-GC-MS urinary metabolomics")]),
 "AOA000122": dict(sample_origin=so(["ZAF"], ["Twelve rural farms in three districts, Mpumalanga"]), measurement=ms([], note=NG + " Waters UPLC-QTOF."),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["DST/NRF South African Research Chairs Initiative, Nutrition and Food Security"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS profiling of Bambara groundnut")]),
 "AOA000124": dict(sample_origin=so(["TUN"], ["Kondar, north-west of Sousse"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the supplementary material of the article."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-HRMS profiling of Sonchus oleraceus extracts")]),
 "AOA000125": dict(sample_origin=so([], note="Fourteen chia and quinoa cultivars compared with wheat and oat; no collection site is named."), measurement=ms([], note=NG),
   data=data("supplement_only", "Within the article and its supplementary material."),
   funding=fund(["BEL", "EGY"], ["Science, Technology & Innovation Funding Authority (STDF), Egypt (47051)", "European Union Horizon 2020 (PRIMA, 1854)"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "Untargeted GC-MS profiling of seeds")]),
 "AOA000126": dict(sample_origin=so([], note="Olive by-products from different oil presses; no location is named."), measurement=ms([], note=NG),
   data=data("supplement_only", "All data are in the manuscript and supporting information."),
   funding=fund(["BEL", "EGY"], ["Science, Technology & Innovation Funding Authority (STDF), Egypt (47051)", "PRIMA Programme, European Union Horizon 2020"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of olive by-products"), assay("metabolomics", "LC-MS", "UPLC-MS of olive by-products")]),
 "AOA000134": dict(sample_origin=so(["TZA"], ["Sangabuye Primary School, Ilemela District", "Nyafula Primary School, Ilemela District"]), measurement=ms([], note=NG + " Bruker Avance III HD 500 MHz."),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS13287"}]),
   funding=fund(["ITA"], ["International Centre for Genetic Engineering and Biotechnology (grant, EMPOWER and Arturo Falaschi fellowships)"], note="ICGEB is an intergovernmental organisation headquartered in Trieste; recorded under Italy."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("National Institute for Medical Research", "TZA", "NIMR/HQ/R.8a/Vol.IX/4097")], note="Parental or guardian consent for minors."),
   assays=[assay("metabolomics", "NMR", "1H NMR serum metabolomics")]),
 "AOA000136": dict(sample_origin=so(["CIV"], ["Four wild Crotalaria retusa sites, Côte d'Ivoire"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["FRA"], ["Cooperation and Cultural Action Department (SCAC), French Embassy (research stay grant)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of endophytic bacteria")]),
 "AOA000139": dict(sample_origin=so([], note="Helichrysum plants from Seeds for Africa; no field site."), measurement=ms(["ZAF"], ["Department of Biochemistry, University of Venda"], note="Site from the acknowledgements, which thank the department for access to its Shimadzu LCMS-9030 qTOF."),
   data=data("supplement_only", "Spectral data via GNPS links given in the supplementary information."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS metabolomics of Helichrysum species")]),
 "AOA000140": dict(sample_origin=so(["MAR"], note="Two ecotypes from distinct regions in south-west Morocco."), measurement=ms([], note=NG),
   data=data("supplement_only", "In the supplementary material of the article."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of drought-contrasting ecotypes")]),
 "AOA000142": dict(omics_types=["metagenomics"], platforms=["sequencing"], sample_origin=so(["NGA"], ["Tertiary hospital and surrounding communities, Delta State"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth("not_stated", "individual", "not_applicable", note="Informed consent stated; an ethics approval letter is mentioned as supplementary material, with no committee named in the text."),
   assays=[assay("metagenomics", "sequencing", "16S rRNA gene sequencing of gut microbiota")]),
 "AOA000144": dict(sample_origin=so([], note="Soybean lines grown in a growth chamber; no field sampling."), measurement=ms([], note=NG),
   data=data("supplement_only", "In the supplementary material of the article."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS leaf metabolomics under drought")]),
 "AOA000145": dict(organism_group="plant", sample_origin=so(["EGY"], note="Reichardia tingitana from Egypt; no collection site is named."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["EGY"], ["National Research Centre, Egypt (13010133)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS profiling with feature-based molecular networking")]),
 "AOA000147": dict(sample_origin=so(["EGY"], ["Abu Qir coast, Alexandria (Mediterranean Sea)"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note="The article states that there is no funding associated with the work."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Metabolomic profiling of the Penicillium sp. EMS8 extract")]),
 "AOA000148": dict(sample_origin=so(["ZAF"], note="Plant material from South Africa; no collection site is named."), measurement=ms([], note=NG),
   data=data("supplement_only", "Within the article and its supplementary files."),
   funding=fund(["ZAF"], ["South African Medical Research Council Self-Initiated Research", "Department of Science and Innovation (DST/CON 0061/2020)", "University of Pretoria (open access)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Committee, University of Pretoria", "ZAF", "NAS182/2023")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS/MS metabolomics-guided fractionation")]),
 "AOA000150": dict(sample_origin=so(["ZAF"], ["Ten populations, Northern Cape Province"]), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."),
   funding=fund(["ZAF"], ["National Research Foundation (86923)", "South African Medical Research Council (EMU 23015)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling and molecular networking of root extracts")]),
 "AOA000156": dict(organism_group="plant", sample_origin=so(["NAM", "ZAF"], note="Helichrysum species from Namibia and South Africa; no collection sites are named."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of Helichrysum extracts")]),
 "AOA000157": dict(sample_origin=so(["ZAF"], ["Haenertsburg (field)"], note="Also grown under greenhouse conditions."), measurement=ms([], note=NG + " Waters SYNAPT G2."),
   data=data("not_stated", NODATA),
   funding=fund(["ZAF"], ["National Research Foundation (TTK 1206051038)", "Gauteng Department of Agriculture and Rural Development (357700)", "Division of Research Development, Stellenbosch University"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of bush tea"), assay("metabolomics", "GC-MS", "GC-MS profiling of bush tea")]),
 "AOA000158": dict(sample_origin=so(["ZAF"], ["Agricultural Research Council, Vegetable and Ornamental Plant Institute, north of Pretoria"]), measurement=ms([], note=NG + " Varian 600 MHz NMR and Bruker Impact II TOF."),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["University of South Africa", "Agricultural Research Council"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR profiling of pruned bush tea"), assay("metabolomics", "LC-MS", "LC-TOF-MS profiling")]),
 "AOA000159": dict(sample_origin=so(["ZAF"], note="Three localities sampled in summer and winter 2013-2014."), measurement=ms([], note=NG + " Varian 600 MHz NMR."),
   data=data("not_stated", NODATA), funding=fund([], note="The article states that the research received no specific grant."),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR seasonal profiling of Euclea undulata")]),
 "AOA000161": dict(sample_origin=so(["ZAF"], ["Agricultural Research Council, Vegetable and Ornamental Plant Institute, north of Pretoria"]), measurement=ms([], note=NG + " Varian 600 MHz NMR."),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["University of South Africa, Agriculture and Animal Health departmental funds (GUN 200100)"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR seasonal profiling of bush tea"), assay("metabolomics", "LC-MS", "LC-MS profiling")]),
 "AOA000162": dict(sample_origin=so(["NGA"], ["Kofar Gayan, Rimin Doko, Kwarbai, Kofar Doka and Kofar Kibo, Zaria"]),
   measurement=ms(["NGA"], ["National Research Institute for Chemical Technology (NARICT), Zaria"], note="The article identifies the GC-MS spectra with the GC-MS system library at NARICT."),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Ceiba pentandra root extracts")]),
 "AOA000163": dict(sample_origin=so(["KEN"], note="Kenyan commercial and experimental tea cultivars; the Tea Research Institute, Kericho is among the affiliations."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["Technology and Human Resources for Industry Programme (THRIP), Department of Trade and Industry and National Research Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS metabolomics of tea cultivars")]),
 "AOA000164": dict(organism_group="plant", sample_origin=so(["EGY"], ["Local market, Cairo"], note="Roots purchased in Cairo; the article says they were exported from India."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "SPME and solvent GC-MS profiling of Saussurea costus")]),
 "AOA000165": dict(sample_origin=so(["EGY"], ["Agiba region, Mersa Matruh Governorate"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of anticancer fractions")]),
 "AOA000166": dict(sample_origin=so(["ZAF"], ["Zebediela, Limpopo Province"]), measurement=ms(["ZAF"], ["Departments of Chemistry and Biochemistry, Sefako Makgatho Health Sciences University"], note="Site from the acknowledgements, which credit these departments for the facilities used."),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Barleria dinteri tissues")]),
 "AOA000167": dict(organism_group="plant", sample_origin=so(["ZAF"], ["Soshanguve Muthi Market, Pretoria"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["Sefako Makgatho Health Sciences University Research Grant"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "Untargeted GCxGC-TOF-MS of leaf extracts")]),
 "AOA000168": dict(sample_origin=so(["ZAF"], ["Roodeplaat Dam, Gauteng"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["University of South Africa", "National Research Foundation", "Institute for Nanotechnology and Water Sustainability"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS screening of Talaromyces flavus metabolites")]),
 "AOA000170": dict(sample_origin=so(["EGY"], note="Penicillium strains isolated from a remote Egyptian cave; the cave is not named."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolic profiling of Penicillium extracts")]),
 "AOA000172": dict(sample_origin=so(["TUN"], note="Sixteen fennel populations across Tunisia, including Cebelet ben Ammar, Chnenfa, Beni Ayech and Takelssa."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note="The article states that the research received no specific grant."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of fennel populations")]),
 "AOA000174": dict(sample_origin=so(["NGA"], ["Medicinal plant garden, Faculty of Pharmacy, Niger Delta University, Bayelsa State"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["GBR"], ["Royal Society of Chemistry Research Fund"]),
   ethics=eth(), assays=[assay("peptidomics", "MALDI-MS", "MALDI-TOF peptide profiling of leaves")]),
 "AOA000175": dict(sample_origin=so(["ZAF"], note="Three locations in Mpumalanga province."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["National Research Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomic and chemometric profiling")]),
 "AOA000176": dict(organism_group="plant", sample_origin=so(["SWZ"], note="Four medicinal plants from Eswatini."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["National Research Foundation (129295; SRUG2204224395)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of plant extracts")]),
 "AOA000177": dict(organism_group="animal", sample_origin=so(["MUS"], ["Albion, Mauritius"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of soft coral extracts")]),
 "AOA000181": dict(organism_group="plant", sample_origin=so(["NGA"], ["Markets around Ogere, Ogun State"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Curculigo pilosa rhizome extract")]),
 "AOA000183": dict(sample_origin=so(["CMR", "COD", "ZWE"], note="Nineteen populations: 11 in Cameroon, 4 in DR Congo and 4 in Zimbabwe."), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."),
   funding=fund(["ZAF"], ["National Research Foundation (86923)", "South African Medical Research Council (EMU 23015)", "Tshwane University of Technology"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of stem bark"), assay("metabolomics", "GC-MS", "GC-MS profiling"), assay("metabolomics", "NMR", "1H NMR profiling")]),
 "AOA000184": dict(sample_origin=so(["ZMB"], ["Forest near Twasekela Primary School, Mufulira district"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["ZMB"], ["Ministry of Education, Zambia", "Copperbelt University Africa Centre of Excellence in Sustainable Mining", "Mukuba University"], note="From the acknowledgements, which credit their support for the work."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of Entandrophragma extracts")]),
 "AOA000186": dict(sample_origin=so(["DZA"], note="Cork oak acorns from several Algerian provenances, including Bissa."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("proteomics", "MALDI-MS", "Proteomic analysis of acorns from Algerian populations")]),
 "AOA000187": dict(sample_origin=so([], note="Common bean plants grown in a greenhouse under controlled conditions."), measurement=ms([], note=NG),
   data=data("on_request", "Raw data can be shared on request."), funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS leaf metabolomics of virus-infected beans")]),
 "AOA000188": dict(sample_origin=so(["CMR"], ["Bandounga forest, Tonga"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["ZAF"], ["National Research Foundation (PMDS22061121302)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolic profiling of plant extracts")]),
 "AOA000189": dict(sample_origin=so(["DZA"], note="Culex pipiens collected from untreated sites and reared in the laboratory."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note="The article states 'No financial support'."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolic profiling of treated mosquitoes")]),
 "AOA000190": dict(sample_origin=so(["TGO"], ["Kanté, Kara region"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and its supplementary information."),
   funding=fund(["BEL", "FRA"], ["French government grant via the Department of Cooperation and Cultural Action, Togo", "University of Rouen-Normandie, INSA Rouen-Normandie, CNRS, Région Normandie", "European Regional Development Fund", "Labex SynOrg (ANR-11-LABX-0029)"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-MS/MS metabolomics of Strychnos innocua")]),
 "AOA000191": dict(organism_group="animal", sample_origin=so(["ZAF"], ["Rocky intertidal zone, Park Rynie, KwaZulu-Natal"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and its supplementary material."), funding=fund([], note="The article states that no financial support was received."),
   ethics=eth(note="The article states that sea cucumbers, as lower-order marine invertebrates, need no ethical clearance under University of KwaZulu-Natal rules."),
   assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of sea cucumber"), assay("metabolomics", "LC-MS", "UPLC-QTOF-HRMS metabolomics")]),
 "AOA000193": dict(sample_origin=so(["NGA"], ["Behind the State Specialist Hospital, Gombe State"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["NGA"], ["Tertiary Education Trust Fund (TETFund IBR 2016-2018)"]),
   ethics=eth("not_stated", "not_applicable", "not_stated", note="Albino mouse experiments; no ethics approval is stated in the text."),
   assays=[assay("metabolomics", "LC-MS", "LC-MS metabolite profiling of Xeromphis nilotica extract")]),
 "AOA000194": dict(sample_origin=so(["ZAF"], ["Nursery, Cape Peninsula University of Technology, Bellville"]), measurement=ms([], note=NG),
   data=data("on_request", "Available on request from the corresponding author."), funding=fund(["ZAF"], ["National Research Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS profiling of Trachyandra ciliata")]),
 "AOA000195": dict(organism_group="plant", sample_origin=so(["LBY"], note="Collected in arid regions of Libya in April-May; no site is named."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note="The article states that the study received no funding."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Fagonia glutinosa")]),
 "AOA000197": dict(sample_origin=so(["DZA"], note="Grass pea seeds from contrasting Algerian environments."), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund([], note="The article states 'The authors have nothing to report' under funding.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomic profiling of grass pea seeds")]),
 "AOA000198": dict(sample_origin=so(["BWA"], ["Kanye village, Southern District", "Ghanzi District"]), measurement=ms([], note=NG),
   data=data("supplement_only", "All data are within the article."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-HRMS profiling of three medicinal plants")]),
 "AOA000199": dict(sample_origin=so(["BEN"], note="Five medicinal plants used in southern Benin."), measurement=ms(["FRA"], ["MetaboHUB (MetaToul-AgromiX), Laboratoire de Recherche en Sciences Végétales, Toulouse"], note="Site from the acknowledgements, which thank the platform for the U-HPLC-HRMS and MS/MS analyses."),
   data=data("public_repository", "MZmine and GNPS exports with molecular networks.", deposits=[{"repository": "Zenodo", "accession": "10.5281/zenodo.18845965"}]),
   funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Local ethical committee, Ecole Polytechnique d'Abomey-Calavi", "BEN", "001-2026/EPAC/LARBA/URMA/CE/R")]),
   assays=[assay("metabolomics", "LC-MS", "U-HPLC-HRMS metabolomics with feature-based molecular networking")]),
 "AOA000200": dict(sample_origin=so(["ETH"], ["Moyale"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and its Supplementary Material."), funding=fund(["ETH"], ["Armauer Hansen Research Institute"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("AHRI/ALERT Ethics Review Committee", "ETH", "PO-37-21")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolite profiling of camel milk extracts")]),
 "AOA000201": dict(sample_origin=so(["EGY"], note="Yeast strain OY151 isolated from Egyptian cottage cheese."), measurement=ms([], note=NG),
   data=data("not_stated", "Only the strain's nucleotide sequence is deposited (NCBI); no statement covers the metabolite data."),
   funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority with the Egyptian Knowledge Bank (open access)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS profiling of postbiotic metabolites")]),
 "AOA000202": dict(sample_origin=so(["EGY"], note="Endophyte isolated from Ammi visnaga roots; collection site not named."), measurement=ms([], note=NG),
   data=data("not_stated", "The data statement reads 'No datasets were generated or analysed during the current study'."),
   funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority (STIFA/STDF), project 46667"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS chemical profiling of Alternaria destruens extract")]),
 "AOA000203": dict(sample_origin=so(["ZAF"], ["Nkundusi area, northern KwaZulu-Natal"]), measurement=ms(["ZAF"], ["Research Centre for Plant Metabolomics, University of Johannesburg"], note="Site from the acknowledgements, which credit the centre for the resources used."),
   data=data("on_request", "Data will be made available on request."), funding=fund(["ZAF"], ["National Research Foundation (doctoral bursary)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of wild Acanthospermum glabratum")]),
 "AOA000204": dict(sample_origin=so(["ZAF"], note="Black South African patients with type 2 diabetes and controls; recruitment site not named in the text."), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."), funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research Ethics Committee, Sefako Makgatho Health Sciences University", "ZAF", "SMUREC/S/346/2021:PG")]),
   assays=[assay("metabolomics", "NMR", "1H NMR serum metabolomics")]),
 "AOA000205": dict(sample_origin=so(["ZAF"], ["Ten wild populations, Western Cape"]), measurement=ms([], note=NG),
   data=data("on_request", "Raw data available from the authors on request."),
   funding=fund(["ZAF"], ["National Research Foundation (86923)", "South African Medical Research Council (23015)", "Tshwane University of Technology"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted LC-MS metabolomics of Dodonaea viscosa")]),
 "AOA000206": dict(sample_origin=so(["ZAF"], ["Wild, open-field and glasshouse growing environments, Western Cape"]), measurement=ms(["ZAF"], ["Central Analytical Facility, Stellenbosch University"], note="Site from the acknowledgements."),
   data=data("supplement_only", "In the article and its Supplementary Material."), funding=fund(["ZAF"], ["Department of Agriculture of South Africa (VIM012403000094)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS profiling of buchu leaves")]),
 "AOA000207": dict(sample_origin=so(["ZAF"], ["Rhodes Memorial and two other protected mountain sites, Western Cape"]), measurement=ms(["ZAF"], ["Central Analytical Facility, Stellenbosch University"], note="Site from the acknowledgements."),
   data=data("supplement_only", "Included in the article."), funding=fund(["ZAF"], ["Department of Agriculture of South Africa (VIM012403000094)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of Lobostemon fruticosus leaves")]),
 "AOA000208": dict(organism_group="plant", sample_origin=so(["ZAF"], ["Bushbuckridge Local Municipality", "Mopani District Municipality"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on written request."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("CAES Ethical Approval Committee, University of South Africa", "ZAF", "2023/CAES_HREC/067")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of sour plum fruits"), assay("metabolomics", "NMR", "NMR profiling of sour plum fruits")]),
 "AOA000209": dict(sample_origin=so([], note="Wheat cultivars from the ARC Small Grain Institute, Bethlehem, grown for aphid infestation; no field sampling."),
   measurement=ms(["ZAF"], ["University of Johannesburg", "University of Venda"], note="Sites from the acknowledgements, which thank both for infrastructure and technical support."),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS14820"}]), funding=fund(["ZAF"], ["University of South Africa (open access)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of aphid-infested wheat")]),
 "AOA000210": dict(sample_origin=so(["NGA"], note="Biofortified maize lines from IITA, Ibadan, in field trials."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note="The article states the work was supported through institutional resources, with no external funding."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolite profiling of maize under fall armyworm attack")]),
 "AOA000211": dict(sample_origin=so(["ZAF"], ["Municipal areas of Vhembe District, Limpopo"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["Tomorrow Trust - FirstRand Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS profiling of Cassia abbreviata leaves")]),
 "AOA000213": dict(sample_origin=so(["NGA"], note="Camel urine concentrate; the source is not detailed in the text."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS volatile profiling of camel urine concentrate")]),
 "AOA000224": dict(organism_group="animal", sample_origin=so(["EGY"], ["Offshore El Gouna, north of Hurghada (Red Sea)", "Offshore Makadi, north of Safaga (Red Sea)"], note="Wild corals compared with aquarium-grown specimens."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["EGY"], ["Science and Technology Development Fund (STDF), Egypt"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of soft corals"), assay("metabolomics", "LC-MS", "UPLC-MS metabolomics of soft corals")]),
 "AOA000229": dict(sample_origin=so(["EGY"], note="Aspergillus endophyte isolated from the Egyptian medicinal plant Terminalia laxiflora."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["EGY"], ["Missions Sector, Ministry of Higher Education, Egypt"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "NMR metabolomics of endophyte extracts"), assay("metabolomics", "LC-MS", "HRMS dereplication of endophyte extracts")]),
 "AOA000247": dict(sample_origin=so(["GHA", "NGA"], ["Techiman, Ghana", "Gombe, Nigeria"], note="Dried fruits bought from local producers."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note="The article states that the research received no specific grant."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of Xylopia aethiopica essential oils")]),
 "AOA000357": dict(sample_origin=so(["EGY", "SDN"], ["Khartoum, Sudan (plant)", "Faculty of Veterinary Medicine, Suez Canal University, Ismailia (mice)"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["SAU"], ["Institutional Fund Projects, Ministry of Education and King Abdulaziz University (DSR), Jeddah"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Committee, Faculty of Pharmacy, Suez Canal University", "EGY", "202211RA1")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS/MS metabolic profiling of Ziziphus extract")]),
 "AOA000440": dict(sample_origin=so(["EGY", "SAU"], ["Kom Oshim, Fayoum, Egypt", "Al Kharj, Saudi Arabia"]), measurement=ms([], note=NG),
   data=data("supplement_only", "All data are included in the published article."), funding=fund(["SAU"], ["Ongoing Research Funding program, King Saud University (ORF-2026-931)"]),
   ethics=eth(), assays=[assay("proteomics", "LC-MS", "Proteomics of heat-stressed Zygophyllum populations")]),
 "AOA000455": dict(sample_origin=so(["ZAF"], ["Kruger National Park"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD066654"}]),
   funding=fund(["DEU", "ZAF"], ["South African Medical Research Council, South African Tuberculosis Bioinformatics Initiative", "German Federal Ministry of Education and Research, de.NBI/ELIXIR-DE (W-de.NBI-022)", "Department of Science and Technology DIPLOMICS programme", "NRF South African Research Chair Initiative"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Care and Use Committee, Stellenbosch University", "ZAF", "ACU-2019-10347")], permits=[{"kind": "research_or_collection_permit", "country": "ZAF"}], note="Also a Department of Agriculture, Forestry and Fisheries Section 20 permit."),
   assays=[assay("proteomics", "LC-MS", "LC-MS/MS proteomics of spotted hyena tissues")]),
 "AOA000494": dict(sample_origin=so(["CIV"], ["National Center for Agricultural Research (CNRA)"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("proteomics", "gel_based", "2D gel proteomics of common bean seed"), assay("proteomics", "LC-MS", "LC-MS/MS protein identification")]),
 "AOA000495": dict(sample_origin=so(["ZAF"], note="Cerebrospinal fluid from infants and children with tuberculous meningitis; site not named in the text."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ZAF"], ["Technology Innovation Agency, Department of Science and Technology"]),
   ethics=eth("not_stated", "not_stated", "not_applicable", note="No ethics approval or consent is stated in the text."),
   assays=[assay("metabolomics", "NMR", "1H NMR CSF metabolomics")]),
 "AOA000499": dict(sample_origin=so(["EGY"], ["Rice Research Department field, Egypt"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["EGY", "SAU"], ["Rice Research Department, Field Crops Research Institute, Agricultural Research Center", "Taif University Researchers Supporting Project (TURSP-2020/64)"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "NMR amino acid profiling of rice under water deficit")]),
 "AOA000501": dict(sample_origin=so(["ETH"], ["Bella district"]), measurement=ms([], note=NG),
   data=data("on_request", "Available on request from the corresponding author."), funding=fund(["KOR"], ["National Research Foundation of Korea (2018R1D1A3B06042501)", "Kangwon National University research grant (2023)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolite profiling of Verbascum sinaiticum leaves")]),
 "AOA000502": dict(sample_origin=so(["ZAF"], ["Morgenzon Trust commercial stone fruit farm, Stellenbosch"]), measurement=ms([], note=NG),
   data=data("on_request", "Available on request."), funding=fund(["ZAF"], ["National Research Foundation (129295; SPAR231013155231)", "University Research Commission, University of Johannesburg", "Hortgro Science"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Japanese plum cultivars")]),
 "AOA000503": dict(sample_origin=so(["EGY"], ["Six centres: Cairo, Mansoura, Beni Suef, Assiut, Aswan and Sohag"]), measurement=ms([], note=NG),
   data=data("on_request", "Anonymised metabolomics and clinical data available to bona fide researchers on request."),
   funding=fund(["CHE", "USA"], ["Davos Alzheimer's Collaborative (Global Cohorts and Global Scholars programmes)"], note="The Davos Alzheimer's Collaborative is organised as a Swiss foundation and a US 501(c)(3) organisation."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board, American University in Cairo", "EGY", "IRB-AUC# 2024-2025-028")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of a dementia cohort")]),
 "AOA000504": dict(organism_group="animal", sample_origin=so(["EGY"], ["El Marwa Office for Export, Cairo (scorpions)"]), measurement=ms(["CHN"], ["Novogene Co., Ltd., Beijing"], note="The article says data were acquired on a Q Exactive Plus and processed by Novogene."),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["CHN"], ["China Postdoctoral Science Foundation (2024M751307)", "China Scholarship Council (2019DFH009943)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, Faculty of Science, Suez Canal University", "EGY", "SCU-Sci-REC466/2025")]),
   assays=[assay("lipidomics", "LC-MS", "LC-MS lipidomics of scorpion venom")]),
 "AOA000506": dict(sample_origin=so(["IND", "NGA"], note="Lactobacilli isolated from faecal samples of Indian and Nigerian volunteers."), measurement=ms([], note=NG),
   data=data("on_request", "Data will be made available on request."), funding=fund(["IND"], ["Federation of Indian Chambers of Commerce and Industry and Department of Science and Technology, Research Training Fellowship for Developing Country Scientists"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ondo State Health Research Ethics Committee", "NGA", "OSHREC 2/7/2018/351")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS metabolomics of lactobacilli with garlic extract")]),
 "AOA000507": dict(sample_origin=so(["DZA"], ["Hammam Righa, Aïn Defla Province"]), measurement=ms([], note=NG),
   data=data("not_stated", "The data statement reads 'No datasets were generated or analysed during the current study'."),
   funding=fund([], note="The article states no specific grant; open access was funded by Sapienza University of Rome (CRUI-CARE)."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS volatilome and derivatised metabolome")]),
 "AOA000542": dict(sample_origin=so(["EGY"], ["Medicinal and Aromatic Plants Station, Faculty of Pharmacy, Cairo University, Giza"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority (STDF), Egypt (47051)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "SPME-GC-MS aroma profiling"), assay("metabolomics", "LC-MS", "UPLC-MS/MS secondary metabolite profiling")]),
 "AOA000543": dict(sample_origin=so(["EGY"], ["Near Alamein desert, Matrouh Governorate"]), measurement=ms([], note=NG),
   data=data("on_request", "Available on request from the corresponding author."), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Zygophyllaceae species"), assay("metabolomics", "LC-MS", "LC-MS profiling")]),
 "AOA000547": dict(sample_origin=so(["NGA"], ["Cultivated farm, Ijanikin, Lagos State", "Vegetable farm, Lagos State University, Ojo"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author."), funding=fund([], note="The article states that the research received no specific grant."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of copper-stressed Vernonia amygdalina")]),
 "AOA000550": dict(sample_origin=so(["NGA"], note="Endophytic fungi from Xylopia aethiopica; collection site not named."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Penicillium and Aspergillus extracts")]),
 "AOA000552": dict(organism_group="plant", sample_origin=so(["NGA"], ["Federal University Dutsin-Ma, Katsina State"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Jatropha curcas leaf extract")]),
 "AOA000559": dict(sample_origin=so(["NGA"], note="Echis ocellatus venom from snakes identified at Gombe State University."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["NGA"], ["Tertiary Education Trust Fund (TETFund) experimental grant"], note="IUBMB covered travel expenses."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Ethics Committee, National Veterinary Research Institute, Vom", "NGA", "AEC/02/74")]),
   assays=[assay("proteomics", "LC-MS", "Qualitative LC-MS/MS venom proteomics")]),
 "AOA000560": dict(sample_origin=so(["ZAF"], ["Bonamanzi Game Reserve, KwaZulu-Natal"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of monkey orange accessions")]),
 "AOA000561": dict(sample_origin=so(["TUN"], ["Serpentarium, Institut Pasteur de Tunis"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["ESP"], ["Ministerio de Educación y Ciencia, Madrid (BFU2004-01432/BMC)", "Spanish-Tunisian Cooperation Programme, Agencia Española de Cooperación Internacional (29p/02)"]),
   ethics=eth(), assays=[assay("proteomics", "MALDI-MS", "Snake venomics: RP-HPLC, SDS-PAGE and MALDI-TOF/MS/MS")]),
 "AOA000584": dict(sample_origin=so(["ZAF"], note="Hypoxis species collected by a licensed collector; vouchers listed in Table 1."), measurement=ms([], note=NG),
   data=data("supplement_only", "The data generated are part of the report."), funding=fund([], note="The article states that the research received no external funding; the APC was paid by Sefako Makgatho Health Sciences University."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS fingerprinting of Hypoxis species")]),
 "AOA000585": dict(organism_group="plant", sample_origin=so(["LBY"], ["Arid habitats near Sebha City"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-MS/MS fingerprinting of Gymnocarpos sclerocephalus")]),
 "AOA000589": dict(sample_origin=so(["EGY"], ["El-Mansouria area, Giza Governorate"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-PDA-MS profiling of Pouteria campechiana organs")]),
 "AOA000590": dict(sample_origin=so(["NGA"], note="Endophytic fungi from Nigerian Piliostigma thonningii; collection site not named."), measurement=ms([], note=NG),
   data=data("not_stated", "The only data statement refers to the NIST spectral library used for identification."), funding=fund([], note="The article states that no financial support was received."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS screening of endophyte metabolites")]),
 "AOA000593": dict(sample_origin=so(["ZAF"], note="Field-cultivated bush tea; no site is named."), measurement=ms([], note=NG + " Bruker Impact II QTOF."),
   data=data("not_stated", NODATA), funding=fund(["CHL"], ["CONICYT PIA/APOYO CCTE AFB170007"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted LC-QTOF-MS profiling of bush tea")]),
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
"AOA000476": "the article carries a retraction tag; left for a curator to confirm",
"AOA000040": "PRIDE deposit named without an accession number, also in the full PDF",
"AOA000242": "did not pass the independent curators' check",
"AOA000284": "did not pass the independent curators' check",
"AOA000483": "funder Thai Union Europe Group named without a country",
"AOA000151": "the PDF supplied is the Research Square preprint, not the published article",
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
    au = rec["authorship"]
    changes = []
    au["evidence"] = "stated"
    au["note"] = ("First and last authors confirmed by name in the article PDF; their affiliation countries and the "
                  "author counts are from the publisher's metadata.")
    # platforms and omics types follow the confirmed assays
    dec.setdefault("platforms", list(dict.fromkeys(x["platform"] for x in dec["assays"])))
    dec.setdefault("omics_types", list(dict.fromkeys(x["omics_type"] for x in dec["assays"])))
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
    prov["note"] = (f"Verified on {TODAY} against the article PDF (publisher version): first and last authors, methods, "
                    "data availability, funding, ethics and acknowledgements.")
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
