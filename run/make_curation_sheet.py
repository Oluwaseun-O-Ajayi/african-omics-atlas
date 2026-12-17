"""Write the curation sheet: one row per live record (indexed first, then verified for rechecking), ready to
check against the article.

Every field is filled in with what the record says now, so the curator corrects only what the article
contradicts. Rows marked Verify are applied with run/apply_curation_sheet.py: an indexed record becomes
verified; a verified record is rechecked, and only the fields the curator changed are rewritten.

Run:  python run/make_curation_sheet.py
Out:  candidates/curation/curation_sheet.xlsx  (open it in Excel; candidates/ is not published)
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

OUT = ROOT / "candidates" / "curation" / "curation_sheet.xlsx"
TERMS = __import__("json").loads((ROOT / "schema" / "vocab" / "terms.json").read_text(encoding="utf-8"))

COLUMNS = [
    # (header, width, filled by curator?)
    ("ID", 11, False), ("Status", 9, False), ("Title", 48, False), ("Journal", 22, False), ("Year", 6, False),
    ("Article", 30, False), ("Open full text", 30, False),
    ("Decision", 10, True), ("Checked by", 16, True),
    ("First author countries", 12, True), ("Last author countries", 12, True),
    ("Number of authors", 8, True), ("Authors with an African affiliation", 10, True),
    ("Sample origin countries", 12, True), ("Sample sites", 28, True),
    ("Measured in", 12, True), ("Measurement facility", 28, True),
    ("Data status", 16, True), ("Repository", 18, True), ("Accession", 18, True), ("Repository country (if new)", 10, True),
    ("Funder countries", 14, True), ("Funders", 34, True),
    ("Ethics approval", 13, True), ("Consent", 15, True), ("Approving bodies", 30, True),
    ("Approval countries", 12, True), ("Approval references", 16, True), ("Permits (non-human material)", 16, True),
    ("Assays", 26, True), ("Notes", 34, True),
]
HELP = [
    ("Decision", "Verify (every field checked against the relevant article sections) or Hold (leave the record as it is). Blank rows are skipped. "
                 "For a verified record, Verify records a recheck: only the fields you change are rewritten."),
    ("Checked by", "Your curator ID in lower case with hyphens (for example a-b-surname). Leave blank if the founder checked the row."),
    ("Countries", "Three-letter codes (NGA, ZAF, KEN, GBR, USA...), several separated by ; . See the Countries tab."),
    ("First/last author countries", "Countries of the first and last authors' affiliations, as printed in the article."),
    ("Measured in", "Country codes of the instrument location, only if the article says where (acknowledgements count; say so in Notes). Otherwise: not stated."),
    ("Data status", "public_repository, controlled_access, supplement_only, on_request, not_available or not_stated (no data statement)."),
    ("Repository / Accession", "Several deposits: same order in both columns, separated by ; . Repository country only for a repository the Atlas does not list yet."),
    ("Funder countries", "Country codes of the funders in the funding statement; none = the article states no funding; not stated = no funding statement; unknown = funders named but their countries are not clear (list them under Funders)."),
    ("Ethics approval", "approved, not_required or not_stated. Consent: individual, community_and_individual, waived, not_applicable (no human participants) or not_stated."),
    ("Approving bodies", "Several: separated by ; , with their countries and references in the same order (leave a reference blank with ;; if none)."),
    ("Permits", "For plants, animals or microbes collected in a country: permits_held, no_permit_required, not_applicable or not_stated."),
    ("Assays", "omics/platform pairs separated by ; , for example metabolomics/LC-MS; proteomics/LC-MS. Omics: " + ", ".join(TERMS["omics_types"])
     + ". Platforms: " + ", ".join(TERMS["platforms"]) + "."),
    ("Notes", "Anything a reader should know, for example 'Instrument location from the acknowledgements'."),
]


def j(xs):
    return "; ".join(x for x in (xs or []) if x)


def sheet_values(r):
    """The sheet row for a record, as the record stands; apply_curation_sheet.py compares against it."""
    ids = r.get("identifiers") or {}
    au = r.get("authorship") or {}
    so, ms, d, fu, et = (r.get(k) or {} for k in ("sample_origin", "measurement", "data", "funding", "ethics"))
    deps = d.get("deposits") or []
    if fu.get("evidence") == "stated" and not fu.get("countries"):
        fc = "none"
    elif fu.get("countries"):
        fc = j(fu["countries"])
    elif fu.get("funders"):
        fc = "unknown"
    else:
        fc = "not stated"
    aps = et.get("approvals") or []
    assays = j(f"{a['omics_type']}/{a['platform']}" for a in r.get("assays") or []) or (
        j(f"{o}/{p}" for o in r.get("omics_types") or [] for p in (r.get("platforms") or [])[:1]))
    doi = ids.get("doi")
    return [
        r["id"], r["status"], lib.clean_title(r.get("title") or ""), lib.display_journal(r.get("journal") or ""), r.get("year"),
        f"https://doi.org/{doi}" if doi else "",
        f"https://europepmc.org/article/PMC/{ids['pmcid']}" if ids.get("pmcid") else "",
        "", "",
        j((au.get("first_author") or {}).get("countries")), j((au.get("senior_author") or {}).get("countries")),
        au.get("author_count"), au.get("authors_with_african_affiliation"),
        j(so.get("countries")), j(so.get("sites")),
        "" if ms.get("evidence") in (None, "not_reviewed") else (j(ms.get("countries")) or "not stated"), j(ms.get("facilities")),
        d.get("status") if d.get("status") not in (None, "not_reviewed") else "",
        j(x.get("repository") for x in deps), j(x.get("accession") for x in deps), j(x.get("operator_country") for x in deps),
        fc, j(fu.get("funders")),
        et.get("approval") if et.get("evidence") != "not_reviewed" else "", et.get("consent", ""),
        j(a.get("body") for a in aps), j(a.get("country") for a in aps), "; ".join(a.get("reference", "") for a in aps),
        et.get("benefit_sharing", ""),
        assays, "",
    ]


def main():
    import pycountry
    records = [r for r in lib.load_records() if r.get("status") in ("indexed", "verified") and "retracted" not in (r.get("tags") or [])]
    records.sort(key=lambda r: (r["status"] == "verified", 0 if (r.get("identifiers") or {}).get("pmcid") else 1, -(r.get("year") or 0), r["id"]))
    wb = Workbook()
    ws = wb.active
    ws.title = "Curate"
    ws.append([c[0] for c in COLUMNS])
    head_fill, edit_fill = PatternFill("solid", fgColor="174A7C"), PatternFill("solid", fgColor="EEF4FB")
    for i, (name, width, editable) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=i)
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), head_fill
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[cell.column_letter].width = width
    for r in records:
        ws.append(sheet_values(r))
    last = ws.max_row
    for i, (_, _, editable) in enumerate(COLUMNS, start=1):
        if editable:
            for row in range(2, last + 1):
                ws.cell(row=row, column=i).fill = edit_fill
    for row in range(2, last + 1):
        for col in (6, 7):
            c = ws.cell(row=row, column=col)
            if c.value:
                c.hyperlink, c.style = c.value, "Hyperlink"
    lists = {
        "Decision": ["Verify", "Hold"],
        "Data status": [s for s in TERMS["data_status"] if s != "not_reviewed"],
        "Ethics approval": ["approved", "not_required", "not_stated"],
        "Consent": ["individual", "community_and_individual", "waived", "not_applicable", "not_stated"],
        "Permits (non-human material)": ["permits_held", "no_permit_required", "not_applicable", "not_stated"],
    }
    names = [c[0] for c in COLUMNS]
    for name, options in lists.items():
        col = ws.cell(row=1, column=names.index(name) + 1).column_letter
        dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{max(last, 2)}")
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{ws.cell(row=1, column=len(COLUMNS)).column_letter}{last}"

    hp = wb.create_sheet("How to fill")
    hp.append(["Column", "What to enter"])
    hp["A1"].font = hp["B1"].font = Font(bold=True)
    for row in HELP:
        hp.append(list(row))
    hp.column_dimensions["A"].width, hp.column_dimensions["B"].width = 26, 120
    for row in hp.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")

    cs = wb.create_sheet("Countries")
    cs.append(["Code", "Country", "African"])
    africa = lib.african_iso3()
    for c in sorted(pycountry.countries, key=lambda c: (c.alpha_3 not in africa, c.name)):
        cs.append([c.alpha_3, c.name, "yes" if c.alpha_3 in africa else ""])
    cs.column_dimensions["B"].width = 40

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    n_idx = sum(r["status"] == "indexed" for r in records)
    print(f"{len(records)} records written to {OUT.relative_to(ROOT)} ({n_idx} indexed, {len(records) - n_idx} verified for rechecking)")


if __name__ == "__main__":
    main()
