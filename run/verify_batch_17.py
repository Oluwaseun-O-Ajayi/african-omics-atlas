"""Verify batch 17: records checked field by field against the relevant article sections
(publisher PDFs in candidates/verify/pdfs.zip, eighth tranche, reviewed 19 December 2026).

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
 "AOA000011": dict(sample_origin=so(["NGA"], ["Eggua community, Ogun State"]), measurement=ms([], note=NG + " Thermo Q Exactive."),
   data=data("supplement_only", "Within the paper and its Supporting Information files."),
   funding=fund(["CHE", "IND"], ["The World Academy of Sciences and Department of Biotechnology, India (postgraduate fellowship)", "World Health Organization (short-term training grant B40394)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("University College Hospital/University of Ibadan Review Committee", "NGA"), ap("Ogun State Ministry of Health", "NGA")]),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-Q Exactive untargeted urine and plasma metabolomics")]),
 "AOA000016": dict(sample_origin=so(["EGY"], note="The abstract says the trees were cultivated in Egypt; no collection site is given."), measurement=ms(["DEU"], ["Institute of Pharmacy and Molecular Biotechnology, Heidelberg University"]),
   data=data("not_stated", NODATA),
   funding=fund(["KOR", "SAU"], ["Deputyship for Research and Innovation, Ministry of Education, Saudi Arabia (375213500)", "Korea Institute of Science and Technology (2021 KIST School Partnership Project)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "HPLC-PDA-MS/MS profiling of Araucaria leaf extracts")]),
 "AOA000149": dict(sample_origin=so(["MAR"], ["Laâyoune-Sakia El Hamra region", "Guelmim-Oued Noun region"]), measurement=ms([], note=NG + " Agilent 7890A/5975C GC-MS."),
   data=data("on_request", "Available from the corresponding author on reasonable request."),
   funding=fund(["PRT"], ["University of Aveiro", "Fundação para a Ciência e a Tecnologia and Ministério da Ciência, Tecnologia e Ensino Superior (UID/50006/2025)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Internal Ethics Committee, Biology Department, Polydisciplinary Faculty of Beni Mellal, Sultan Moulay Slimane University", "MAR", "1/2022")]),
   assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of dromedary camel urine")]),
 "AOA000214": dict(sample_origin=so(["TUN"], note="Leishmania infantum isolate MHOM/TN87/KA412 from a Tunisian patient, and sera from Tunisian patients; no collection sites are given."),
   measurement=ms([], note=NG + " Micromass Q-TOF 2. The acknowledgements say the work was performed at Institut Pasteur de Tunis; a mass spectrometry laboratory in Strasbourg is among the author affiliations."),
   data=data("not_stated", NODATA),
   funding=fund(["BEL", "CHE", "TUN", "USA"], ["Tunisian State Secretariat for Scientific Research and Technology (SERST)", "NIH-NIAID-MERC Program (N01A0-45183)", "European Union DGXII INCO-MED Programme (IC18/CT97/0252)", "UNDP/World Bank/WHO Special Programme TDR (RSG 890 266; PAG A 11032)"], note=EU),
   ethics=eth("not_stated", "not_stated", "not_applicable", note="Patient sera were used; the article states no ethics approval or consent."),
   assays=[assay("proteomics", "LC-MS", "Nano-LC-MS/MS identification of immunodominant membrane antigens"), assay("proteomics", "gel_based", "2-DE immunoblotting of promastigote membrane fractions")]),
 "AOA000215": dict(sample_origin=so([], note="Centella asiatica cell suspension cultures in the laboratory; no field sampling."), measurement=ms([], note=NG + " Waters SYNAPT G1."),
   data=data("not_stated", NODATA),
   funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-HDMS profiling of methyl jasmonate-treated cell cultures")]),
 "AOA000217": dict(sample_origin=so([], note="Laboratory strains of Mycobacterium tuberculosis (a wild-type parent and two isoniazid-resistant mutants) provided and cultured by the Royal Tropical Institute (KIT), Amsterdam; no field sampling."),
   measurement=ms([], note=NG + " LECO Pegasus 4D GCxGC-TOFMS."),
   data=data("not_stated", NODATA),
   funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GCxGC-TOFMS metabolomics of isoniazid-resistant M. tuberculosis strains")]),
 "AOA000219": dict(sample_origin=so(["UGA", "ZAF"], ["NAA2m study cohort, Uganda", "Action TB study cohort, Cape Town"]), measurement=ms([], note=NG + " Agilent LC-MS."),
   data=data("not_stated", NODATA),
   funding=fund(["USA"], ["Tuberculosis Research Unit, US National Institute of Allergy and Infectious Diseases (HHSN266200700022C/NO1-AI-70022)", "US Food and Drug Administration (1U18FD004038-01)", "US Centers for Disease Control and Prevention, Tuberculosis Trials Consortium (200-2009-32598)"], note="The South African samples came from the GSK-funded Action TB Surrogate Marker project."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Institutional Review Board B, US Centers for Disease Control and Prevention", "USA"), ap("University Hospitals Case Medical Center IRB", "USA", "FWA00003937"), ap("Joint Clinical Research Centre Review Committee", "UGA", "IRB00002647"), ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "99/039"), ap("Cape Town City Health", "ZAF")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS urine metabolomics")]),
 "AOA000221": dict(sample_origin=so(["EGY", "USA"], ["Tanta University Hospital (TU cohort)", "MedStar Georgetown University Hospital, Washington, DC (GU cohort)"]), measurement=ms([], note=NG + " Thermo LTQ Orbitrap Velos."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD001171"}, {"repository": "PeptideAtlas", "accession": "PASS00542"}]),
   funding=fund(["USA"], ["National Institutes of Health (R01CA143420, R01GM086746)"]),
   ethics=eth("approved", "not_stated", "not_applicable", approvals=[ap("Institutional Review Board, Tanta University", "EGY"), ap("Institutional Review Board, Georgetown University", "USA")]),
   assays=[assay("proteomics", "LC-MS", "Label-free LC-MS/MS serum proteomics with LC-MRM-MS verification")]),
 "AOA000271": dict(organism_group="microbe", sample_origin=so(["EGY"], ["Botanical garden, Department of Botany and Microbiology, Faculty of Science, Minia University"]), measurement=ms([], note=NG + " Thermo Exactive Orbitrap."),
   data=data("not_stated", NODATA),
   funding=fund(["KOR", "SAU"], ["Deputyship for Research and Innovation, Ministry of Education, Saudi Arabia (375213500)", "Korea Institute of Science and Technology (2021 KIST School Partnership Project)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-HRMS metabolomics of soybean endophytic fungal extracts")]),
 "AOA000475": dict(sample_origin=so(["ETH"], ["Kiburto kabelle health post, Tigray", "Kelakil kabelle health post, Tigray"]),
   measurement=ms(["GBR"], ["Computational and Systems Medicine, Imperial College London"], note="NMR site from the acknowledgements, which thank Imperial College London for access to its high-field NMR facilities."),
   data=data("not_stated", NODATA),
   funding=fund(["GBR"], ["UK Economic and Social Research Council (studentship)", "Medical Research Council integrative toxicology training partnership (fellowship)", "National Institute for Health Research Biomedical Research Centre, Imperial College Healthcare"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Imperial College Research Ethics Committee", "GBR"), ap("Ministry of Health, Ethiopia", "ETH"), ap("Tigray Health Bureau", "ETH"), ap("UK Home Office (mouse work)", "GBR")], note="Consent from participants or their parents."),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics (human and mouse)")]),
 "AOA000570": dict(sample_origin=so(["GMB", "NGA"], ["Royal Victoria Teaching Hospital", "Bansang Hospital", "MRC Unit, Fajara", "Jos University Teaching Hospital, Plateau State"]), measurement=ms([], note=NG + " Waters Q-TOF Premier."),
   data=data("not_stated", NODATA),
   funding=fund(["BEL", "GBR", "USA"], ["Medical Research Council (The Gambia)", "European Union FP7 Prolifica (265994)", "National Cancer Institute, NIH (N02CP40521)", "American Cancer Society (MRSG-07-284-01-CCE)", "NIHR Biomedical Research Centre, Oxford", "NIHR Biomedical Facility, Imperial College London (infrastructure)"], note=EU + " The MRC Unit The Gambia was a unit of the UK Medical Research Council."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Joint Gambia Government/MRC Unit and LSHTM Scientific Coordinating and Ethics Committees", "GMB", "1154"), ap("Ethics committee, Jos University Teaching Hospital", "NGA")]),
   assays=[assay("proteomics", "LC-MS", "Label-free nano-UPLC-MSE plasma proteomics")]),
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
