"""Verify batch 23: nineteen records indexed on 30 December 2026 from open-access full text, checked field by field
against the relevant article sections (Europe PMC full text, reviewed 30 December 2026).

For each record this sets sample origin, measurement, data, funding, ethics, method details
(assays) and corrected organism group or platforms, as the article states them.
Authorship is then checked against the article's own author list and affiliations
(Europe PMC full text): first and last author countries are set in the order the article
prints them. A record is set to "verified" only if that author check succeeds; otherwise it
is listed and left as it is.

Dry run:  python run/verify_batch_23.py
Apply:    python run/verify_batch_23.py --apply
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


def assay(omics, platform, label, note=None, other=None):
    a = {"omics_type": omics, "platform": platform, "label": label, "evidence": "stated"}
    if other:
        a["platform_other"] = other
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
 "AOA000645": dict(pmcid="PMC3880178",
   sample_origin=so(["TUN"], ["Ain-Draham, North-West Tunisia"]),
   measurement=ms([], note=NG + " Thermo Electron Trace GC Ultra/Polaris Q GC-MS."),
   data=data("not_stated", NODATA),
   funding=fund(["TUN"], ["Tunisian Ministry of Higher Education and Scientific Research"], note="Named in the acknowledgements; the article has no funding section."),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Local ethics committee of Tunis University for the use and care of animals", "TUN")],
              note="Wistar rats; the article says they were used in accordance with this committee and gives no approval number."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS composition of Lavandula stoechas essential oil")]),
 "AOA000646": dict(pmcid="PMC6261164",
   sample_origin=so(["CMR"], note="Plant materials making up nkui were collected in Cameroon and identified at the National Herbarium; no collection site is named."),
   measurement=ms(["ZAF"], ["LECO Africa application laboratory"], note="LECO Pegasus 4D GCxGC-TOF-MS; the acknowledgements thank LECO Africa for the use of its equipment and application laboratory."),
   data=data("not_stated", NODATA),
   funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(note="The article states the study involves no human or animal testing."),
   assays=[assay("metabolomics", "GC-MS", "HS-SPME GCxGC-TOF-MS flavour profiling of nkui")]),
 "AOA000647": dict(pmcid="PMC7231271",
   sample_origin=so(["ZAF"], ["Agricultural Research Council, Pretoria", "Hartbeespoort, North West Province", "Local market, Florida, Johannesburg"]),
   measurement=ms([], note=NG + " Agilent 7890B with LECO Pegasus 4D GCxGC-TOF-MS detector."),
   data=data("supplement_only", "Raw GC-MS data in the supplementary material (Table S2)."),
   funding=fund(["ZAF"], ["Research Department, University of South Africa (358600)"]),
   ethics=eth("approved", "not_stated", "not_stated", approvals=[ap("College of Agriculture and Environmental Sciences research ethics review committee, University of South Africa", "ZAF")],
              note="Descriptive sensory panel; the article does not describe consent."),
   assays=[assay("metabolomics", "GC-MS", "GCxGC-TOF-MS volatile profiling of South African herbal teas")]),
 "AOA000648": dict(pmcid="PMC5011373",
   sample_origin=so(["CMR"], ["Moutourwa, Far North Region"]),
   measurement=ms([], note=NG + " Agilent HP-6820 GC-FID."),
   data=data("not_stated", NODATA),
   funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth(),
   assays=[assay("metabolomics", "other", "GC-FID composition of Bidens pilosa essential oil",
                 note="GC-FID with identification by retention indices; 27 compounds.", other="GC-FID")]),
 "AOA000649": dict(pmcid="PMC6915439",
   sample_origin=so(["ESP", "MAR", "FRA", "BEL", "DEU", "NLD", "GBR"],
                    note="35 retail margarines by country of origin: 17 Spain, 13 Morocco, and one each from France, Belgium, Germany, the Netherlands and the United Kingdom."),
   measurement=ms([], note=NG + " Agilent 1260 HPLC-DAD."),
   data=data("not_stated", NODATA),
   funding=fund([], note="The article states the research received no external funding."),
   ethics=eth(),
   assays=[assay("metabolomics", "LC-optical", "Untargeted NP- and RP-HPLC-DAD fingerprinting of margarines with chemometrics")]),
 "AOA000650": dict(pmcid="PMC7278710",
   sample_origin=so(["CIV"], ["Adzope, south-eastern Cote d'Ivoire"]),
   measurement=ms([], note=NG + " Agilent 7890B GC with 5977B MSD."),
   data=data("not_stated", NODATA),
   funding=fund(["BEL"], ["Education, Audiovisual and Culture Executive Agency (EOHUB project 600873-EPP-1-2018-1ES-EPPKA2-KA)"], note=EU),
   ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC/MS composition of Zanthoxylum leprieurii essential oils by organ and season")]),
 "AOA000651": dict(pmcid="PMC8434534",
   sample_origin=so(["DZA"], ["Djebel Antar, Bechar, south-west Algeria"]),
   measurement=ms([], note=NG + " Dionex Ultimate 3000 with Thermo LTQ XL; Shimadzu GC-MS QP2010 Ultra."),
   data=data("supplement_only", "The article states the data are contained within the article."),
   funding=fund(["PRT", "BEL", "DZA"], ["Fundacao para a Ciencia e a Tecnologia (LAQV-REQUIMTE, UIDB/50006/2020)", "European Union, QREN, FEDER and COMPETE",
                 "PRFU project (D01N01UN410120210001)", "Algerian Ministry of Higher Education and Scientific Research (PNE programme)"],
              note=EU + " The PNE support is named in the acknowledgements."),
   ethics=eth(),
   assays=[assay("metabolomics", "LC-MS", "UHPLC-DAD-ESI-MS/MSn phenolic profiling of Warionia saharae"),
           assay("metabolomics", "GC-MS", "GC-MS lipophilic profiling after silylation")]),
 "AOA000652": dict(pmcid="PMC3798606",
   sample_origin=so(["NLD", "ZAF"], ["National Institute for Public Health and the Environment (RIVM), Netherlands", "Stellenbosch University, South Africa"],
                    note="Mycobacterial strains from patients in the Netherlands, and positive sputum cultures from South Africa."),
   measurement=ms([], note=NG + " Shimadzu GCMS-QP2010 with an ATAS Optic 3 injector."),
   data=data("not_stated", NODATA),
   funding=fund(["CHE", "NLD"], ["UBS Optimus Foundation", "NanoNextNL"]),
   ethics=eth("approved", "not_stated", "not_stated", approvals=[ap("Health Research Ethics Committee, Stellenbosch University", "ZAF", "N06/09/186")]),
   assays=[assay("metabolomics", "GC-MS", "THM-GC-MS profiling of mycobacteria with a 20-compound classification model")]),
 "AOA000653": dict(pmcid="PMC5560667",
   sample_origin=so(["COM", "FRA"], ["Ngazidja, Moheli and Anjouan, Comoros", "Insectarium, Aix-Marseille University, France"],
                    note="Field-collected engorged mosquitoes from the Comoros, and laboratory-reared Anopheles gambiae fed on known blood sources in Marseille."),
   measurement=ms([], note=NG),
   data=data("supplement_only", "The article states all data are within the paper."),
   funding=fund(["FRA"], ["A*MIDEX project (ANR-11-IDEX-0001-02), Investissements d'Avenir, French National Research Agency"]),
   ethics=eth("approved", "not_stated", "not_stated", approvals=[ap("Human and animal ethics committees, Aix-Marseille University Institutional Animal Care and Use Committee", "FRA")]),
   assays=[assay("proteomics", "MALDI-MS", "MALDI-TOF MS profiles of mosquito blood meals on filter paper")]),
 "AOA000654": dict(pmcid="PMC6162671",
   sample_origin=so(["EGY"], ["El-Hammam region"]),
   measurement=ms([], note=NG + " Agilent 6890N GC-FID and Agilent 5975 GC-MS."),
   data=data("not_stated", NODATA),
   funding=fund(["CZE"], ["Internal Grant Agency, Faculty of Environmental Sciences, Czech University of Life Sciences Prague (20154247/2015)"],
              note="Named in the acknowledgements as partial support."),
   ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC-FID and GC-MS composition of Thymus bovei essential oil")]),
 "AOA000655": dict(pmcid="PMC8703855",
   sample_origin=so(["NGA"], ["Benue, Kogi, Kwara, Nasarawa, Niger and Plateau States", "Kaduna metropolis (mosquito larvae)"]),
   measurement=ms([], note=NG + " Varian CP-3800 GC with Saturn 2000 ion-trap MS."),
   data=data("supplement_only", "The article states the data are available within the manuscript."),
   funding=fund(["NGA"], ["Tertiary Education Trust Fund (TETFund/DR&D/CE/NRF/UNI/CC/22)"]),
   ethics=eth(note="The institutional review board and consent statements read 'Not applicable'."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Vitex negundo essential oils from six Nigerian states")]),
 "AOA000656": dict(pmcid="PMC6274054",
   sample_origin=so(["CMR"], ["Dschang, West Region"]),
   measurement=ms([], note=NG + " Agilent 6890N GC with 5973N MS."),
   data=data("not_stated", NODATA),
   funding=fund(["ITA", "SWE"], ["University of Camerino (FAR 2014/15, FPI000044)", "Swedish Research Council (2012-1932)", "Kempe Foundation"],
              note="Named in the acknowledgements."),
   ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC-MS composition of Erigeron floribundus essential oil")]),
 "AOA000657": dict(pmcid="PMC5551175",
   sample_origin=so(["CMR"], ["Guidiguis, North Region", "Near Foumban, West Region", "Baffou, Menoua Division", "Bamougoum", "Bafoussam market"]),
   measurement=ms([], note=NG + " Agilent 6890N GC with 5973N MS."),
   data=data("not_stated", NODATA),
   funding=fund(["ITA", "BRA"], ["University of Camerino (FAR 2014/15, FPI000044)", "CNPq Science without Borders (scholarship, 206385/2014-5)"],
              note="Named in the acknowledgements."),
   ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC-MS composition of essential oils from six Cameroonian medicinal plants")]),
 "AOA000658": dict(pmcid="PMC5788222",
   sample_origin=so(["EGY"], ["Public garden, Helwan, Cairo"]),
   measurement=ms([], note=NG),
   data=data("not_stated", NODATA),
   funding=fund([], note=NOFUND, evidence="not_stated"),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Research Ethics Committee, Faculty of Pharmaceutical Sciences and Pharmaceutical Industries, Future University in Egypt", "EGY", "REC-FPSPI-5/34")]),
   assays=[assay("metabolomics", "LC-optical", "HPLC of phenolic and flavonoid compounds in Casimiroa edulis extracts")]),
 "AOA000659": dict(pmcid="PMC5761127",
   sample_origin=so(["TUN"], ["Local market, Sfax"]),
   measurement=ms([], note=NG + " Hewlett-Packard 5890 Series II GC coupled to a mass spectrometer."),
   data=data("supplement_only", "The article states all data generated or analysed are included in the article."),
   funding=fund([], note="The funding statement reads 'Not applicable'."),
   ethics=eth("not_stated", "not_applicable", "not_stated", note="Wistar rat study; the ethics statement reads 'Not applicable' and no approval is given."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS composition of Mentha piperita leaf essential oil")]),
 "AOA000660": dict(pmcid="PMC7407589",
   sample_origin=so(["LBN", "FRA", "DZA", "SYR"], note="Cumin seeds bought from supermarkets, local stores or seed companies in four countries."),
   measurement=ms([], note=NG + " HP 5890 Series II GC with 5970 mass spectrometer."),
   data=data("not_stated", NODATA),
   funding=fund(["LBN", "FRA"], ["Lebanese University and National Polytechnic Institute of Toulouse (dual doctoral thesis grant)"],
              note="The funding statement says no external funding; the acknowledgements name this doctoral grant."),
   ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC-MS composition of cumin seed essential oils from four countries")]),
 "AOA000661": dict(pmcid="PMC8305931",
   sample_origin=so(["PRT", "ESP", "EGY", "BRA", "AUS"], ["Madeira Island, Portugal"],
                    note="Certified and regional Madeira sugarcane honeys, and market samples from Spain, Egypt, Brazil and Australia."),
   measurement=ms([], note=NG + " Agilent 6890N GC with 5975 MS."),
   data=data("not_stated", "The data availability statement reads 'Not applicable'."),
   funding=fund(["PRT"], ["Fundacao para a Ciencia e a Tecnologia (UIDB/00674/2020, UIDP/00674/2020)", "ARDITI (M1420-09-5369-FSE-000001)", "Madeira 14-20 Program (M1420-01-0145-FEDER-000005)"]),
   ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "HS-SPME GC-MS volatile fingerprinting of sugarcane honeys with chemometrics")]),
 "AOA000662": dict(pmcid="PMC8510068",
   sample_origin=so(["SAU"], ["Ministry of Agriculture gardens, Qassim Province"]),
   measurement=ms([], note=NG + " Perkin Elmer AutoSystem XL GC-FID."),
   data=data("supplement_only", "The article states the data are in the main text and supplementary file (GC-FID raw data)."),
   funding=fund(["SAU"], ["Deputyship for Research and Innovation, Ministry of Education, Saudi Arabia (QU-IF-1-2-2)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Ethics Committee for Animal Care and Use, College of Pharmacy, Qassim University", "SAU", "2019-CP-11")]),
   assays=[assay("metabolomics", "other", "GC-FID composition of fresh and dried sage essential oil batches",
                 note="GC-FID with identification by retention indices and comparison with published mass spectra.", other="GC-FID")]),
 "AOA000663": dict(pmcid="PMC7645771",
   sample_origin=so(["MWI", "KEN"], ["Queen Elizabeth Hospital, Blantyre, Malawi", "Kilifi County Hospital, Kenya", "Coast Provincial General Hospital, Mombasa, Kenya"]),
   measurement=ms(["NLD"], note="Samples were shipped to the Netherlands for analysis on an Owlstone Lonestar FAIMS unit; the laboratory is not named."),
   data=data("supplement_only", "Raw VOC data and machine-learning results are in the supplementary material."),
   funding=fund(["USA"], ["Thrasher Research Fund (9403)", "Bill & Melinda Gates Foundation, through the CHAIN Network (OPP1131320)"]),
   ethics=eth("approved", "individual", "not_stated", approvals=[ap("College of Medicine Research Ethics Committee, University of Malawi", "MWI"), ap("KEMRI Ethical Review Committee", "KEN"),
              ap("Oxford Tropical Research Ethics Committee", "GBR"), ap("The Hospital for Sick Children, Toronto", "CAN")],
              note="Informed consent was obtained from parents."),
   assays=[assay("metabolomics", "other", "Untargeted faecal VOC profiling by FAIMS", note="Field asymmetric ion mobility spectrometry, without mass spectrometry.", other="FAIMS (field asymmetric ion mobility spectrometry)")]),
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


def _plain(name):
    """Lower case without accents or punctuation, so Sebai matches Sebaï."""
    import unicodedata
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower())


def same_person(rec_name, a):
    s = _plain(a["surname"])
    return bool(s) and s in _plain(rec_name)


# author lists read by hand from the Europe PMC record when the script cannot fetch them
BY_HAND = {}
HOLD = {}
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
    pmcid = dec["pmcid"]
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
    rec["identifiers"]["pmcid"] = pmcid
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
