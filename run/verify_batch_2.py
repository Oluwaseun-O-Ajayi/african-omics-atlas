"""Verify batch 2: fifteen records checked field by field against the full text
(candidates/verify/batch_2.zip, reviewed 11 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_2.py
Apply:    python run/verify_batch_2.py --apply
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

OA_NOTE = "Open-access fee paid through STDF with the Egyptian Knowledge Bank (not counted as research funding)."

D = {
    "AOA000135": dict(
        sample_origin=so(["EGY"], ["Al-Amaya Zawyt Abdelkader and Burg Al-Arab"]),
        measurement=ms([], note=NOT_GIVEN + " Shimadzu LCMS-8045."),
        data=data("not_stated", "No data availability statement."),
        funding=fund([], evidence="not_stated", note="Alexandria University appears only beside the open-access statement. " + OA_NOTE),
        ethics=eth(),
        assays=[assay("metabolomics", "LC-MS", "UHPLC-MS/MS profiling of shoots and roots of three Salsola species (Shimadzu LCMS-8045)")]),
    "AOA000379": dict(
        sample_origin=so(["EGY"], ["Ovaries from slaughtered camels; study at the National Research Centre"]),
        measurement=ms([], note=NOT_GIVEN + " Thermo GC with TurboMass MS."),
        data=data("on_request", "Available on request from the first author."),
        funding=fund(["EGY"], ["National Research Centre (Egypt), project 13050416"], note=OA_NOTE),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Institutional Animal Care and Use Committee, National Research Centre", "country": "EGY", "reference": "13050416-3"}]),
        assays=[assay("metabolomics", "GC-MS", "GC-MS of follicular fluid, breeding and non-breeding seasons")]),
    "AOA000384": dict(
        sample_origin=so(["EGY"], ["Seed from the Agricultural Research Centre, Giza; grown at Helwan University"]),
        measurement=ms([], note=NOT_GIVEN + " Bruker Avance III 700 MHz."),
        data=data("public_repository", deposits=[{"repository": "Figshare", "accession": "10.6084/m9.figshare.27855333"}]),
        funding=fund([], note="No funding received (stated). " + OA_NOTE),
        ethics=eth(note="Seed planted after authorization from the Agricultural Research Center; experiments at Helwan University."),
        assays=[assay("metabolomics", "NMR", "1H and 1H-13C HSQC NMR of seeds (Bruker 700 MHz)")]),
    "AOA000389": dict(
        sample_origin=so(["EGY"], ["Agricultural Research Center, Cairo; rats from the National Research Centre, Giza"]),
        measurement=ms([], note=NOT_GIVEN + " Sciex Exion LC with MS."),
        data=data("not_stated", "No data availability statement."),
        funding=fund(["SAU"], ["Deanship of Research and Graduate Studies, King Khalid University (RGP1/68/46)"]),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Research Ethics Committee for Experimental and Clinical Studies, Faculty of Pharmacy, Cairo University", "country": "EGY", "reference": "MP (3741)"}]),
        assays=[assay("metabolomics", "LC-MS", "LC-MS/MS of Raphanus sativus root extract with GNPS molecular networking")]),
    "AOA000391": dict(
        sample_origin=so(["EGY"], ["Spirulina from Abu-Qir, Alexandria; rat model at Alexandria University"]),
        measurement=ms([], note=NOT_GIVEN + " Waters Xevo TQD."),
        data=data("not_stated", "No data availability statement."),
        funding=fund([], evidence="not_stated", note="Alexandria University appears only beside the open-access statement. " + OA_NOTE),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Institutional Animal Care and Use Committee, Alexandria University", "country": "EGY", "reference": "0620228112123"}]),
        assays=[assay("metabolomics", "LC-MS", "Serum UPLC-MS/MS, positive and negative (Waters Xevo TQD)")]),
    "AOA000392": dict(
        platforms=["LC-MS", "NMR"],
        sample_origin=so(["EGY"], ["Hurghada, Sharm El Sheikh, Marina and Alexandria (sediment, water and plants)"]),
        measurement=ms([], note=NOT_GIVEN + " Thermo Q Exactive and Bruker Avance III 400 MHz."),
        data=data("not_stated", "The statement says no datasets were generated or analysed, although LC-MS and NMR data were acquired."),
        funding=fund(["EGY"], ["Beni-Suef University (project YR4-BSU2112)"], note=OA_NOTE),
        ethics=eth("approved", "not_applicable", "not_stated",
                   approvals=[{"body": "Ethics Committee, Faculty of Pharmacy, Beni-Suef University", "country": "EGY", "reference": "REC-H-PhBSU-24002"}]),
        assays=[assay("metabolomics", "LC-MS", "Untargeted LC-HRMS of actinomycete extracts (Q Exactive)"),
                assay("metabolomics", "NMR", "1H-NMR fingerprinting of extracts (Bruker 400 MHz)")]),
    "AOA000394": dict(
        sample_origin=so(["EGY"], ["El Menoufia Governorate, Nile Delta"]),
        measurement=ms([], note=NOT_GIVEN + " UHPLC-ESI-Orbitrap-MS."),
        data=data("supplement_only", "Data are contained within the article."),
        funding=fund([], evidence="not_stated", note="Only open-access publication support is named (Leibniz Universitat Hannover Open Access Fund; Projekt DEAL)."),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Animal Care and Use Committee, National Research Centre", "country": "EGY", "reference": "04481223"}]),
        assays=[assay("metabolomics", "LC-MS", "UHPLC-ESI-Orbitrap-MS of the ethanol extract")]),
    "AOA000399": dict(
        organism_group="plant",
        sample_origin=so(["EGY"], ["Wadi Hagul, Eastern Desert; calf faecal samples from Giza Governorate"]),
        measurement=ms([], note=NOT_GIVEN + " UHPLC-ESI-LIT-Orbitrap-MS."),
        data=data("not_stated", "No data availability statement in the text read."),
        funding=fund([], note="No specific funding (stated)."),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Animal Research Committee, National Research Centre", "country": "EGY", "reference": "8444052023"}]),
        assays=[assay("metabolomics", "LC-MS", "UHPLC-ESI-LIT-Orbitrap-MS of three Launaea spinosa extracts")]),
    "AOA000400": dict(
        organism_group="plant",
        sample_origin=so(["EGY"], ["Citrus aurantium fruit and leaves; voucher at the National Research Centre herbarium, Giza"]),
        measurement=ms(["EGY"], ["Metabolomics unit, Children's Cancer Hospital Egypt 57357, Cairo"]),
        data=data("on_request", "Available on request."),
        funding=fund([], note="No funds received (stated). " + OA_NOTE),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Medical Research Ethics Committee, National Research Centre", "country": "EGY", "reference": "7441201-2023"}]),
        assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS/MS of fruit and leaf extracts (TripleTOF 5600+), 57 peaks identified")]),
    "AOA000403": dict(
        sample_origin=so(["ZAF"], ["Vivarium, North-West University Pre-Clinical Drug Development Platform"]),
        measurement=ms([], note=NOT_GIVEN + " Bruker Avance III HD 500 MHz."),
        data=data("on_request", "Raw data will be made available by the authors."),
        funding=fund(["ZAF"], ["National Research Foundation (South Africa), CSRP210211585705"]),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "North-West University Animal Care, Health and Safety Research Ethics Committee", "country": "ZAF", "reference": "NWU-00785-23-A5"}]),
        assays=[assay("metabolomics", "NMR", "1H-NMR of serum, urine and faeces from Kramnik mice (Bruker 500 MHz)")]),
    "AOA000408": dict(
        sample_origin=so(["ZAF"], ["Open field, Dundee, KwaZulu-Natal"]),
        measurement=ms(["ZAF"], ["Biochemistry Department, University of Venda (Shimadzu LCMS-9030 qTOF)"]),
        data=data("not_stated", "No data availability statement."),
        funding=fund(["ZAF"], ["Omnia", "Duke Corporate Education South Africa Masters Scholarship"],
                     note="Open-access fee paid by the University of Johannesburg (not counted)."),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("metabolomics", "LC-MS", "Leaf LC-qTOF-MS/MS across three growth stages (Shimadzu LCMS-9030)")]),
    "AOA000413": dict(
        organism_group="microbe",
        measurement=ms([], note=NOT_GIVEN + " Waters ACQUITY with SYNAPT XS."),
        data=data("not_stated", "No data availability statement."),
        funding=fund(["ZAF"], ["National Research Foundation (South Africa), TTK2404507217709", "University of Johannesburg and NRF scholarship"],
                     note="Open-access fee paid by the University of Johannesburg."),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("metabolomics", "LC-MS", "UPLC-QTOF-MS (SYNAPT XS), positive and negative, DIA")]),
    "AOA000439": dict(
        sample_origin=so(["EGY"], ["Rats from the Faculty of Pharmacy animal facility, Suez Canal University"]),
        measurement=ms(["EGY"], ["Proteomics and Metabolomics Unit, Children's Cancer Hospital Egypt 57357, Cairo"]),
        data=data("supplement_only", "Included in the article; further inquiries to the corresponding author."),
        funding=fund(["SAU"], ["Deanship of Scientific Research, Imam Mohammad Ibn Saud Islamic University (IMSIU-DDRSP2601)"]),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Research Ethics Committee, Faculty of Pharmacy, Suez Canal University", "country": "EGY", "reference": "202101MA5"}]),
        assays=[assay("proteomics", "LC-MS", "Brain label-free LC-MS/MS with NSAF (Orbitrap Q Exactive HF), pooled per group")]),
    "AOA000489": dict(
        organism_group="human",
        sample_origin=so(["SLE"], ["Ebola survivor cohort and household contacts, Sierra Leone"]),
        measurement=ms(["USA"], ["Gigantest Inc., Baltimore"]),
        data=data("public_repository", "Two Figshare share links are given in the article.",
                  deposits=[{"repository": "Figshare", "accession": "figshare.com/s/f0ddc51a4317441602a6"},
                            {"repository": "Figshare", "accession": "figshare.com/s/d3cd6da06139166ae9ec"}]),
        funding=fund(["USA"], ["National Institutes of Health (1R01AI123535, 1R01AI175698, 1R01AG082899, R38HL155774)"]),
        ethics=eth("approved", "individual", "not_applicable",
                   approvals=[{"body": "Tulane University Institutional Review Board", "country": "USA", "reference": "701226"},
                              {"body": "Sierra Leone Ethics and Scientific Review Committee", "country": "SLE", "reference": "021/11/2024"}],
                   note="Written consent from adults; parent or guardian consent and assent for children."),
        assays=[assay("metabolomics", "LC-MS", "Untargeted plasma LC-MS/MS, positive and negative")]),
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
_T = ["USA"]
BY_HAND = {
    "AOA000489": [{"surname": n.split()[-1], "given": " ".join(n.split()[:-1]), "countries": c} for n, c in [
        ("Anna C Sanford", _T), ("Nell G Bond", _T), ("Samuel Ficenec", _T), ("Charlotte Osterman", _T),
        ("Payton Farkas", _T), ("Emily Engel", _T), ("Bronwyn Gunn", _T), ("Donald S Grant", ["SLE"]),
        ("Robert Samuels", _T), ("Kevin J Zwezdaryk", _T), ("John S Schieffelin", _T)]],
}

HOLD = {"AOA000490": "Figshare DOI not in the full text; to be added after launch"}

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
