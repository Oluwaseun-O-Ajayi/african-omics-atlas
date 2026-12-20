"""Verify batch 22: five records checked field by field against the publisher PDFs supplied on
20 December 2026 (candidates/verify/rest2): AOA000089, AOA000102, AOA000169, AOA000173, AOA000178.

AOA000094 is withdrawn as out of scope instead (run/scope_decisions_2026-12-20c.py): its UHPLC-MS/MS work
quantifies 13 phenolic acids against standards, below the 20-analyte threshold.

Dry run:  python run/verify_batch_22.py
Apply:    python run/verify_batch_22.py --apply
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
 "AOA000089": dict(sample_origin=so(["TUN"], note="Cuttings of the Tunisian grapevine cultivar Razegui, rooted and grown in a greenhouse."),
   measurement=ms([], note="2-DE gels imaged on a Bio-Rad VersaDoc and analysed in PDQuest; " + NG.lower()),
   data=data("not_stated", NODATA), funding=fund([], note=NOFUND, evidence="not_stated"), ethics=eth(),
   assays=[assay("proteomics", "gel_based", "2-DE protein profiling of grapevine leaf and root extracts, two extraction methods compared")]),
 "AOA000102": dict(organism_group="plant",
   sample_origin=so(["TUN"], ["El Kef (Boulifa)", "near Beja (Testour)"], note="Barley landrace grains collected in 2013, provided by the Biotechnology Center of Borj Cedria."),
   measurement=ms([], note="2-DE imaged on a Bio-Rad ChemiDoc MP; MALDI-TOF/TOF on a Bruker Ultraflextreme; " + NG.lower()),
   data=data("supplement_only", "Supporting information is on the publisher site; no repository deposit is named."),
   funding=fund(["TUN", "DEU"], ["Tunisian-German Joint Research programme TUNGER (019-0004-06619)", "Ministry of Higher Education and Scientific Research, Tunisia", "Federal Ministry of Education and Research, Germany (FKZ 01DH13018)"]),
   ethics=eth(),
   assays=[assay("proteomics", "gel_based", "2-DE of the albumin/globulin grain fraction"), assay("proteomics", "MALDI-MS", "MALDI-TOF/TOF identification of differentially abundant spots")]),
 "AOA000169": dict(organism_group="plant",
   sample_origin=so(["EGY"], ["Abu Qir Bay, Alexandria"], note="Brown alga Padina pavonica collected in July 2018 and identified at the National Institute of Oceanography and Fisheries."),
   measurement=ms([], note="GC-MS on a DB5MS column; " + NG.lower()),
   data=data("supplement_only", "The data are stated to be available within the article."),
   funding=fund([], note=NOFUND, evidence="not_stated"), ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of three solvent extracts (20 peaks in the acetone extract)")]),
 "AOA000173": dict(sample_origin=so(["EGY"], ["Agricultural Research Center fields, Giza"]),
   measurement=ms([], note="Agilent 7890B GC with triple-quadrupole MS; " + NG.lower()),
   data=data("not_stated", NODATA),
   funding=fund([], note="The article names no funder; the author contributions credit funding acquisition to all four authors.", evidence="not_stated"),
   ethics=eth(note="The article states that ethics approval is not applicable."),
   assays=[assay("metabolomics", "GC-MS", "GC-MS profiling of Corchorus olitorius (18 compounds) and Portulaca oleracea (15 compounds) extracts")]),
 "AOA000178": dict(first_name="Mahmoud Nazeeh",
   sample_origin=so(["EGY"], ["Awlad Saqr, Alsharkia governorate"], note="Streptomyces griseorubens AUMC B-519 isolated from soil."),
   measurement=ms([], note="Thermo Trace GC-TSQ and UPLC-QTOF-MS; " + NG.lower()),
   data=data("not_stated", "No data availability statement; only the 16S rRNA sequence is deposited (GenBank OQ909101)."),
   funding=fund([], note=NOFUND, evidence="not_stated"), ethics=eth(),
   assays=[assay("metabolomics", "GC-MS", "GC-MS of the non-polar fraction (21 compounds)"), assay("metabolomics", "LC-MS", "UPLC-QTOF-MS of the polar fraction (44 compounds)")]),
}

apply = "--apply" in sys.argv
africa = lib.african_iso3()
done, held = [], []
for rid, dec in D.items():
    path = lib.STUDIES_DIR / f"{rid}.yaml"
    if not path.exists():
        held.append((rid, "file not found"))
        continue
    rec = lib.load_record(path)
    if rec.get("status") != "indexed":
        held.append((rid, f"status is {rec.get('status')}"))
        continue
    au = rec["authorship"]
    changes = []
    prov_note = dec.pop("prov_note", None)
    for k, who in (("first_name", "first_author"), ("senior_name", "senior_author")):
        if k in dec:
            name = dec.pop(k)
            if au.get(who, {}).get("name") != name:
                changes.append(f"{who} name {au[who].get('name')} -> {name}")
                au[who]["name"] = name
    au["evidence"] = "stated"
    au["note"] = ("First and last authors confirmed by name in the article PDF; their affiliation countries and the "
                  "author counts are from the publisher's metadata.")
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
    rec["tags"] = [t for t in (rec.get("tags") or []) if t not in ("auto-indexed", "retracted")] or None
    if rec["tags"] is None:
        rec.pop("tags")
    rec["status"] = "verified"
    prov = rec.setdefault("provenance", {})
    prov["last_reviewed"] = TODAY
    prov["curators"] = [CURATOR]
    prov["note"] = prov_note.format(d=TODAY) if prov_note else (f"Verified on {TODAY} against the article PDF (publisher version): first and last authors, methods, "
                    "data availability, funding, ethics and acknowledgements.")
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
