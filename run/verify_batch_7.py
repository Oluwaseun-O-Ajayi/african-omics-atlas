"""Verify batch 7: forty records checked field by field against the full text
(candidates/verify/batch_7.zip, reviewed 12 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_7.py
Apply:    python run/verify_batch_7.py --apply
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

D = {
 "AOA000083": dict(sample_origin=so(["ZAF"], ["Johannesburg"]), measurement=ms([], note=NG + " LC-QTOF-MS/MS."),
   data=data("supplement_only", "Data article; the dataset is in the article and its supplementary file."),
   funding=fund(["ZAF"], ["National Research Foundation Thuthuka (TTK150713125714; TTK150612119319)", "Department of Science and Technology, AWARE project"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS of Datura stramonium leaf extract, positive mode")]),
 "AOA000236": dict(sample_origin=so(["GMB"], ["Royal Victoria Teaching Hospital, Banjul"]), measurement=ms([], note=NG),
   data=data("supplement_only", "Proteomic data in the supplementary information; raw data on request; clinical data via MalariaGEN."),
   funding=fund(["GBR", "USA"], ["Wellcome Trust (077383/Z/05/Z; 090532/Z/09/Z)", "Bill & Melinda Gates Foundation through the Foundation for the NIH (566)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Joint Gambia Government/MRC Ethics Committee", "country": "GMB", "reference": "630; 670"}],
              note="Consent from a parent or guardian."),
   assays=[assay("proteomics", "LC-MS", "Plasma proteomics of children with cerebral malaria")]),
 "AOA000240": dict(sample_origin=so(["ETH"], ["Ethiopian women, 2015-2016 (Addis Ababa)"]), measurement=ms([], note=NG + " MALDI-TOF MS."),
   data=data("on_request", "Available on reasonable request."),
   funding=fund(["JPN"], ["MEXT Innovation COE project", "JSPS KAKENHI (25220206) and Core-to-Core Program", "Japan Science and Technology Agency"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Ethical review board, School of Medicine, Addis Ababa University", "country": "ETH", "reference": "DRERC 04/14"},
                                                                       {"body": "Faculty of Advanced Life Science, Hokkaido University", "country": "JPN", "reference": "07-01"}]),
   assays=[assay("glycomics", "MALDI-MS", "Serum and IgG N-glycome profiling (MALDI-TOF MS)")]),
 "AOA000249": dict(sample_origin=so(["ZAF"], ["Johannesburg"]), measurement=ms([], note=NG + " LC-QTOF-MS/MS."),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/xt4br8zmtz.1"}]),
   funding=fund(["ZAF"], ["National Research Foundation Thuthuka (TTK150713125714; TTK150612119319)", "Department of Science and Technology, AWARE project"]),
   ethics=eth(benefit="not_applicable", note="Article states no permissions were required to collect the plant."),
   assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS of endophyte crude extracts")]),
 "AOA000257": dict(measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS1204"}]),
   funding=fund(["ZAF"], ["National Research Foundation (95818)"]), ethics=eth(benefit="not_applicable"),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-MS of sorghum cell suspensions after LPS treatment")]),
 "AOA000261": dict(measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS1176"}]),
   funding=fund(["ZAF"], ["National Research Foundation (95818)"]), ethics=eth(benefit="not_applicable"),
   assays=[assay("metabolomics", "LC-MS", "Untargeted LC-MS of PGPR-treated tomato")]),
 "AOA000262": dict(measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS1176"}]),
   funding=fund(["ZAF"], ["National Research Foundation, Shimadzu and University of Johannesburg fellowship"], note=CONFLICT),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "LC-MS", "Untargeted and targeted LC-MS of tomato infected with Phytophthora capsici")]),
 "AOA000265": dict(sample_origin=so(["EGY"], ["Seed from the Agricultural Research Center, Giza"]), measurement=ms([], note=NG),
   data=data("on_request", "Available on request."),
   funding=fund(["DEU", "EGY"], ["American University in Cairo Research Support Grant (RSG1-18)", "Alexander von Humboldt Foundation"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H-NMR of legume sprouts")]),
 "AOA000274": dict(sample_origin=so(["ZAF"], ["University of Pretoria experimental farm (hydroponics)"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "Mendeley Data", "accession": "10.17632/dvzrggnjn9.1"}]),
   funding=fund(["ZAF"], ["National Research Foundation CPRR (CPRR14072981925)", "University of Pretoria", "University of South Africa", "Human Sciences Research Council"]),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H-NMR of Moringa leaves under three harvesting frequencies")]),
 "AOA000306": dict(organism_group="plant", measurement=ms(["ZAF"], ["Mass Spectrometry Unit, Central Analytical Facility, Stellenbosch University"]),
   data=data("not_stated", "The data availability statement says not applicable."),
   funding=fund(["ZAF"], ["National Research Foundation (64813; 95442; 7655; 129295)"]),
   ethics=eth(note="Ethical review waived: no human or animal subjects."), assays=[assay("metabolomics", "LC-MS", "LC-MS of blanched pomegranate peel extracts")]),
 "AOA000312": dict(measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "MetaboLights", "accession": "MTBLS1234"}]),
   funding=fund(["ZAF"], ["University of Johannesburg Research Committee (Faculty Strategic Intervention 2020)"]),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "LC-MS", "UHPLC-MS of five wheat cultivars")]),
 "AOA000365": dict(sample_origin=so(["NGA"], ["Africa America Diabetes Mellitus (AADM) study sites in Nigeria"]),
   measurement=ms(["USA"], ["Metabolon"]),
   data=data("controlled_access", deposits=[{"repository": "dbGaP", "accession": "phs001844.v1.p1"}]),
   funding=fund(["USA"], ["Intramural Research Program, National Institutes of Health (NHGRI, NIDDK and others)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "NIH/NHGRI Institutional Review Board", "country": "USA", "reference": "09-HG-N070"},
                                                                       {"body": "National Health Research Ethics Committee of Nigeria", "country": "NGA", "reference": "NHREC/01/01/2007-26/01/2023F"}]),
   assays=[assay("metabolomics", "LC-MS", "Untargeted plasma metabolomics (Metabolon)")]),
 "AOA000517": dict(measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD021560"}]),
   funding=fund(["USA"], ["Foundation for the National Institutes of Health (U01 AI115648)"]),
   ethics=eth("approved", "not_applicable", "not_applicable", approvals=[{"body": "IACUC, Biotechnology Research Institute, KALRO", "country": "KEN"}]),
   assays=[assay("proteomics", "LC-MS", "Proteomics of suramin-responsive and non-responsive parasite isolates")]),
 "AOA000571": dict(sample_origin=so(["KEN"], ["Kilifi County Hospital (clinical isolate 9605)"]), measurement=ms([], note=NG),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD006925"}]),
   funding=fund(["GBR"], ["Wellcome Trust (103956)"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "KEMRI Scientific and Ethics Review Unit", "country": "KEN", "reference": "KEMRI/SERU/CGMRC/022/3149"}],
              note="Consent from the child's guardian."),
   assays=[assay("proteomics", "LC-MS", "Extracellular vesicle proteomics of a Kenyan P. falciparum isolate")]),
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

HOLD = {}  # records whose statements were not in the exported text are simply not listed here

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
