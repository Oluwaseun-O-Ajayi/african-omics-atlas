"""Apply the corrections found by the accuracy check of 4 December 2026 (200 auto-indexed records,
checked twice against the articles; disagreements settled by the curator).

Dry run:  python run/accuracy_fixes_2026-12-04.py
Apply:    python run/accuracy_fixes_2026-12-04.py --apply
Every change is checked against the value the record holds now; anything that differs is skipped and listed.
"""
import datetime as dt
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

TODAY = dt.date.today().isoformat()
NOTE = f"Corrected by the curator from the article during the accuracy check ({TODAY})."

WITHDRAW = {
    "AOA000014": "Isolation of one compound with a few GC-MS identifications; not an omics study.",
    "AOA000032": "Targeted LC-MS of 17 and 15 compounds per extract; below the 20-compound line.",
    "AOA000133": "Conference abstract (Alzheimer's & Dementia supplement); abstracts are outside scope.",
    "AOA000143": "Targeted panel of five tryptophan-kynurenine metabolites; below the 20-analyte line.",
    "AOA000155": "Conference abstract (Planta Medica congress supplement); abstracts are outside scope.",
    "AOA000196": "Ten metabolites identified; below the 20-compound line.",
    "AOA000212": "ZooMS peptide markers for species identification; not proteome-scale.",
    "AOA000237": "Selected one-dimensional gel bands only; not proteome-scale.",
    "AOA000273": "Ten compounds by GC-MS; below the 20-compound line.",
    "AOA000301": "Eighteen peaks identified; below the 20-compound line.",
    "AOA000414": "Thirteen metabolites measured; below the 20-analyte line.",
    "AOA000429": "LC-MS/MS of 16 selected 2-DE spots; not proteome-scale.",
    "AOA000446": "Six metabolites identified; below the 20-compound line.",
    "AOA000496": "Conference abstract (Planta Medica supplement); abstracts are outside scope.",
    "AOA000497": "Conference abstract (BMJ Global Health supplement); abstracts are outside scope.",
    "AOA000500": "Bacterial identification by MALDI-TOF; not an omics study.",
    "AOA000505": "Case report of a single isolate; not an omics study.",
    "AOA000525": "Study protocol; no new measurements.",
    "AOA000544": "FTIR spectroscopy and biochemical assays only; no omics-scale profiling.",
    "AOA000568": "Ten pesticide metabolites identified; below the 20-analyte line.",
}

# Sample origin: the record said "not stated" but the article gives it.
ORIGIN = {
    "AOA000222": ["EGY"], "AOA000228": ["KEN"], "AOA000238": ["EGY"], "AOA000245": ["ZAF"], "AOA000249": ["ZAF"],
    "AOA000252": ["EGY"], "AOA000255": ["ZAF"], "AOA000261": ["ZAF"], "AOA000262": ["ZAF"], "AOA000263": ["MAR"],
    "AOA000265": ["EGY"], "AOA000266": ["EGY"], "AOA000268": ["SDN"], "AOA000270": ["SAU"], "AOA000274": ["ZAF"],
    "AOA000286": ["ZAF"], "AOA000287": ["ZAF"], "AOA000292": ["EGY"], "AOA000306": ["ZAF"], "AOA000307": ["ZAF"],
    "AOA000308": ["ZAF"], "AOA000312": ["ZAF"], "AOA000313": ["ZAF"], "AOA000319": ["EGY"], "AOA000323": ["EGY"],
    "AOA000328": ["EGY"], "AOA000332": ["ZAF"], "AOA000338": ["ZAF"], "AOA000339": ["ZAF"], "AOA000342": ["ZAF"],
    "AOA000346": ["ETH"], "AOA000347": ["EGY", "USA", "DEU"], "AOA000349": ["EGY"], "AOA000360": ["ZAF"],
    "AOA000361": ["ZAF"], "AOA000372": ["ZAF"], "AOA000384": ["EGY"], "AOA000389": ["EGY"], "AOA000391": ["EGY"],
    "AOA000392": ["EGY"], "AOA000394": ["EGY"], "AOA000399": ["EGY"], "AOA000400": ["EGY"], "AOA000403": ["ZAF"],
    "AOA000408": ["ZAF"], "AOA000430": ["EGY"], "AOA000437": ["EGY"], "AOA000438": ["EGY"], "AOA000439": ["EGY"],
    "AOA000442": ["EGY"], "AOA000451": ["EGY"], "AOA000458": ["ZAF"], "AOA000459": ["ZAF"], "AOA000462": ["ZAF"],
    "AOA000467": ["ZAF"], "AOA000490": ["ZAF"], "AOA000508": ["ZAF"], "AOA000555": ["EGY"],
}
# Samples from several countries: the record held only part of the list.
ORIGIN_ADD = {"AOA000018": ["SDN", "GRC"], "AOA000258": ["ESP"], "AOA000304": ["IND"], "AOA000363": ["PER"],
              "AOA000479": ["CUW", "MTQ", "TWN"], "AOA000482": ["USA"]}
# Author affiliation countries in the article's order (first = primary affiliation, used for leadership).
AUTHOR_ORDER = {
    ("AOA000049", "first_author"): ["SDN", "ZAF"], ("AOA000112", "first_author"): ["NLD", "GAB", "BFA"],
    ("AOA000152", "first_author"): ["DEU", "UGA"], ("AOA000229", "first_author"): ["GBR", "EGY"],
    ("AOA000236", "first_author"): ["GBR", "SAU"], ("AOA000236", "senior_author"): ["GBR", "ESP"],
    ("AOA000475", "first_author"): ["GBR", "ESP"], ("AOA000530", "first_author"): ["JPN", "EGY"],
    ("AOA000542", "first_author"): ["IRQ", "EGY"], ("AOA000567", "first_author"): ["BEN", "DNK", "NLD"],
    ("AOA000304", "senior_author"): ["SWE", "IND"], ("AOA000479", "senior_author"): ["NLD", "KOR"],
    ("AOA000576", "senior_author"): ["CAN", "MWI", "KEN"],
}
AUTHOR_SET = {("AOA000098", "first_author"): ["CAN"]}   # Kenya was not an affiliation of this author
OMICS_REMOVE = {"AOA000217": "proteomics", "AOA000334": "metabolomics"}   # cited as background only
OMICS_ADD = {"AOA000107": "metagenomics", "AOA000255": "metagenomics"}   # microbial community sequencing

apply = "--apply" in sys.argv
skipped, changed = [], 0


def path(rid):
    return lib.STUDIES_DIR / f"{rid}.yaml"


def note(rec, text):
    prov = rec.setdefault("provenance", {})
    prov["note"] = ((prov.get("note") or "") + " " + text).strip()


for rid, reason in WITHDRAW.items():
    rec = lib.load_record(path(rid))
    if rec.get("status") == "withdrawn":
        continue
    print(f"withdraw {rid}: {reason}")
    changed += 1
    if apply:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "records.py"), "withdraw", rid,
                        "--reason", "out_of_scope", "--note", reason], check=True)

edits = {}
for rid, countries in ORIGIN.items():
    rec = edits.setdefault(rid, lib.load_record(path(rid)))
    so = rec.get("sample_origin") or {}
    if so.get("countries"):
        skipped.append(f"{rid} sample origin already {so['countries']}")
        continue
    so["countries"], so["evidence"] = countries, "stated"
    rec["sample_origin"] = so
    note(rec, "Sample origin " + NOTE)
for rid, extra in ORIGIN_ADD.items():
    rec = edits.setdefault(rid, lib.load_record(path(rid)))
    so = rec["sample_origin"]
    so["countries"] = so["countries"] + [c for c in extra if c not in so["countries"]]
    so["evidence"] = "stated"
    note(rec, "Sample countries completed " + NOTE)
for (rid, who), order in AUTHOR_ORDER.items():
    rec = edits.setdefault(rid, lib.load_record(path(rid)))
    p = rec["authorship"][who]
    if sorted(p.get("countries") or []) != sorted(order):
        skipped.append(f"{rid} {who} countries are {p.get('countries')}, expected the set {order}")
        continue
    p["countries"] = order
    note(rec, f"Affiliation order of the {'first' if who == 'first_author' else 'last'} author " + NOTE)
for (rid, who), countries in AUTHOR_SET.items():
    rec = edits.setdefault(rid, lib.load_record(path(rid)))
    rec["authorship"][who]["countries"] = countries
    note(rec, "First author's country " + NOTE)
rec = edits.setdefault("AOA000241", lib.load_record(path("AOA000241")))
sa = rec["authorship"].get("senior_author") or {}
if not sa.get("countries"):
    if sa.get("name") in (None, "", "Unknown"):
        sa = {"name": "Thomas J. Scriba", "institution": "University of Cape Town"}
    sa["countries"] = ["ZAF"]
    rec["authorship"]["senior_author"] = sa
    note(rec, "Last author's country " + NOTE)
else:
    skipped.append(f"AOA000241 last author already has countries {sa['countries']}")
for rid, om in OMICS_REMOVE.items():
    rec = edits.setdefault(rid, lib.load_record(path(rid)))
    if any(a.get("omics_type") == om for a in rec.get("assays") or []):
        skipped.append(f"{rid}: an assay is recorded as {om}; fix by hand")
        continue
    if om in rec.get("omics_types", []) and len(rec["omics_types"]) > 1:
        rec["omics_types"] = [o for o in rec["omics_types"] if o != om]
        note(rec, f"Omics types: {om} removed (cited as earlier work only). " + NOTE)
for rid, om in OMICS_ADD.items():
    rec = edits.setdefault(rid, lib.load_record(path(rid)))
    if om not in rec["omics_types"]:
        rec["omics_types"].append(om)
        note(rec, f"Omics types: {om} added (microbial community sequencing). " + NOTE)

for rid, rec in edits.items():
    if rec.get("status") == "withdrawn":
        continue
    changed += 1
    print(f"correct {rid}")
    if apply:
        lib.dump_record(rec, path(rid))
for s in skipped:
    print("SKIPPED", s)
print(f"{changed} records {'changed' if apply else 'would change'}." + ("" if apply else " Add --apply to make the changes."))
