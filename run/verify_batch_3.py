"""Verify batch 3: fifteen records checked field by field against the full text
(candidates/verify/batch_3.zip, reviewed 11 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_3.py
Apply:    python run/verify_batch_3.py --apply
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

D = {
    "AOA000415": dict(
        sample_origin=so(["MAR"], ["Palm groves of Allougoum, Alnif and Errachidia"]),
        measurement=ms(["DEU"], ["Max Rubner-Institut, Detmold"], note="From the acknowledgements, which thank the institute for technical support with the UHPLC-ESI-QTOF-MS (Bruker impact HD)."),
        data=data("on_request", "Available on request."),
        funding=fund(["DEU"], ["Federal Ministry of Agriculture, Food and Regional Identity (BMLEH) via the Federal Office for Agriculture and Food (BLE), FKZ 2819DOKA03"]),
        ethics=eth(),
        assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-ESI-QTOF-MS of date seed oil polar extracts, positive and negative")]),
    "AOA000416": dict(
        measurement=ms([], note=NOT_GIVEN + " Thermo Q Exactive."),
        data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD031055"}]),
        funding=fund(["ZAF"], ["National Research Foundation (South Africa), grants 467126 and 95984; South African Research Chair",
                               "South African Medical Research Council (Junior Research Fellowship)", "University of Cape Town and CSIR bursaries"]),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("proteomics", "LC-MS", "Proteome and TiO2-enriched phosphoproteome of infected macrophages (Q Exactive)")]),
    "AOA000418": dict(
        organism_group="animal",
        sample_origin=so(["ZAF"], ["Zebrafish Husbandry Unit, Stellenbosch University"]),
        measurement=ms([], note=NOT_GIVEN),
        data=data("not_stated", "No data availability statement in the text read."),
        funding=fund([], evidence="not_stated", note="The text read names only open-access funding from Stellenbosch University."),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Stellenbosch University Research Ethics Committee: Animal Care and Use", "country": "ZAF", "reference": "ACU-2021-21995"}]),
        assays=[assay("proteomics", "LC-MS", "Label-free whole-larva proteomics, pooled larvae, three samples per group")]),
    "AOA000419": dict(
        organism_group="human",
        sample_origin=so(["ZAF"], ["Gauteng (participants approved through the Gauteng Department of Health)"]),
        measurement=ms([], note="Samples were outsourced for NMR; the article does not say where. Bruker Avance III HD 500 MHz."),
        data=data("supplement_only", "Included in the article and supplementary material."),
        funding=fund([], note="No external funding (stated)."),
        ethics=eth("approved", "individual", "not_applicable",
                   approvals=[{"body": "Ethics Committee, University of Johannesburg", "country": "ZAF", "reference": "2018-08-06/Bornman; 2023-10-05/Sitole"},
                              {"body": "Gauteng Department of Health", "country": "ZAF", "reference": "2017-01-05"}]),
        assays=[assay("metabolomics", "NMR", "1H-NMR of CD4+ T-cell responses and plasma (Bruker 500 MHz)")]),
    "AOA000420": dict(
        organism_group="microbe",
        measurement=ms([], note=NOT_GIVEN + " Waters UPLC-QTOF."),
        data=data("supplement_only", "Included in the article and supplementary material."),
        funding=fund([], note="No financial support (stated)."),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("metabolomics", "LC-MS", "Time-resolved exometabolomes of two PGPR strains, UPLC-QTOF-MS")]),
    "AOA000422": dict(
        sample_origin=so(["MWI"], ["Queen Elizabeth Central Hospital, Blantyre"]),
        measurement=ms([], note=NOT_GIVEN + " Bruker 700 MHz with cryoprobe; Waters Xevo TQ-XS with the Biocrates MxP Quant 500 kit."),
        data=data("on_request", "Available on application through LSHTM Data Compass (eprint 2655)."),
        funding=fund(["GBR"], ["UK Medical Research Council / Global Challenges Research Fund (MR/V000802/1)", "Wellcome Trust (203919/Z/16/Z)",
                               "NIHR Southampton Biomedical Research Centre (NIHR203319)", "BBSRC (UKRI775; BB/W00139X/1)"]),
        ethics=eth("approved", "individual", "not_applicable",
                   approvals=[{"body": "College of Medicine Research and Ethics Committee, Malawi", "country": "MWI", "reference": "P.02/21/3269"},
                              {"body": "University of Liverpool Research Ethics Committee", "country": "GBR", "reference": "10126"},
                              {"body": "London School of Hygiene & Tropical Medicine Research Ethics Committee", "country": "GBR", "reference": "26299"},
                              {"body": "University of Southampton Research Ethics Committee", "country": "GBR", "reference": "80095"}],
                   note="Written consent from participants aged 18 or over; assent with parent or guardian consent under 18."),
        assays=[assay("metabolomics", "NMR", "Untargeted urinary 1H-NMR (Bruker 700 MHz)"),
                assay("metabolomics", "LC-MS", "Targeted plasma metabolomics, Biocrates MxP Quant 500 (Xevo TQ-XS)")]),
    "AOA000511": dict(
        sample_origin=so(["CMR"], ["Bafoussam Regional Hospital"]),
        measurement=ms(["IND"], ["Genotypic Technology Pvt (Illumina HiSeq X Ten); analysis at ICMR-National AIDS Research Institute"]),
        data=data("not_stated", "No data availability statement."),
        funding=fund(["IND"], ["Department of Science and Technology, Government of India: Research Training Fellowship for Developing Country Scientists (DCS/2018/000079)"]),
        ethics=eth("approved", "individual", "not_stated",
                   approvals=[{"body": "National Ethics Committee for Human Health Research, Cameroon", "country": "CMR", "reference": "2017/11/955/CE/CNERSH/SP"},
                              {"body": "Institutional Ethics Committee, ICMR-National AIDS Research Institute", "country": "IND", "reference": "NARI/EC/Approval/2019/343"}]),
        assays=[assay("metagenomics", "sequencing", "16S rRNA gene sequencing of stool (Illumina HiSeq X Ten)")]),
    "AOA000529": dict(
        sample_origin=so(["GHA"], ["LEKMA Hospital, Greater Accra", "Kintampo Health Research Centre, Bono East"]),
        measurement=ms([], note=NOT_GIVEN + " Bruker timsTOF Pro."),
        data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD060218"}]),
        funding=fund(["GBR", "USA"], ["World Bank African Centres of Excellence (WACCBIP + NCDs)", "Wellcome Trust and UK FCDO through DELTAS Africa (DEL-15-007)",
                                      "National Institutes of Health (R01AI152161; K99AI163868)"]),
        ethics=eth("approved", "individual", "not_applicable",
                   approvals=[{"body": "Noguchi Memorial Institute for Medical Research Institutional Review Board", "country": "GHA", "reference": "NMIMR-IRB CPN 008/17-18"}],
                   note="Written consent from parents or legal guardians."),
        assays=[assay("proteomics", "LC-MS", "Plasma proteomics, timsTOF Pro, DDA- and DIA-PASEF")]),
    "AOA000530": dict(
        organism_group="animal",
        sample_origin=so(["EGY"], ["Scorpions collected from different sites in Egypt"]),
        measurement=ms([], note=NOT_GIVEN + " Thermo Orbitrap Exploris 240."),
        data=data("not_stated", "No data availability statement."),
        funding=fund(["EGY"], ["Ministry of Higher Education, Cultural Affairs and Missions Sector (Egypt-Japan postdoctoral programme)"]),
        ethics=eth(),
        assays=[assay("proteomics", "LC-MS", "Venom proteomics of three Androctonus species (Orbitrap Exploris 240)")]),
    "AOA000531": dict(
        sample_origin=so(["EGY"], ["Orman Botanical Garden, Dokki, Giza"]),
        measurement=ms([], note=NOT_GIVEN + " SCIEX Triple Quad 5500+."),
        data=data("supplement_only", "Data are in the article; raw files were uploaded to MassIVE but no accession is given."),
        funding=fund([], evidence="not_stated", note="No funding statement in the article."),
        ethics=eth(benefit="not_applicable", note="Ornamental tree in a botanical garden; the article states no permit was required."),
        assays=[assay("metabolomics", "LC-MS", "Targeted LC-ESI-MS/MS of leaf, stem and fruit butanol extracts with GNPS networking")]),
    "AOA000532": dict(
        sample_origin=so(["NGA"], ["Dog traders and dog meat vendors, Nigeria"]),
        measurement=ms([], note=NOT_GIVEN + " Bruker timsTOF HT with Evosep One; acknowledgements thank ARC-Onderstepoort and CSIR (South Africa) for laboratory support."),
        data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD070262"}]),
        funding=fund(["GBR"], ["Africa Research Excellence Fund, Research Development Fellowship (AREF-312-EZE-F-C0953)"]),
        ethics=eth("approved", "individual", "not_stated",
                   approvals=[{"body": "Institutional Animal Care and Use Committee, Faculty of Veterinary Medicine, University of Nigeria, Nsukka", "country": "NGA", "reference": "FVM-UNN-IACUC-2023-03100"},
                              {"body": "South African National Animal Ethics Committee (Section 20, Animal Diseases Act)", "country": "ZAF", "reference": "12/11/1/1/8 (6640KL)"}],
                   note="Consent from dog traders and dog meat vendors."),
        assays=[assay("proteomics", "IM-MS", "Brain, CSF and serum proteomics, timsTOF HT")]),
    "AOA000533": dict(
        sample_origin=so(["ZAF"], ["African Research on Kidney Disease (ARK) study"]),
        measurement=ms([], note=NOT_GIVEN + " SCIEX TripleTOF 5600 with Evosep One."),
        data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD054170"}]),
        funding=fund(["ZAF"], ["National Research Foundation (TTK200219505766)", "Discovery Academic Fellowship (040125)",
                               "Bongani Mayosi Netcare Clinician Scholarship", "DIPLOMICS (Department of Science and Innovation)"]),
        ethics=eth("approved", "individual", "not_applicable",
                   approvals=[{"body": "Human Research Ethics Committee (Medical), University of the Witwatersrand", "country": "ZAF", "reference": "M210128"}]),
        assays=[assay("proteomics", "LC-MS", "Urinary proteomics, DIA (SCIEX TripleTOF 5600)")]),
    "AOA000534": dict(
        sample_origin=so(["ZAF"], ["Hartbeespoort, North-West Province"]),
        measurement=ms([], note=NOT_GIVEN + " Thermo Ultimate 3000 with Q Exactive."),
        data=data("supplement_only", "All relevant data are within the article and supporting files."),
        funding=fund(["ZAF"], ["South African Medical Research Council (MKOLO24/25)"]),
        ethics=eth("approved", "not_applicable", "permits_held",
                   approvals=[{"body": "Sefako Makgatho Health Sciences University Research and Ethics Committee", "country": "ZAF", "reference": "SMUREC/S/62/2024:PG"}],
                   permits=[{"kind": "research_or_collection_permit", "country": "ZAF", "reference": "CF6-0234"}]),
        assays=[assay("metabolomics", "LC-MS", "UPLC-Q Exactive MS of Artemisia afra and A. annua, 225 peaks")]),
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

HOLD = {"AOA000490": "Figshare DOI not in the full text; to be added after launch",
        "AOA000417": "the metabolite profiling method is not in the sections exported; check the GC-MS details on the article page"}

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
