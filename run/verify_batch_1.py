"""Verify batch 1: twenty records checked field by field against the full text
(candidates/verify/batch_1.zip, reviewed 10 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_1.py
Apply:    python run/verify_batch_1.py --apply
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
    "AOA000068": dict(
        sample_origin=so(["ZAF"], ["Park Rynie, KwaZulu-Natal (rocky intertidal)"]),
        measurement=ms(["ZAF"], ["Council for Scientific and Industrial Research (CSIR), Pretoria"]),
        data=data("supplement_only", "Data are in the Supporting Information."),
        funding=fund([], evidence="not_stated", note="No funding statement; acknowledgements thank CSIR for instrument access."),
        ethics=eth(note="Ethics clearance not required for sea cucumbers under the UKZN Animal Research Ethics Committee; collection followed DFFE and UKZN recommendations."),
        assays=[assay("metabolomics", "NMR", "1H-NMR of body wall, gonad and gut tissue (Varian 600 MHz)"),
                assay("metabolomics", "LC-MS", "UPLC-QTOF-MS, ESI negative (Waters SYNAPT XS)")]),
    "AOA000074": dict(
        sample_origin=so(["ZAF"], ["Hartbeespoort, North-West Province"]),
        measurement=ms([], note=NOT_GIVEN + " UHPLC-Q Exactive (Thermo)."),
        data=data("supplement_only", "Data are in the article or supplementary materials; further inquiries to the corresponding author."),
        funding=fund(["ZAF"], ["South African Medical Research Council (RCDI-Nested PhD Scholarship Programme)"]),
        ethics=eth(note="Institutional review statement: not applicable (no humans or animals)."),
        assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-Q Exactive, ESI positive and negative")]),
    "AOA000076": dict(
        sample_origin=so(["ZAF"], ["Plant growth room; seed from Sakata Seed Southern Africa"]),
        measurement=ms(["ZAF"], ["Shimadzu South Africa (LCMS-9030 qTOF)"]),
        data=data("on_request", "Available from the corresponding author on reasonable request."),
        funding=fund(["ZAF"], ["National Research Foundation (South Africa), Thuthuka grant TTK2404507217709",
                               "University of Johannesburg and NRF scholarships"]),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-qTOF-MS, ESI positive and negative (Shimadzu LCMS-9030)")]),
    "AOA000081": dict(
        sample_origin=so(["ZAF"], ["Hartbeespoort, North-West Province"]),
        measurement=ms([], note=NOT_GIVEN + " UHPLC-Q Exactive (Thermo)."),
        data=data("not_stated", "No data availability statement."),
        funding=fund(["ZAF"], ["South African Medical Research Council (RCDI-Nested PhD Scholarship Programme)"]),
        ethics=eth(benefit="permits_held", permits=[{"kind": "research_or_collection_permit", "country": "ZAF", "reference": "CF6-0234"}],
                   note="Collection permit granted by the Department of Agriculture and Rural Development, Nature Conservation."),
        assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-Q Exactive, ESI positive and negative, with GNPS molecular networking")]),
    "AOA000088": dict(
        sample_origin=so(["ZAF"], ["Cape Town (Women's Initiative in Sexual Health study)"]),
        measurement=ms([], note="LC-MS/MS on a Q Exactive with nano-UPLC as previously described in the authors' earlier work; this article does not say where."),
        data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD046053"}]),
        funding=fund(["AUS", "NLD", "USA", "ZAF"],
                     ["Carnegie Corporation of New York", "National Research Foundation (South Africa)",
                      "South African Medical Research Council", "Department of Science and Technology (South Africa)",
                      "European and Developing Countries Clinical Trials Partnership (SP.2011.41304.038)",
                      "National Health and Medical Research Council (Australia)"],
                     note="EDCTP is recorded under the Netherlands, where the EDCTP Association is based."),
        ethics=eth("approved", "individual", "not_applicable",
                   approvals=[{"body": "Human Research Ethics Committee, University of Cape Town", "country": "ZAF", "reference": "267/2013; 121/2020"}],
                   note="Written consent from participants over 18; assent and parental consent for younger participants."),
        assays=[assay("proteomics", "LC-MS", "Vaginal swab metaproteomics, nano-LC-MS/MS (Q Exactive)")]),
    "AOA000152": dict(
        organism_group="plant", platforms=["LC-MS"],
        sample_origin=so(["UGA"], ["Nine districts of Uganda, three apiaries each"], note="Propolis (bee-collected plant resin)."),
        measurement=ms(["DEU"], ["MS-UL MS Core Facility, Institute of Analytical Chemistry, Leipzig University"]),
        data=data("supplement_only", "Data are in the supplementary files; original datasets on request."),
        funding=fund(["BEL", "DEU"], ["DAAD Bi-Nationally Supervised Doctoral Degrees/Cotutelle Scholarship",
                                      "European Regional Development Fund (grant 100195374)", "Leipzig University"],
                     note="ERDF is recorded under Belgium (European Union). The publication fee was paid by Leipzig University."),
        ethics=eth("approved", "not_applicable", "not_stated",
                   approvals=[{"body": "Mbarara University Research Ethics Committee", "country": "UGA", "reference": "MUST-2024-1652"},
                              {"body": "Uganda National Council of Science and Technology", "country": "UGA", "reference": "HS5018ES"}]),
        assays=[assay("metabolomics", "LC-MS", "UHPLC-HR-QTOF (Bruker Impact II) with GNPS and SIRIUS annotation")]),
    "AOA000430": dict(
        sample_origin=so(["EGY", "SAU"], ["Rice Research Department, Sakha, Kafr El-Sheikh (three cultivars); KAUST (one cultivar)"],
                         note="Seedlings grown in a growth chamber; location of the chamber not stated."),
        measurement=ms([], note=NOT_GIVEN),
        data=data("supplement_only", "Raw GC-MS files are in the supplementary material. The MetaboLights link in the article is a submission ID, not a public accession."),
        funding=fund([], evidence="not_stated", note=OA_ONLY),
        ethics=eth(),
        assays=[assay("metabolomics", "GC-MS", "Leaf and root GC-MS profiling (114 and 97 metabolites)")]),
    "AOA000432": dict(
        organism_group="plant",
        sample_origin=so([], note="Ocimum sanctum bought as a commercial product (Frontier Co-op, United States); growing location not stated."),
        measurement=ms([], note=NOT_GIVEN),
        data=data("public_repository", deposits=[{"repository": "MassIVE", "accession": "MSV000100925"}]),
        funding=fund([], note="No external funding (stated in article)."),
        ethics=eth(note="Cell lines from ATCC."),
        assays=[assay("metabolomics", "GC-MS", "SPME GC-MS of volatiles (Agilent 7890B/5977A)"),
                assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS (Waters Xevo G3), positive and negative")]),
    "AOA000437": dict(
        sample_origin=so(["EGY"], ["Maize field, Beheira Governorate (larvae from which the bacterium was isolated)"]),
        measurement=ms([], note=NOT_GIVEN),
        data=data("supplement_only", "Data and raw files in the supplementary materials; also on request."),
        funding=fund(["EGY"], ["Al-Azhar University", "Agricultural Research Center (Plant Protection Research Institute)", "National Research Centre"],
                     note="Partial support from the authors' departments, named in the acknowledgements. Open-access fee: STDF with the Egyptian Knowledge Bank."),
        ethics=eth(),
        assays=[assay("metabolomics", "LC-MS", "LC-MS/MS of the bacterial extract, ESI positive"),
                assay("metabolomics", "GC-MS", "HS-GC-MS with NIST library matching")]),
    "AOA000438": dict(
        organism_group="plant",
        sample_origin=so(["EGY"], ["Herbs bought fresh at a market in Alexandria; E. coli isolates from Alexandria laboratories"]),
        measurement=ms([], note=NOT_GIVEN + " Agilent 1260/6546 LC-QTOF."),
        data=data("supplement_only", "All data are included in the article."),
        funding=fund([], evidence="not_stated", note=OA_ONLY),
        ethics=eth(note="Article states ethics approval and consent were not applicable (anonymised bacterial isolates)."),
        assays=[assay("metabolomics", "LC-MS", "Untargeted LC-QTOF-MS/MS, positive and negative (Agilent 6546)")]),
    "AOA000442": dict(
        organism_group="plant",
        sample_origin=so(["EGY"], ["El-Orman Botanical Garden, Giza"]),
        measurement=ms([], note=NOT_GIVEN + " Waters Xevo TQD."),
        data=data("not_stated", "No data availability statement."),
        funding=fund([], evidence="not_stated", note=OA_ONLY + " The publisher's metadata also lists Ain Shams University."),
        ethics=eth(),
        assays=[assay("metabolomics", "LC-MS", "UPLC-ESI-MS, positive and negative (Waters Xevo TQD)")]),
    "AOA000451": dict(
        sample_origin=so(["EGY"], ["Rats housed at Port Said University"]),
        measurement=ms([], note=NOT_GIVEN + " Sciex TripleTOF 5600+."),
        data=data("supplement_only", "Included in the article and supplementary material."),
        funding=fund(["SAU"], ["Deanship of Scientific Research, Imam Mohammad Ibn Saud Islamic University (IMSIU-DDRSP2601)"]),
        ethics=eth("approved", "not_applicable", "not_applicable",
                   approvals=[{"body": "Research Ethics Committee for Experimental and Clinical Studies, Faculty of Science, Port Said University", "country": "EGY", "reference": "PSU.Sci22"}]),
        assays=[assay("proteomics", "LC-MS", "Rat liver proteomics, nano-LC-MS/MS (Sciex TripleTOF 5600+)")]),
    "AOA000458": dict(
        sample_origin=so(["ZAF"], ["Horticulture Research Centre, University of South Africa, Florida"]),
        measurement=ms([], note=NOT_GIVEN + " Shimadzu LCMS-9030; acknowledgements thank UNISA, the University of Venda and the ARC for infrastructure."),
        data=data("supplement_only", "Included in the article and supplementary material."),
        funding=fund(["ZAF"], ["University of South Africa", "National Research Foundation (South Africa), TTK210323590705", "UNISA Women in Research fund"]),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("metabolomics", "LC-MS", "Time-resolved leaf metabolomics, LC-qTOF-MS (Shimadzu 9030)")]),
    "AOA000459": dict(
        organism_group="plant",
        sample_origin=so(["ZAF"], ["Ndima Cash Crop Farms, Westonaria"]),
        measurement=ms(["ZAF"], ["Council for Scientific and Industrial Research (CSIR)"]),
        data=data("on_request", "Available on request from the corresponding author."),
        funding=fund(["ZAF"], ["University of South Africa (M and D bursary)"]),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("metabolomics", "NMR", "1H-NMR of tomato fruit (Varian 600 MHz)")]),
    "AOA000462": dict(
        sample_origin=so(["ZAF"], ["KwaZulu-Natal"]),
        measurement=ms([], note=NOT_GIVEN + " Shimadzu LCMS-9030."),
        data=data("not_stated", "No data availability statement."),
        funding=fund([], note="No external funding (stated in article)."),
        ethics=eth(),
        assays=[assay("metabolomics", "LC-MS", "LC-qTOF-MS/MS of bark extracts, ESI negative (Shimadzu LCMS-9030)")]),
    "AOA000467": dict(
        organism_group="food",
        sample_origin=so(["ZAF"], ["Maize grain from ARC, Pretoria"]),
        measurement=ms([], note=NOT_GIVEN + " Shimadzu UFLC-MS."),
        data=data("on_request", "Raw data will be made available by the authors."),
        funding=fund(["ZAF"], ["FoodBev SETA", "National Research Foundation (South Africa), Thuthuka 121826",
                               "University of Johannesburg (Faculty of Science; University Research Committee)"]),
        ethics=eth(benefit="not_applicable"),
        assays=[assay("metabolomics", "LC-MS", "Targeted LC-MS of amino acids and phenolics across amahewu production")]),
    "AOA000486": dict(
        sample_origin=so(["BEN"], ["Cotonou: Hopital de zone de Calavi, CHU-MEL and St-Joseph hospitals"]),
        measurement=ms(["FRA"], ["Proteom'IC core facility, Institut Cochin, Paris"]),
        data=data("public_repository", deposits=[{"repository": "PRIDE", "accession": "PXD061411"}]),
        funding=fund(["FRA"], ["Agence Nationale de la Recherche (17-CE17-0001; 23-CE17-0050)"]),
        ethics=eth("approved", "not_stated", "not_applicable",
                   approvals=[{"body": "Comite National d'Ethique pour la Recherche en Sante", "country": "BEN", "reference": "N67/MS/DC/SGM/DRFMT/CNERS/SA"},
                              {"body": "Comite consultatif de deontologie et d'ethique, IRD", "country": "FRA"}]),
        assays=[assay("proteomics", "IM-MS", "Parasitised red cell proteomics, nano-LC timsTOF HT, DIA")]),
    "AOA000488": dict(
        organism_group="plant",
        sample_origin=so(["DEU", "FRA", "MAR"], ["University of Jena collection (canopic jars)", "Pierrefeu-du-Var arboretum (resin)", "Azrou (tar)"],
                         material={"countries": ["EGY"], "description": "Embalming residues from two ancient Egyptian canopic jars held in the University of Jena collection."}),
        measurement=ms([], note=NOT_GIVEN + " Agilent 8890/5977B GC-MS."),
        data=data("public_repository", deposits=[{"repository": "Figshare", "accession": "10.6084/m9.figshare.30665321"}]),
        funding=fund(["DEU"], ["Max Planck Institute for Geoanthropology"], note="Open access through Projekt DEAL."),
        ethics=eth(),
        assays=[assay("metabolomics", "GC-MS", "GC-MS of archaeological and reference cedar samples (Agilent 8890/5977B)")]),
    "AOA000489": dict(
        organism_group="human",
        sample_origin=so(["SLE"], ["Ebola survivor cohort and household contacts, Sierra Leone"]),
        measurement=ms(["USA"], ["Gigantest Inc., Baltimore"]),
        data=data("not_stated", "No data availability statement."),
        funding=fund(["USA"], ["National Institutes of Health (R38HL155774, 1R01AG082899, 1R01AI123535)"]),
        ethics=eth("approved", "individual", "not_applicable",
                   approvals=[{"body": "Tulane University Institutional Review Board", "country": "USA", "reference": "701226"},
                              {"body": "Sierra Leone Ethics and Scientific Review Committee", "country": "SLE", "reference": "021/11/2024"}],
                   note="Written consent from adults; parent or guardian consent and assent for children."),
        assays=[assay("metabolomics", "LC-MS", "Untargeted plasma LC-MS/MS (Orbitrap IQ-X), positive and negative")]),
    "AOA000490": dict(
        organism_group="plant",
        sample_origin=so(["ZAF"], ["University of Johannesburg, Doornfontein campus"]),
        measurement=ms([], note=NOT_GIVEN + " Bruker Compact QTOF."),
        data=data("public_repository", "Figshare dataset named in the article; the DOI is not given in the text."),
        funding=fund(["ZAF"], ["University of Johannesburg University Research Committee (075432)"]),
        ethics=eth(note="Collected on the University of Johannesburg campus with institutional permission."),
        assays=[assay("metabolomics", "LC-MS", "LC-QTOF-MS/MS of ripe and green fruit coats (Bruker Compact)")]),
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
