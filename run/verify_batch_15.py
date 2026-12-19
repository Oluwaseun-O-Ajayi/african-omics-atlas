"""Verify batch 15: records checked field by field against the relevant article sections
(candidates/verify/full_302.zip export, sixth tranche, reviewed 19 December 2026).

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
 "AOA000028": dict(sample_origin=so(["EGY"], ["Manshiet Al-Ammar", "Al-Amar Al-Kubra", "Nubaria"]),
   measurement=ms(["EGY"], ["Cairo University"], note="The acknowledgements thank the Alexander von Humboldt Foundation for the purchase of the SPME GC-MS at Cairo University."),
   data=data("on_request", "Available on request from the corresponding author."),
   funding=fund(["DEU"], ["Alexander von Humboldt Foundation (financial support and SPME GC-MS purchase)"], note=CONFLICT),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS primary metabolites and SPME-GC-MS volatiles of apricot fruits and kernels")]),
 "AOA000030": dict(sample_origin=so(["ZAF"], ["Middle-aged Soweto Cohort, Soweto, Johannesburg"]), measurement=ms(["SWE"], ["Olink Proteomics AB, Uppsala"]),
   data=data("on_request", "Not yet public (two-year embargo); available from the corresponding author on reasonable request."),
   funding=fund(["GBR", "ZAF"], ["South African Medical Research Council (with funds from the National Department of Health)", "UK Medical Research Council (Newton Fund)", "GSK Africa Non-Communicable Disease Open Lab (ES/N013891/1)", "National Research Foundation (98561)", "DSI-NRF Centre of Excellence in Human Development"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee (Medical), University of the Witwatersrand", "ZAF", "M160604")]),
   assays=[assay("proteomics", "affinity_proteomics", "Olink targeted plasma proteomics")]),
 "AOA000103": dict(sample_origin=so(["ETH"], ["Clinics in South Omo Zone"]), measurement=ms([], note=NG + " Thermo Q Exactive."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD012412"}]),
   funding=fund(["USA"], ["National Institutes of Health, H3Africa (U01HG007472-01)"], note="DAAD in-country scholarships are also acknowledged."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Research and Ethics Committee, Aklilu Lemma Institute of Pathobiology, Addis Ababa University", "ETH"), ap("National Research Ethics Committee of Ethiopia", "ETH", "3.10/785/07")]),
   assays=[assay("proteomics", "LC-MS", "Label-free LC-MS/MS plasma proteomics (Q Exactive)")]),
 "AOA000115": dict(platforms=["LC-MS"], sample_origin=so(["EGY"], ["Red Sea, about 20 km from Sharm el-Sheikh"]), measurement=ms([], note=NG + " Waters XEVO TQD and Bruker 400 MHz NMR."),
   data=data("not_stated", "The data availability statement reads 'Not applicable'."),
   funding=fund(["SAU"], ["Princess Nourah bint Abdulrahman University Researchers Supporting Project (PNURSP2022R80)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS/MS profiling of a sponge-derived Penicillium chrysogenum extract")]),
 "AOA000230": dict(sample_origin=so(["ZAF"], ["Chronic pain practice, Pretoria"]), measurement=ms([], note=NG + " 500 MHz NMR."),
   data=data("supplement_only", "In the additional files."),
   funding=fund(["ZAF"], ["Technology Innovation Agency, Department of Science and Technology", "Nuclear Technologies in Medicine and the Biosciences Initiative (NTeMBI), Nuclear Energy Corporation of South Africa", "National Research Foundation (bursary)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Pharma Ethics (Pty) Ltd", "ZAF", "11064365")]),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics")]),
 "AOA000241": dict(sample_origin=so(["ZAF", "GMB"], ["Adolescent Cohort Study, Western Cape", "GC6-74 household contact cohort, The Gambia"]), measurement=ms([], note=NG + " SOMAscan assay."),
   data=data("supplement_only", "Within the manuscript and its Supporting Information files."),
   funding=fund(["USA", "ZAF"], ["Bill and Melinda Gates Foundation (OPP1091720, OPP1023483, OPP1065330, OPP1177290; GC6-74 37772; GC12 37885)", "Strategic Health Innovation Partnerships Unit, South African Medical Research Council", "National Institutes of Health (U01AI115619)", "National Research Foundation (86535)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Human Research Ethics Committee, University of Cape Town", "ZAF", "045/2005"), ap("Joint Medical Research Council and Gambian Government Ethics Committee", "GMB", "SCC.1141vs2")]),
   assays=[assay("proteomics", "affinity_proteomics", "SOMAscan aptamer-based plasma proteomics")]),
 "AOA000248": dict(sample_origin=so([], note="Greenhouse-grown tomato lines from seed (TomaTech; Sakata Vegenetics, Lanseria); no field sampling."), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS895"}]),
   funding=fund(["ZAF"], ["National Research Foundation (TTK1206181378; 95818)", "University of Johannesburg (fellowship)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS untargeted leaf metabolomics")]),
 "AOA000250": dict(sample_origin=so([], note="Sorghum seedlings grown from commercial seed (Advance Seed, Krugersdorp) under controlled conditions; no field sampling."), measurement=ms([], note=NG + " Waters SYNAPT G1."),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS1111"}]),
   funding=fund([], note="The article states that the research received no external funding."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-HDMS untargeted metabolomics of sorghum tissues")]),
 "AOA000277": dict(sample_origin=so([], note="Laboratory culture of Mycobacterium tuberculosis H37Rv; no field sampling."), measurement=ms([], note=NG),
   data=data("not_stated", "The data availability statement reads 'Not applicable'."),
   funding=fund([], note="The article states that the research received no specific grant."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GCxGC-TOFMS metabolomics of ciprofloxacin-treated M. tuberculosis")]),
 "AOA000280": dict(sample_origin=so(["GBR"], ["Druridge Bay Marathon, Northumberland, UK"]), measurement=ms([], note=NG + " Bruker Avance III HD 500 MHz."),
   data=data("on_request", "Not publicly available; available on request from the corresponding author."),
   funding=fund(["ZAF"], ["National Research Foundation (130450)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Health Research Ethics Committee, North-West University", "ZAF", "NWU-00163-21-A1")]),
   assays=[assay("metabolomics", "NMR", "1H NMR serum metabolomics")]),
 "AOA000310": dict(sample_origin=so([], note="Arabidopsis lines from the Arabidopsis Biological Resource Center grown in growth rooms; no field sampling."), measurement=ms([], note=NG + " Waters SYNAPT G1."),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS4468"}]),
   funding=fund(["ZAF"], ["National Research Foundation (113313)", "University of Johannesburg (2020URC00211)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UHPLC-qTOF-MS untargeted leaf metabolomics")]),
 "AOA000311": dict(sample_origin=so(["ZAF"], ["Gold mine, Gauteng (acid mine drainage water)", "Horticulture Research Centre greenhouses"]), measurement=ms([], note=NG),
   data=data("not_stated", "The data availability statement reads 'Not applicable'."),
   funding=fund(["ZAF"], ["University of South Africa", "North-West University"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-MS metabolomics of potato tubers")]),
 "AOA000330": dict(sample_origin=so(["EGY"], ["Local market, Alexandria"]), measurement=ms([], note=NG),
   data=data("on_request", "Available from the corresponding author on request, after ethical requirements are met."),
   funding=fund([], note=OA_ONLY, evidence="not_stated"),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Bioethics Committee, Faculty of Pharmacy, Alexandria University", "EGY", "AU06202211937")]),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MS profiling of raw, roasted and fermented licorice")]),
 "AOA000554": dict(organism_group="plant", sample_origin=so([], note="The bark specimens came from different sources listed in Supplementary Table S1; the article text names no place."), measurement=ms([], note=NG),
   data=data("supplement_only", "In the Supplementary Material."),
   funding=fund(["DEU"], ["Alexander von Humboldt Foundation (acknowledged for support)", "Open Access Fund, Leibniz Universität Hannover (publication)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "UPLC-MS fingerprinting of four cinnamon species"), assay("metabolomics", "GC-MS", "GC-MS of silylated primary metabolites")]),
 "AOA000575": dict(sample_origin=so(["GAB"], ["Centre de Recherches Médicales de Lambaréné (CERMEL), Lambaréné"]), measurement=ms(["NLD"], ["Leiden"], note="The article says samples were shipped on dry ice to Leiden for metabolomic analysis."),
   data=data("supplement_only", "In the supplementary tables."),
   funding=fund(["BEL", "DEU", "NLD"], ["Horizon 2020 Framework Programme (WISE PSIA2020AGDG-3316)", "European Union Seventh Framework Programme (602843)", "German Centre for Infection Research (TTU 03.703)", "Bontius Stichting", "Stichting Tabernaleporis", "Leiden University Medical Center Strategic Fund"], note=EU),
   ethics=eth("approved", "individual", "not_applicable", approvals=[ap("Gabonese National Ethics Committee", "GAB")]),
   assays=[assay("metabolomics", "NMR", "1H NMR urine metabolomics (Bruker 600 MHz)"), assay("metabolomics", "LC-MS", "LC-MS urine metabolomics")]),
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
"AOA000019": "data availability statement not in the exported text",
"AOA000093": "funding and data availability statements not in the exported text",
"AOA000097": "data availability statement not in the exported text",
"AOA000223": "funding and data availability statements not in the exported text",
"AOA000479": "funding and data availability statements not in the exported text",
"AOA000515": "data availability statement not in the exported text",
"AOA000569": "data availability statement not in the exported text",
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
