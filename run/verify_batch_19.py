"""Verify batch 19: records checked field by field against the relevant article sections
(publisher PDFs in candidates/verify/pdfs3.zip, tenth tranche, reviewed 20 December 2026).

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
 "AOA000098": dict(platforms=["NMR", "LC-MS"], sample_origin=so(["MWI"], ["Queen Elizabeth Central Hospital, Blantyre"]), measurement=ms(["CAN"], ["The Metabolomics Innovation Centre (TMIC), University of Alberta"]),
   data=data("not_stated", NODATA),
   funding=fund(["BEL", "CAN", "GBR"], ["Wellcome Trust Enhancement Award (101113/Z/13/A)", "Center for Healthy Active Kids, Hospital for Sick Children", "Research Foundation Flanders (FWO; postdoctoral fellowship)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("College of Medicine Research and Ethics Committee, University of Malawi", "MWI", "P.02/13/1342"), ap("Research Ethics Board, Hospital for Sick Children", "CAN", "1000049242"), ap("University College London Research Ethics Committee", "GBR", "4683/001")], note="Consent from guardians, with assent from children over 13."),
   assays=[assay("metabolomics", "NMR", "1H NMR plasma metabolomics (TMIC)"), assay("metabolomics", "LC-MS", "Targeted DI/LC-MS/MS plasma metabolomics (TMIC)")]),
 "AOA000223": dict(sample_origin=so(["EGY"], note="Cell suspension cultures started from seeds collected from authenticated trees in Egypt; no collection site is named."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["DEU", "EGY"], ["Science and Technology Development Fund, Egypt (12594)", "Alexander von Humboldt Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of methyl jasmonate-elicited cell cultures")]),
 "AOA000326": dict(sample_origin=so(["EGY"], ["Mostafa El Abed botanical garden (plants)", "Hematology clinic, Cairo University Children Hospital, Abu El-Reesh (blood)"]), measurement=ms([], note=NG + " Agilent LC-ESI-Q-TOF-MS."),
   data=data("not_stated", NODATA),
   funding=fund([], note="The article states that the research received no specific grant."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics committee, Cairo University", "EGY", "MP3122")]),
   assays=[assay("metabolomics", "LC-MS", "LC-ESI-Q-TOF-MS profiling of flower anthocyanin extracts")]),
 "AOA000336": dict(sample_origin=so(["ZAF"], ["African-PREDICT study, North-West Province"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["GBR", "ZAF"], ["South African Medical Research Council (with National Treasury and National Department of Health funds)", "SARChI, Department of Science and Technology and National Research Foundation (GUN 86895)", "GlaxoSmithKline R&D (Africa Non-Communicable Disease Open Lab grant)", "UK Medical Research Council and UK Government Newton Fund", "Corporate social investment grants (Pfizer, Boehringer-Ingelheim, Novartis, Medi Clinic, all South Africa)", "North-West University (open access)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00411-20-A1")]),
   assays=[assay("metabolomics", "LC-MS", "Targeted LC-MS/MS urinary metabolomics")]),
 "AOA000345": dict(sample_origin=so(["MYS"], note="Black and white pepper fruits provided from Malaysia; no collection site is named."), measurement=ms([], note=NG + " Agilent VNMRS 600 NMR."),
   data=data("not_stated", NODATA),
   funding=fund(["EGY"], ["Science, Technology & Innovation Funding Authority (STDF), Egypt (47051)"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of autoclaved pepper"), assay("metabolomics", "GC-MS", "GC-MS of volatiles and silylated primary metabolites")]),
 "AOA000367": dict(sample_origin=so(["NGA"], ["Redeemer's University Botanical Garden, Ede, Osun State"]), measurement=ms([], note=NG + " Bruker Avance III 400 MHz NMR and UPLC-QTOF-MS."),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of fermenting plantain pulp"), assay("metabolomics", "LC-MS", "UPLC-QTOF-MS profiling of the day-9 extract")]),
 "AOA000405": dict(sample_origin=so(["ZAF"], ["Matomani, Johannesburg (mopane worms, purchased)", "AGT, Chamdor (sorghum, purchased)"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["BEL", "ZAF"], ["National Research Foundation Doctoral Scholarship (S22060118259)", "NRF Support for Rated and Unrated Researchers (SRUG2204285188)", "University of Johannesburg Faculty of Science and University Research Committee", "European Union Erasmus+ Key Action 107 International Credit Mobility"], note=EU),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS metabolite profiling of processed mopane worm and sorghum")]),
 "AOA000410": dict(sample_origin=so([], note="Serum from peripartum cardiomyopathy patients at EURObservational Research Programme registry centres in seven countries, which the article does not name."), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["DEU"], ["Deutsche Forschungsgemeinschaft, Walter Benjamin Programme (440662661)", "German Heart Research Foundation (F/31/21)", "Projekt DEAL (open access)"]),
   ethics=eth("approved", "not_stated", "not_applicable", approvals=[ap("Human Research Ethics Committee, University of Cape Town", "ZAF", "R033/2013")]),
   assays=[assay("proteomics", "LC-MS", "DIA label-free LC-MS/MS serum proteomics")]),
 "AOA000478": dict(sample_origin=so(["ZAF"], ["Inactive mine tailings heap, Springs, Johannesburg"]),
   measurement=ms(["ZAF"], ["Mass Spectrometry Laboratory, University of the Witwatersrand"], note="Site from the acknowledgements, which thank the laboratory for use of its LC-QTOF-MS/MS system."),
   data=data("supplement_only", "The specifications table gives the data location as 'With the article'."),
   funding=fund(["ZAF"], ["National Research Foundation, Thuthuka NRF Rating Track (TTK150713125714; TTK150612119319)", "Department of Science and Technology, Artificial Wetland Research (AWARE) project"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted LC-QTOF-MS/MS profiling with GNPS molecular networking")]),
 "AOA000479": dict(organism_group="animal", sample_origin=so(["CUW", "MTQ", "TWN", "TZA"], ["Martinique", "Curaçao", "Taiwan", "Jambiani, Tanzania"]), measurement=ms([], note=NG + " Bruker AV-600 NMR."),
   data=data("not_stated", NODATA),
   funding=fund(["COL", "NLD"], ["COLCIENCIAS, Colombian Government (#728)", "NWO-VIDI (16.161.301)", "NWO-Aspasia (105-010.030)"], note="The acknowledgements add that the Martinique collection was funded by the European Regional Development Fund, the Territorial Collectivity of Martinique, Saint-James Plantations and BRED Banque Populaire."),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of sponge extracts"), assay("metabolomics", "LC-MS", "LC-MS metabolomics of sponge extracts")]),
 "AOA000519": dict(sample_origin=so(["EGY"], ["Home garden, Nasr City, Cairo"]), measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund(["EGY"], ["Academy of Scientific Research and Technology, Ideation Fund (7303)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-HRMS metabolomic profiling of papaya leaf fractions")]),
 "AOA000537": dict(omics_types=["metabolomics", "genomics"], platforms=["LC-MS", "sequencing"], sample_origin=so(["DZA"], note="Spore-forming bacteria isolated from four environments in the Algerian Sahara, listed in Supplementary Table S1."), measurement=ms([], note=NG + " Waters UPLC with Thermo Q Exactive Orbitrap."),
   data=data("public_repository", "Only the genome is deposited; no statement covers the metabolomics data.", deposits=[{"repository": "ENA", "accession": "JBREXF000000000"}]),
   funding=fund([], note="The article states 'Funding: None declared'.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-Orbitrap metabolomics of Bacillus halotolerans cultures"), assay("genomics", "sequencing", "Whole-genome sequencing and genome mining of strain F11")]),
 "AOA000581": dict(omics_types=["glycoproteomics", "proteomics"], platforms=["LC-MS", "mass_cytometry"], sample_origin=so(["IDN", "NLD", "SEN"], ["Pakh and Richard Toll, northern Senegal (rural)", "Dakar (urban)", "Leiden University Medical Center, Netherlands", "Independent validation cohort, Indonesia"]),
   measurement=ms(["NLD"], ["Center for Proteomics and Metabolomics, Leiden University Medical Center", "Flow Cytometry Core Facility, Leiden University Medical Center"], note="Sites from the acknowledgements: IgG Fc glycosylation profiling and mass cytometry acquisition."),
   data=data("public_repository", "Data needed for the conclusions are in the paper and supplement; analysis scripts and data on Zenodo and GitHub.", deposits=[{"repository": "Zenodo", "accession": "10.5281/zenodo.14967877"}]),
   funding=fund(["BEL", "NLD", "USA"], ["EDCTP2 programme, supported by the European Union (TMA20216CDF-1595)", "NWO Spinoza Prize 2021", "NWO-WOTRO Science for Global Development (W 07.30318.019)", "European Research Council Advanced Grant (101055179)", "Silicon Valley Community Foundation (DAF2020-217471)"], note=EU),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Ethics committee, Cheikh Anta Diop University of Dakar", "SEN", "0339/2018/CER/UCAD"), ap("Leiden University Medical Center (CCMO)", "NLD", "NL66287.058.18")]),
   assays=[assay("glycoproteomics", "LC-MS", "LC-MS IgG Fc glycopeptide profiling"), assay("proteomics", "mass_cytometry", "Mass cytometry immune cell profiling")]),
 "AOA000605": dict(organism_group="plant", sample_origin=so(["EGY"], ["Zoological Garden, Giza"]), measurement=ms([], note=NG + " Waters Synapt G2 HDMS."),
   data=data("on_request", "All necessary information is in the publication; raw data available on request."),
   funding=fund([], note="The article states that the authors received no financial support."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Institutional Animal Care and Use Committee, Cairo University (CU-IACUC)", "EGY", "CU III F 84 19")]),
   assays=[assay("metabolomics", "LC-MS", "LC-MS/MS profiling of leaf extract metabolites")]),
 "AOA000359": dict(platforms=["NMR", "GC-MS", "LC-MS"], sample_origin=so(["ZAF"], ["Horticulture Centre, University of South Africa"], note="Soybean grown under shade net and sprayed with dicarboxylic acids."),
   measurement=ms(["ZAF"], ["CSIR NMR and Proteomics laboratories"], note="Sites from the acknowledgements, which thank the CSIR NMR and proteomics laboratory staff."),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/fzygvnzbw7.2"}]),
   funding=fund(["USA"], ["Crop Microclimate Management Inc."], note="Crop Microclimate Management is a US company headquartered in Wilmington."),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H NMR leaf metabolomics"), assay("metabolomics", "GC-MS", "GC-MS of soybean leaves"), assay("proteomics", "LC-MS", "LC-MS/MS leaf proteomics")]),
 "AOA000216": dict(sample_origin=so([], note="Plants grown from seed for the drought experiment; the growing site is not named.", material={"countries": ["EGY"], "description": "Sorghum accessions 11434 and 11431 from the Egyptian National Gene Bank, Agricultural Research Center"}),
   measurement=ms([], note=NG + " MALDI-TOF-MS of excised gel spots."),
   data=data("not_stated", NODATA),
   funding=fund(["DEU"], ["LOEWE research funding programme, Hesse Ministry of Higher Education, Research and the Arts"]),
   ethics=eth(), assays=[assay("proteomics", "gel_based", "2-DE of sorghum leaf proteins under drought and recovery"), assay("proteomics", "MALDI-MS", "MALDI-TOF-MS identification of differential spots")]),
 "AOA000487": dict(sample_origin=so(["DNK"], ["Copenhagen Zoo"], note="Myocardium from Egyptian fruit bats euthanised during routine population management; mouse tissue for comparison.", material={"countries": ["EGY"], "description": "Egyptian fruit bat (Rousettus aegyptiacus), a species native to Africa, including Egypt; captive colony at Copenhagen Zoo, colony origin not stated"}),
   measurement=ms(["GBR"], ["Metabolic flux analysis facility, Barts Cancer Institute, Queen Mary University of London", "School of Physical and Chemical Sciences, Queen Mary University of London (NMR)"], note="LC-MS site from the methods; NMR site from the acknowledgements."),
   data=data("supplement_only", "Within the paper and its Supporting Information files (from the article page)."),
   funding=fund(["GBR", "USA"], ["National Institutes of Health (R00-HL-141702, R01-HL177461)", "Barts Charity (G-002145DA)", "Wellcome Trust Career Re-Entry Fellowship (221604/Z/20/Z)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("UK Home Office, Animals (Scientific Procedures) Act 1986 (mouse procedures)", "GBR")], note="Bat tissue came from routine population management at Copenhagen Zoo; the article states that no separate permit or ethics approval was required."),
   assays=[assay("metabolomics", "NMR", "1H NMR myocardial metabolomics"), assay("metabolomics", "LC-MS", "LC-MS/MS myocardial metabolomics (Q Exactive)")]),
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
