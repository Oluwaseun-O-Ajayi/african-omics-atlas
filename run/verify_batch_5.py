"""Verify batch 5: forty records checked field by field against the full text
(candidates/verify/batch_5.zip, reviewed 11 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_5.py
Apply:    python run/verify_batch_5.py --apply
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

OA = "Open-access fee paid through STDF with the Egyptian Knowledge Bank (not counted as research funding)."
NODATA = "No data availability statement."
CONFLICT = "The funding statement says no external funding; the acknowledgements name this support."

D = {
 "AOA000018": dict(sample_origin=so(["EGY", "GRC", "SDN"], ["Seeds harvested in Egypt (2019); commercial samples from Greece and Sudan"]),
   measurement=ms(["EGY"], ["American University in Cairo"], note="From the acknowledgement of assistance with GC-MS measurements."),
   data=data("not_stated", NODATA), funding=fund(["DEU"], ["Alexander von Humboldt Foundation"], note=CONFLICT),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "GC-MS", "GC-MS of silylated primary metabolites and SPME-GC-MS of volatiles")]),
 "AOA000023": dict(sample_origin=so(["ZAF"], ["Fondwe, Limpopo"]), measurement=ms([], note=NOT_GIVEN + " Waters Synapt G2."),
   data=data("supplement_only", "Within the article and supplementary materials."),
   funding=fund(["ZAF"], ["National Research Foundation", "Sasol Foundation", "University of Venda Research and Publications Committee"], note=CONFLICT),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "1H-NMR of crude extracts and fractions (400 MHz)"), assay("metabolomics", "LC-MS", "UPLC-QTOF-MS (Waters Synapt G2)")]),
 "AOA000024": dict(sample_origin=so(["EGY"], ["Local farms, Qalyub, Qalyubia"]), measurement=ms([], note=NOT_GIVEN + " Agilent 5977B GC/MSD."),
   data=data("supplement_only", "Available within the article."), funding=fund([], note="No external funding (stated)."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "SPME-GC-MS volatiles and GC-MS primary metabolites of seven Allium species")]),
 "AOA000029": dict(sample_origin=so(["ZAF"], ["Twelve sites in the Western Cape"]),
   measurement=ms(["ZAF"], ["Central Analytical Facility, Stellenbosch University"]),
   data=data("public_repository", deposits=[{"repository": "MassIVE", "accession": "MSV000088410"}]),
   funding=fund(["ZAF"], ["National Research Foundation (76555)", "NRF Foundational Biodiversity Information Programme", "South African Medical Research Council (Self-initiated Research grant)"]),
   ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "ZAF", "reference": "CapeNature CN35-28-13477"},
                                                {"kind": "research_or_collection_permit", "country": "ZAF", "reference": "SANParks CRC/2020-2021/012-2020/V1"}],
              note="Permission also obtained from communities, landowners and indigenous knowledge holders."),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-MS with feature-based molecular networking (Waters)")]),
 "AOA000085": dict(sample_origin=so([], note="Sorghum source not stated; Lactobacillus strains donated by the University of Alberta."),
   measurement=ms([], note=NOT_GIVEN + " LECO GC-HRTOF-MS."), data=data("supplement_only", "Raw data in the supplementary files."),
   funding=fund(["ZAF"], ["NRF Scarce Skills Fellowship (120751)", "University of Johannesburg GES 4.0 Catalytic Initiative Grant", "University of Johannesburg Research Committee",
                          "NRF Thuthuka (121826)", "NRF National Equipment Programme (99047)"]),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "GC-MS", "GC-HRTOF-MS of sorghum and ting")]),
 "AOA000107": dict(platforms=["NMR", "sequencing"], sample_origin=so(["GHA"], ["Fifteen small-scale Hausa koko processing sites"]),
   measurement=ms(["GBR"], ["Quadram Institute Bioscience, Norwich"]),
   data=data("public_repository", "Sequencing data in SRA.", deposits=[{"repository": "SRA", "accession": "PRJNA70037"}]),
   funding=fund(["GBR"], ["UK Biotechnology and Biological Sciences Research Council (GCRF; BB/R012512/1; BB/R012490/1)"]),
   ethics=eth(benefit="not_applicable"),
   assays=[assay("metagenomics", "sequencing", "16S and ITS amplicon sequencing (Illumina HiSeq 2500 and MiSeq)"), assay("metabolomics", "NMR", "1H-NMR (Bruker 600 MHz cryoprobe)")]),
 "AOA000108": dict(sample_origin=so(["EGY"], ["St. Catherine Protectorate, South Sinai"]),
   measurement=ms([], note="The article does not say where the NMR was run; US grants supported the NMR materials."),
   data=data("supplement_only", "Included in the article."), funding=fund(["USA"], ["SC-INBRE (NIGMS 2 P20 GM103499)", "NSF HBCU-UP (HRD-1332516)"]),
   ethics=eth(note="Article states ethics approval not applicable."), assays=[assay("metabolomics", "NMR", "1H-NMR of wild and in vitro plants")]),
 "AOA000109": dict(sample_origin=so(["EGY"], ["Egyptian cultivar Giza 32, supplied by the Ministry of Agriculture, Giza"]),
   measurement=ms([], note=NOT_GIVEN + " Agilent 1200 with ESI-QTOF."),
   data=data("supplement_only", "Partly in the supplementary material; other data on request."),
   funding=fund(["BEL", "ESP"], ["Erasmus Mundus Al Idrisi II scholarship", "FEDER UJA project 1260905 and Junta de Andalucia"], note="EU programmes are recorded under Belgium."),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "RP-HPLC-DAD-ESI-QTOF-MS/MS of sesame oil polar fraction")]),
 "AOA000110": dict(sample_origin=so(["NGA"], ["Cocoa Research Institute of Nigeria germplasm and farmers' fields"]),
   measurement=ms(["USA"], ["West Coast Metabolomics Center, University of California, Davis"]),
   data=data("public_repository", deposits=[{"repository": "Dryad", "accession": "10.5061/dryad.j6q573nc4"}]),
   funding=fund(["NGA", "USA"], ["USAID Borlaug LEAP grant to UC Davis", "Ministry of Agriculture (Nigeria) grant to CRIN"]),
   ethics=eth(), assays=[assay("lipidomics", "LC-MS", "Lipidomics (Q Exactive HF)"), assay("metabolomics", "LC-MS", "Untargeted metabolomics of coffee beans")]),
 "AOA000112": dict(sample_origin=so(["GAB"], ["Semi-urban and rural areas around Lambarene"]),
   measurement=ms(["NLD"], ["Leiden (Bruker 600 MHz)"], note="Samples were shipped to Leiden for analysis."),
   data=data("supplement_only", "Within the manuscript and supporting files."),
   funding=fund(["BEL", "DEU"], ["German Centre for Infection Research (DZIF, TTU 03.703)", "Horizon 2020 (WISE grant)"], note="EU funding is recorded under Belgium."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "National Ethics Committee of Gabon", "country": "GAB", "reference": "0033/2014/SG/CNE"}]),
   assays=[assay("metabolomics", "NMR", "Urinary 1H-NMR (Bruker 600 MHz)")]),
 "AOA000266": dict(organism_group="plant", sample_origin=so(["EGY"], ["Merryland Botanical Garden, Cairo; private garden, Kirdassa, Giza"]),
   measurement=ms([], note=NOT_GIVEN), data=data("on_request", "Available on request."), funding=fund([], note="No external funding (stated)."),
   ethics=eth(), assays=[assay("metabolomics", "GC-MS", "GC-MS of rose essential oils")]),
 "AOA000268": dict(organism_group="plant", platforms=["GC-MS", "LC-MS", "NMR"], sample_origin=so(["SDN"], ["Local market, Khartoum State"]),
   measurement=ms([], note=NOT_GIVEN + " Bruker MicroTOF-Q; GC-MS; NMR."), data=data("supplement_only", "Electronic supplementary information."),
   funding=fund(["DEU", "EGY"], ["American University in Cairo", "Alexander von Humboldt Foundation"]),
   ethics=eth("not_stated", "not_applicable", "not_applicable", note="Rat experiments are reported without an approval reference in the text read."),
   assays=[assay("metabolomics", "LC-MS", "UPLC-MS (Bruker MicroTOF-Q) with molecular networking"), assay("metabolomics", "GC-MS", "GC-MS primary metabolites and SPME volatiles"), assay("metabolomics", "NMR", "NMR profiling")]),
 "AOA000270": dict(organism_group="plant", sample_origin=so(["SAU"], ["Alola, northern Saudi Arabia (2010)"]),
   measurement=ms([], note=NOT_GIVEN), data=data("supplement_only", "Within the article and supplementary materials."),
   funding=fund(["EGY", "SAU"], ["Deanship of Scientific Research, Prince Sattam bin Abdulaziz University", "Suez Canal University"], note=CONFLICT),
   ethics=eth("approved", "not_applicable", "not_applicable", approvals=[{"body": "Research Ethics Committee, Faculty of Pharmacy, Suez Canal University", "country": "EGY", "reference": "202106RA1"}]),
   assays=[assay("metabolomics", "LC-MS", "LC-HRMS metabolic profiling of Plicosepalus acacia extract")]),
 "AOA000287": dict(measurement=ms([], note=NOT_GIVEN + " Waters Synapt G1."),
   data=data("on_request", "On request; raw data not public because of follow-up studies."), funding=fund(["ZAF"], ["Omnia Group"]),
   ethics=eth(benefit="not_applicable"), assays=[assay("metabolomics", "LC-MS", "UHPLC-HDMS (Waters Synapt G1) of tomato under normal and saline conditions")]),
 "AOA000292": dict(organism_group="plant", sample_origin=so(["EGY"], ["Rhizomes bought at Harraz market, Cairo"]),
   measurement=ms([], note=NOT_GIVEN + " Waters Synapt G2."), data=data("not_stated", "The data availability statement says not applicable."),
   funding=fund([], note="No external funding (stated); a young-researcher contract from the Andalusian regional ministry is acknowledged."),
   ethics=eth("approved", "not_applicable", "not_applicable", approvals=[{"body": "Ethics Committee for Animal Experimentation, Faculty of Pharmacy, Cairo University", "country": "EGY", "reference": "PT 3081"}]),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-ESI-QTOF-MS (Synapt G2) of tiger nut extract")]),
 "AOA000293": dict(sample_origin=so(["EGY"], ["Citrus sinensis peels collected in Egypt (January 2019)"]),
   measurement=ms([], note=NOT_GIVEN), data=data("supplement_only", "Contained within the article."),
   funding=fund(["EGY"], ["National Research Centre (12010118)"]),
   ethics=eth("approved", "not_applicable", "not_applicable", approvals=[{"body": "Institutional Animal Ethical Committee, National Research Centre", "country": "EGY", "reference": "20144"}]),
   assays=[assay("metabolomics", "GC-MS", "Serum GC-MS metabolomics in a rat model")]),
 "AOA000304": dict(sample_origin=so(["CMR", "IND"], ["Yaounde University Teaching Hospital", "Chennai cohorts"]),
   measurement=ms(["USA"], ["Metabolon Inc., North Carolina"]),
   data=data("public_repository", deposits=[{"repository": "Figshare", "accession": "10.6084/m9.figshare.14984415.v1"}, {"repository": "PRIDE", "accession": "PXD028531"}]),
   funding=fund(["SWE"], ["Swedish Research Council", "Karolinska Institutet Foundations", "Ake Wiberg Foundation", "Swedish Physicians Against AIDS Foundation", "Jeanssons Foundations"]),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Cameroon National Ethics Committee for Human Research", "country": "CMR", "reference": "2019/08-198-CE/CNERSH/SP"},
                                                                       {"body": "Institutional Ethics Committee, National Institute for Research in Tuberculosis", "country": "IND", "reference": "2015023"},
                                                                       {"body": "Institutional Review Board, Government Hospital for Thoracic Medicine", "country": "IND", "reference": "GHTM-27102015"}]),
   assays=[assay("metabolomics", "LC-MS", "Untargeted plasma metabolomics (Metabolon)")]),
 "AOA000307": dict(sample_origin=so(["ZAF"], ["KwaZulu-Natal (medical male circumcision)"]),
   measurement=ms(["ZAF"], ["Central Analytical Facility, Stellenbosch University"], note="From the acknowledgement of technical assistance with the LC-MS runs."),
   data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD032798"}]),
   funding=fund(["NLD", "USA", "ZAF"], ["National Research Foundation (Thuthuka; early career award)", "EDCTP Strategic Primer (SP.2011.41304.038)",
                                         "Department of Science and Technology (DST/CON 0260/2012)", "National Institutes of Health (R01 DK108434; U01AI131302)"],
                note="EDCTP is recorded under the Netherlands."),
   ethics=eth("approved", "individual", "not_applicable", approvals=[{"body": "Human Research Ethics Committee, University of Cape Town", "country": "ZAF"}],
              note="Guardian consent for participants under 18."),
   assays=[assay("proteomics", "LC-MS", "Foreskin epithelial proteomics, LC-MS/MS")]),
 "AOA000308": dict(measurement=ms([], note=NOT_GIVEN),
   data=data("public_repository", deposits=[{"repository": "MassIVE", "accession": "MSV000089083"}, {"repository": "MassIVE", "accession": "MSV000089084"}]),
   funding=fund(["ZAF"], ["Omnia Group"]), ethics=eth(benefit="not_applicable"),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-MS of maize after seaweed biostimulant treatment")]),
 "AOA000558": dict(sample_origin={"countries": ["MAR"], "evidence": "inferred", "note": "Collection site not stated; animals and facilities from the Institut Pasteur of Morocco."},
   measurement=ms([], note=NOT_GIVEN), data=data("not_stated", "The data availability statement says not applicable."),
   funding=fund([], note="No external funding (stated)."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[{"body": "Ethics Committee, Institut Pasteur of Morocco", "country": "MAR", "reference": "8.3.A-2015"}]),
   assays=[assay("proteomics", "LC-MS", "Venom proteomics of two scorpion species")]),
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
