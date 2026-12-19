"""Verify batch 14: records checked field by field against the relevant article sections
(candidates/verify/full_302.zip export, fifth tranche, reviewed 19 December 2026).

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
 "AOA000012": dict(sample_origin=so(["EGY"], ["Gynecology Department, Alexandria University Teaching Hospital"]),
   measurement=ms(["EGY"], ["Proteomics Lab, Faculty of Medicine, Alexandria University"], note="The acknowledgements thank STDF for establishing the authors' proteomics lab and providing its Bruker MALDI-TOF MS."),
   data=data("not_stated", NODATA), funding=fund([], note="The acknowledgements state that the research was funded by the authors themselves."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Research Ethics Committee, Faculty of Medicine, Alexandria University", "EGY")]),
   assays=[assay("proteomics", "MALDI-MS", "C8 magnetic bead MALDI-TOF plasma proteome profiling")]),
 "AOA000013": dict(sample_origin=so(["EGY"], ["Medical Research Institute Teaching Hospital, Alexandria University"]),
   measurement=ms(["EGY"], ["Proteomic Lab, Faculty of Medicine, Alexandria University"], note="The funding statement names the faculty's proteomic lab, funded by STDF capacity building project 2897."),
   data=data("not_stated", NODATA), funding=fund(["EGY"], ["Alexandria University Alex REP project", "STDF capacity building project 2897 (proteomic lab)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Local ethics committee", "EGY")]),
   assays=[assay("proteomics", "MALDI-MS", "Magnetic bead plasma peptidome profiling by MALDI-TOF MS (ultrafleXtreme)")]),
 "AOA000020": dict(sample_origin=so(["ZAF"], ["Groote Schuur, Eerste Rivier and New Somerset hospitals, Cape Town"]), measurement=ms([], note=NG + " Bruker 600 MHz."),
   data=data("on_request", "Available from the corresponding author on request; not public for privacy reasons."),
   funding=fund(["CHE", "ITA", "USA", "ZAF"], ["International Centre for Genetic Engineering and Biotechnology (grant and Arturo Falaschi fellowship)", "South Africa/Switzerland Research Partnership Programme joint grant", "National Research Foundation", "NIH/NCI (P30 CA006516)"],
              note="The South Africa/Switzerland programme is recorded under both countries."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, Faculty of Health Sciences, University of Cape Town", "ZAF", "HREC454/2012")]),
   assays=[assay("metabolomics", "NMR", "1H NMR plasma metabolomics (Bruker 600)")]),
 "AOA000021": dict(sample_origin=so([], note="Infection trials with cassava landraces T200 and TME3; the article text does not give the growing site."), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund(["ZAF"], ["National Research Foundation (104829)"], note="Bursaries from the NRF and the Agricultural Research Council are also named."),
   ethics=eth(), assays=[assay("proteomics", "LC-MS", "Label-free LC-MS/MS proteomics of virus-infected cassava leaves")]),
 "AOA000022": dict(platforms=["LC-optical"], sample_origin=so(["ZAF"], ["Ten locations in Limpopo, including Giyani and Tzaneen; vendor material from near the Kruger National Park"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request."), funding=fund(["ZAF"], ["DST-NRF Research Chairs Initiative", "South African Medical Research Council"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-optical", "HPTLC metabolomic fingerprinting of root samples", note="High-performance thin-layer chromatography with densitometric image analysis.")]),
 "AOA000084": dict(sample_origin=so(["ZAF"], ["Maize farms, North West Province (rhizosphere soil)"]),
   measurement=ms(["ZAF"], ["Chemical Resource Beneficiation, Laboratory Analytical Services, North-West University, Potchefstroom"]),
   data=data("on_request", "Datasets available on request; 16S and genome sequences in GenBank."), funding=fund(["ZAF"], ["National Research Foundation (81192)"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "NMR profiling of the lipopeptide extract")]),
 "AOA000111": dict(sample_origin=so(["ZAF"], ["Campus of the University of Pretoria"]),
   measurement=ms(["ZAF"], ["University of Johannesburg"], note="The acknowledgements thank University of Johannesburg staff for performing the UHPLC-qTOF-MS."),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/ghn8ffzsnc.1"}]),
   funding=fund(["ZAF"], ["University of South Africa Institutional Research Fund", "Department of Life and Consumer Sciences Output Incentive Fund, UNISA"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS of five Vachellia species (Waters SYNAPT G1)")]),
 "AOA000114": dict(sample_origin=so(["DZA"], ["El Tarf district, north-eastern Algeria"]), measurement=ms([], note=NG + " HR-LC-ESI-Orbitrap-MS."),
   data=data("supplement_only", "Data are in the article."), funding=fund(["SAU"], ["King Saud University (RSP-2021/294)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "HR-LC-ESI-Orbitrap-MS profiling of plant organs")]),
 "AOA000220": dict(sample_origin=so(["EGY"], ["Tanta University Hospital, Tanta"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS105"}]), funding=fund(["USA"], ["National Institutes of Health (R01CA143420)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Tanta University Ethical Committee", "EGY", "113/03/10")]),
   assays=[assay("metabolomics", "GC-MS", "Untargeted GC-TOF-MS and targeted GC-qMS plasma metabolomics")]),
 "AOA000225": dict(sample_origin=so([], note="Laboratory Arabidopsis callus cultures and plants; no field sampling."), measurement=ms([], note=NG + " Waters SYNAPT G1."),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS272"}]),
   funding=fund(["ZAF"], ["National Research Foundation (95818)"], note="Fellowship support from the CSIR and the University of Johannesburg is also named."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS of LPS-treated Arabidopsis")]),
 "AOA000259": dict(sample_origin=so(["ZAF"], ["Clearwater, Florida region, Gauteng"]),
   measurement=ms([], note=NG + " The acknowledgements thank laboratory assistants and a named professor for help with the LC-MS and NMR analyses."),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/pyfh5ykgrw.1"}]),
   funding=fund(["ZAF"], ["Department of Science and Technology"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR of leaves across four seasons"), assay("metabolomics", "LC-MS", "LC-MS annotation of seasonal markers")]),
 "AOA000260": dict(sample_origin=so([], note="Microalgae from the MAScIR culture collection and tomato plants grown in pots; the growing site is not stated."), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on reasonable request."), funding=fund(["MAR"], ["OCP"], note="From the acknowledgements."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolite profiling of tomato leaves treated with microalgae extracts")]),
 "AOA000267": dict(sample_origin=so(["EGY"], ["Mersa Matruh (Posidonia oceanica rhizomes)"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA), funding=fund(["EGY"], ["National Research Centre (11010314)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Review Committee, National Research Centre", "EGY", "19092")], note="Animal study."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS serum metabolomics of diabetic rats")]),
 "AOA000272": dict(sample_origin=so(["CMR"], ["Archived urine from the RADIO project, Cameroon"]), measurement=ms([], note=NG + " Agilent 6530 Q-TOF."),
   data=data("supplement_only", "In the article and its additional files."),
   funding=fund(["DEU", "USA"], ["Bill & Melinda Gates Foundation (OPP1083888)", "German Center for Infection Research (TI 03.907)", "Deutsche Forschungsgemeinschaft (TRR 261)"], note="Open access through Projekt DEAL."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("National Ethics Committee for Human Health Research", "CMR", "2015/09/641/CE/CNERSH/S")], note="Administrative authorisation from the Ministry of Public Health."),
   assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS urine metabolomics for Onchocerca volvulus infection")]),
 "AOA000275": dict(sample_origin=so(["ZAF"], ["Greenhouse cultivation of seed from Agricol, Pretoria and the ARC Small Grain Institute, Bethlehem"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS2478"}]),
   funding=fund([], note="The article states that the research received no external funding; a SACTA bursary to the first author is acknowledged."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-MSE metabolomics of five oat cultivars")]),
 "AOA000279": dict(omics_types=["proteomics", "transcriptomics"], platforms=["LC-MS", "sequencing"], sample_origin=so(["ZAF"], ["Pretoria National Botanical Gardens"]),
   measurement=ms([], note=NG + " AB Sciex 6600 TripleTOF and Thermo Orbitrap Velos Pro."),
   data=data("public_repository", "RNA-seq reads in SRA; proteomics data in PRIDE.", deposits=[{"repository": "SRA", "accession": "PRJNA627587"}, {"repository": "PRIDE", "accession": "PXD019784"}]),
   funding=fund(["AUT", "ZAF"], ["Department of Science and Technology, Biocatalysis Initiative", "National Research Foundation (102123)", "Omics Center Graz, BioTechMed and ACIB GmbH (salaries)"]),
   ethics=eth(), assays=[assay("proteomics", "LC-MS", "LC-MS/MS proteomics of corm, leaf and flower"), assay("transcriptomics", "sequencing", "RNA-seq de novo transcriptome")]),
 "AOA000281": dict(sample_origin=so([], note="Laboratory culture of Mycobacterium tuberculosis H37Rv; no field sampling."), measurement=ms([], note=NG),
   data=data("not_stated", "The data availability statement says that data sharing is not applicable."), funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GCxGC-TOFMS metabolomics of drug-treated M. tuberculosis")]),
 "AOA000282": dict(sample_origin=so(["ZAF"], ["Chris Hani Baragwanath Academic Hospital, Johannesburg"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary materials."),
   funding=fund(["ZAF"], ["South African Medical Research Council Self-Initiated Research Grant", "International Centre for Genetic Engineering and Biotechnology, Cape Town"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee (Medical), University of the Witwatersrand", "ZAF", "M190681")]),
   assays=[assay("metabolomics", "NMR", "1H NMR serum metabolite and lipoprotein profiling")]),
 "AOA000302": dict(organism_group="plant", sample_origin=so(["EGY"], ["Mazhar Botanic Garden, Giza"]), measurement=ms(["EGY"], ["Faculty of Pharmacy, Fayoum University"]),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["SAU"], ["Deanship of Scientific Research, King Khalid University (R.G.P. 2/161/43)"], note=CONFLICT),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS/MS of Annona fruit extracts (Agilent 6530)")]),
 "AOA000309": dict(organism_group="microbe", sample_origin=so([], note="Bacterial strains from a PGPR culture collection; no field sampling."),
   measurement=ms(["ZAF"], ["LECO South Africa"], note="The acknowledgements thank LECO (SA) for supplying the analytical infrastructure and assisting with the volatile analyses."),
   data=data("supplement_only", "In the article and supplementary materials; more data on request."), funding=fund(["ZAF"], ["National Research Foundation (95818)"]),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "SPME-GC-MS of bacterial volatile organic compounds")]),
 "AOA000314": dict(sample_origin=so(["ZAF"], ["Greenhouse, Omnia facilities, Sasolburg, Free State"]),
   measurement=ms(["ZAF"], ["Shimadzu South Africa, Johannesburg"], note="The acknowledgements thank Shimadzu South Africa for access to its LCMS-8050 system."),
   data=data("public_repository", "Being deposited in MetaboLights.", deposits=[{"repository": "MetaboLights", "accession": "MTBLS2955"}]),
   funding=fund(["ZAF"], ["Omnia Group Ltd"]), ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of maize sap under drought with a biostimulant")]),
 "AOA000315": dict(sample_origin=so(["ZAF"], ["ARC Roodeplaat experimental site, Pretoria"], note="Moringa accessions from the ICRAF gene bank in Kenya, grown in Pretoria."), measurement=ms([], note=NG + " Waters Synapt G2."),
   data=data("on_request", "To be stored in the University of Pretoria repository; access on reasonable request."), funding=fund(["ZAF"], ["National Research Foundation (105290; 118518)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Ethics Committee, University of Pretoria", "ZAF", "EC039-18")], note="Rumen fluid from cannulated steers."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS of Moringa leaf extracts")]),
 "AOA000477": dict(sample_origin=so(["CRI", "ETH", "USA"], ["Commercial ground roast coffee (Ethiopian Yirgacheffe, Costa Rican Tarrazu, Hawaiian Kona) bought from Lakota Coffee Company"]), measurement=ms([], note=NG),
   data=data("on_request", "Available on request to the corresponding author."),
   funding=fund(["USA"], ["Center for Agroforestry, University of Missouri", "USDA/ARS Dale Bumpers Small Farm Research Center", "Missouri Department of Agriculture Specialty Crop Block Grant Program"], note="From the acknowledgements."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-MS metabolomics of spent coffee grounds")]),
 "AOA000481": dict(organism_group="animal", sample_origin=so(["ZAF"], ["Termite colonies excavated in South Africa in 2018"]),
   measurement=ms([], note=NG + " The acknowledgements thank a named researcher for performing the LC-MS analyses."),
   data=data("supplement_only", "Normalised peak area data in the supplementary tables."),
   funding=fund(["BEL", "DEU", "DNK"], ["Deutsche Forschungsgemeinschaft (239748522, SFB 1127/2 ChemBioSys)", "Villum Kann Rasmussen Young Investigator Programme (VKR10101)", "European Research Council Consolidator Grant (771349)"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS/MS gut metabolomics of fungus-farming termites")]),
 "AOA000513": dict(sample_origin=so(["NGA"], ["Eggua, Ogun State"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD006438"}]),
   funding=fund(["ZAF"], ["National Research Foundation Research Chair (64760)", "South African Medical Research Council (fellowships)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("UI/UCH Ethical Committee", "NGA")], note="Written or thumbprint consent, with the form read aloud for participants who could not read."),
   assays=[assay("proteomics", "LC-MS", "Label-free urinary proteomics for schistosomiasis")]),
 "AOA000518": dict(omics_types=["metabolomics", "epigenomics"], platforms=["GC-MS", "sequencing"], sample_origin=so(["ZAF"], ["Schools in the Western Cape"]), measurement=ms([], note=NG),
   data=data("supplement_only", "In the article and supplementary material."), funding=fund(["ZAF"], ["National Research Foundation"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("University of Cape Town", "ZAF", "FSREC076-2014")], note="Written consent from legal guardians; Western Cape Government approval to recruit at schools."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of urinary organic acids"), assay("epigenomics", "sequencing", "Targeted next-generation bisulfite sequencing of buccal DNA")]),
 "AOA000540": dict(sample_origin=so(["ZAF"], ["Eastern Cape Province"]), measurement=ms([], note=NG + " Agilent 6890/5973 GC-MS."),
   data=data("supplement_only", "In the article and supplementary material."),
   funding=fund(["ZAF"], ["National Research Foundation", "Department of Science and Innovation, IKS-Based Technology Innovations", "University of the Free State (Incentives for Rated Researchers)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Ethics Committee, University of KwaZulu-Natal", "ZAF", "AREC/020/017D")], note="Ex vivo study on rat hearts."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS lipid metabolite profiling of cardiac tissue")]),
 "AOA000599": dict(sample_origin=so([], note="Bacterial strain from laboratory culture; its isolation site is not stated in the article text."), measurement=ms([], note=NG + " LECO GC-HRTOF-MS."),
   data=data("not_stated", "The data availability statement reads 'None'."), funding=fund(["ZAF"], ["National Research Foundation, Thuthuka (TTK170405225920)"], note="The APC was paid by the University of Johannesburg."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-HRTOF-MS of Photorhabdus secondary metabolites")]),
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
"AOA000226": "funding, data and ethics statements not in the exported text",
"AOA000227": "data availability statement not in the exported text",
"AOA000256": "data availability statement not in the exported text",
"AOA000305": "funding statement not in the exported text",
"AOA000313": "data availability statement not in the exported text",
"AOA000516": "data availability statement not in the exported text",
"AOA000519": "data availability statement not in the exported text",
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
