"""Verify batch 21: the last five records held back from batch 20, each checked field by field against the
article text (reviewed 20 December 2026).

AOA000040  PRIDE deposit named in the article without an accession number; data recorded exactly so.
AOA000151  Methods from the Research Square preprint; authors, affiliations and data statement from the
           published Biodegradation version (10.1007/s10532-026-10355-1), whose page names it as the same work.
AOA000242, AOA000284  verified on the founder's decision after re-reading the full text.
AOA000483  funder Thai Union Europe Group recorded under France (its European headquarters).

Dry run:  python run/verify_batch_21.py
Apply:    python run/verify_batch_21.py --apply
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
 "AOA000040": dict(sample_origin=so(["ZAF"], ["Clinical isolate collection, Department of Clinical Microbiology and Infectious Diseases, University of the Witwatersrand"]), measurement=ms([], note=NG),
   data=data("not_stated", "The article says the proteomics data were deposited in PRIDE via ProteomeXchange but gives no accession number."),
   funding=fund(["ZAF"], ["National Research Foundation Research Development Grant for Y-Rated Researchers (116339)", "University Research Committee, University of the Witwatersrand (Friedel Sellschop Award)"]),
   ethics=eth("approved", "not_applicable", "not_stated", approvals=[ap("Animal Research Ethics Committee, University of the Witwatersrand", "ZAF", "AREC-2022/01/01/C"), ap("Institutional Biosafety Committee, University of the Witwatersrand", "ZAF", "20210502Lab")]),
   assays=[assay("proteomics", "LC-MS", "LC-MS/MS cell wall proteomics of Candida parapsilosis")]),
 "AOA000483": dict(sample_origin=so(["SYC"], ["Victoria, during unloading of purse seiners"], note="194 tunas collected in 2013; fished in the Mozambique Channel and the western-central Indian Ocean."),
   measurement=ms(["FRA"], ["MetaToul-AXIOM platform (MetaboHUB), Toxalim, INRAE, Toulouse"]),
   data=data("not_stated", NODATA),
   funding=fund(["FRA"], ["Thai Union Europe Group (formerly MW Brands)", "MetaboHUB national infrastructure (ANR-11-INBS-0010)"], note="Thai Union Europe is the group's European headquarters in France."),
   ethics=eth(), assays=[assay("metabolomics", "NMR", "High-resolution 1H NMR profiling of tuna muscle")]),
 "AOA000151": dict(sample_origin=so(["NGA"], ["Gokana Local Government Area, Ogoniland, Rivers State"]),
   measurement=ms([], note="UHPLC with a Waters SYNAPT XS mass spectrometer; the article does not say where the instrument is located."),
   data=data("supplement_only", "All data supporting the findings are in the paper and its Supplementary Information."),
   funding=fund([], note="Neither the preprint nor the published article page states a funder.", evidence="not_stated"),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-qTOF-MS metabolomics of polluted, remediating and remediated soils")],
   prov_note="Verified on {d} against the Research Square preprint text (methods, sampling, funding) and the published Biodegradation article page (authors, affiliations, data availability)."),
 "AOA000242": dict(sample_origin=so(["ZAF"], note="Tomato cultivars from the Starke Ayres breeding programme, grown in a greenhouse and infected with Ralstonia solanacearum BD 261 (University of Pretoria collection)."),
   measurement=ms([], note="Waters UHPLC-MS; " + NG.lower()),
   data=data("supplement_only", "Supplementary materials are on the publisher site; no repository deposit is named."),
   funding=fund(["ZAF"], ["National Research Foundation (grant 95818)", "University of Johannesburg (fellowships)"]),
   ethics=eth(), assays=[assay("metabolomics", "LC-MS", "Untargeted UHPLC-qTOF-MS profiling of tomato stem tissue after Ralstonia infection")]),
 "AOA000284": dict(sample_origin=so(["ZAF"], ["Mothong, Gauteng (open field and shade net)", "Wild collection, KwaZulu-Natal"]),
   measurement=ms([], note="600 MHz 1H NMR and a Waters UPLC with SYNAPT G1 HDMS; " + NG.lower()),
   data=data("on_request", "Datasets are available from the corresponding author on reasonable request."),
   funding=fund(["ZAF"], ["National Research Foundation (grant 102504)", "University of South Africa"]),
   ethics=eth("approved", "not_applicable", approvals=[ap("Ethics Committee, College of Agriculture and Environmental Sciences, University of South Africa", "ZAF", "2016/CAES/097")]),
   assays=[assay("metabolomics", "NMR", "1H NMR metabolomics of Amaranthus leaf extracts"), assay("metabolomics", "LC-MS", "UPLC-MS profiling of Amaranthus leaf extracts")]),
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
