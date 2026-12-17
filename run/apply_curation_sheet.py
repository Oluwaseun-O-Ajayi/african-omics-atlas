"""Apply the rows marked Verify in candidates/curation/curation_sheet.xlsx.

Each Verify row becomes a verified record: every field as written in the sheet, evidence "stated",
curator and review date recorded. Rows with a problem (unknown country code, missing value, unlisted
repository without a country) are listed and left unchanged; fix them in the sheet and run again.
Rows already verified are skipped, so the script can be run as often as needed.

Run:  python run/apply_curation_sheet.py          (checks the sheet, changes nothing)
      python run/apply_curation_sheet.py --apply  (writes the records)
"""
import datetime as dt
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

SHEET = ROOT / "candidates" / "curation" / "curation_sheet.xlsx"
TODAY = dt.date.today().isoformat()
CURATOR = "oluwaseun-o-ajayi"
TERMS = json.loads((ROOT / "schema" / "vocab" / "terms.json").read_text(encoding="utf-8"))
REPOS = {r["key"].lower() for r in json.loads((ROOT / "schema" / "vocab" / "repositories.json").read_text(encoding="utf-8"))["repositories"]}
OMICS_NAMES = {"proteomics": "Proteomics", "metabolomics": "Metabolomics", "lipidomics": "Lipidomics", "glycomics": "Glycomics"}


def split(v):
    return [x.strip() for x in str(v or "").split(";") if x.strip()]


def main():
    import pycountry
    valid = {c.alpha_3 for c in pycountry.countries}
    apply = "--apply" in sys.argv
    ws = load_workbook(SHEET, data_only=True)["Curate"]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    done, problems, skipped = [], [], []
    for values in rows[1:]:
        row = dict(zip(head, values))
        rid = str(row.get("ID") or "").strip()
        decision = str(row.get("Decision") or "").strip().lower()
        if not rid or decision != "verify":
            continue
        path = lib.STUDIES_DIR / f"{rid}.yaml"
        if not path.exists():
            problems.append((rid, "no such record"))
            continue
        rec = lib.load_record(path)
        if rec.get("status") != "indexed":
            skipped.append(rid)
            continue
        errs = []

        def countries(col, allow=()):
            raw = split(row.get(col))
            if len(raw) == 1 and raw[0].lower() in allow:
                return raw[0].lower()
            out = [c.upper() for c in raw]
            bad = [c for c in out if c not in valid]
            if bad:
                errs.append(f"{col}: unknown code {', '.join(bad)}")
            return out

        first, last = countries("First author countries"), countries("Last author countries")
        if not first or not last:
            errs.append("first and last author countries are both needed")
        try:
            n_auth = int(row.get("Number of authors") or 0)
            n_afr = int(row.get("Authors with an African affiliation") or 0)
        except ValueError:
            n_auth = n_afr = 0
        if n_auth < 1 or not 0 <= n_afr <= n_auth:
            errs.append("number of authors and of African-affiliated authors must be whole numbers, the second no larger than the first")
        so = countries("Sample origin countries")
        ms_raw = countries("Measured in", allow=("not stated",))
        if not ms_raw:
            errs.append("Measured in is needed: country codes, or not stated")
        status = str(row.get("Data status") or "").strip()
        if status not in TERMS["data_status"] or status == "not_reviewed":
            errs.append("data status missing or not in the list")
        repos, accs, opc = split(row.get("Repository")), split(row.get("Accession")), split(row.get("Repository country (if new)"))
        deposits = []
        if status in ("public_repository", "controlled_access"):
            if not repos or len(repos) != len(accs):
                errs.append("each repository needs its accession, in the same order")
            for i, (rp, ac) in enumerate(zip(repos, accs)):
                dep = {"repository": rp, "accession": ac}
                if rp.lower() not in REPOS:
                    c = opc[i].upper() if i < len(opc) else ""
                    if c not in valid:
                        errs.append(f"repository '{rp}' is not listed: give its country")
                    dep["operator_country"] = c
                deposits.append(dep)
        fc = countries("Funder countries", allow=("none", "not stated", "unknown"))
        funders = split(row.get("Funders"))
        approval = str(row.get("Ethics approval") or "").strip()
        consent = str(row.get("Consent") or "").strip() or "not_stated"
        permits = str(row.get("Permits (non-human material)") or "").strip() or "not_stated"
        if approval not in ("approved", "not_required", "not_stated"):
            errs.append("ethics approval missing or not in the list")
        bodies, bcs = split(row.get("Approving bodies")), split(row.get("Approval countries"))
        refs = [x.strip() for x in str(row.get("Approval references") or "").split(";")]
        approvals = []
        for i, b in enumerate(bodies):
            c = bcs[i].upper() if i < len(bcs) else ""
            if c not in valid:
                errs.append(f"approving body '{b}' needs its country")
            a = {"body": b, "country": c}
            if i < len(refs) and refs[i]:
                a["reference"] = refs[i][:120]
            approvals.append(a)
        assays = []
        for pair in split(row.get("Assays")):
            if "/" not in pair:
                errs.append(f"assay '{pair}' should read omics/platform")
                continue
            o, p = (x.strip() for x in pair.split("/", 1))
            if o not in TERMS["omics_types"] or p not in TERMS["platforms"]:
                errs.append(f"assay '{pair}' uses a term not in the lists")
                continue
            assays.append({"omics_type": o, "platform": p, "label": f"{OMICS_NAMES.get(o, o.capitalize())} by {p}", "evidence": "stated"})
        if not assays:
            errs.append("at least one assay is needed")
        if errs:
            problems.append((rid, "; ".join(errs)))
            continue

        note = str(row.get("Notes") or "").strip()
        au = rec["authorship"]
        au["first_author"]["countries"], au["senior_author"]["countries"] = first, last
        au["author_count"], au["authors_with_african_affiliation"], au["evidence"] = n_auth, n_afr, "stated"
        old_so = rec.get("sample_origin") or {}
        rec["sample_origin"] = {"countries": so, "evidence": "stated" if so else "not_stated"}
        if split(row.get("Sample sites")):
            rec["sample_origin"]["sites"] = split(row.get("Sample sites"))
        if old_so.get("material_origin"):
            rec["sample_origin"]["material_origin"] = old_so["material_origin"]
        if ms_raw == "not stated":
            rec["measurement"] = {"countries": [], "evidence": "not_stated", "note": "The article does not say where the instrument is located."}
        else:
            rec["measurement"] = {"countries": ms_raw, "evidence": "stated"}
            if split(row.get("Measurement facility")):
                rec["measurement"]["facilities"] = split(row.get("Measurement facility"))
        rec["data"] = {"status": status, "evidence": "stated"}
        if deposits:
            rec["data"]["deposits"] = deposits
        if fc == "none":
            rec["funding"] = {"countries": [], "evidence": "stated", "note": "The article states that the work received no external funding."}
        elif fc in ("not stated", "unknown") or not fc:
            rec["funding"] = {"countries": [], "evidence": "not_stated",
                              "note": "Funders are named but their countries are not clear." if fc == "unknown" else "The article has no funding statement."}
        else:
            rec["funding"] = {"countries": fc, "evidence": "stated"}
        if funders:
            rec["funding"]["funders"] = funders
        rec["ethics"] = {"approval": approval, "consent": consent, "benefit_sharing": permits, "evidence": "stated"}
        if approvals:
            rec["ethics"]["approvals"] = approvals
        rec["assays"] = assays
        rec["omics_types"] = sorted({a["omics_type"] for a in assays} | set(rec.get("omics_types") or []))
        rec["platforms"] = sorted({a["platform"] for a in assays} | set(rec.get("platforms") or []))
        rec["tags"] = [t for t in (rec.get("tags") or []) if t != "auto-indexed"]
        if not rec["tags"]:
            rec.pop("tags")
        rec["status"] = "verified"
        prov = rec.setdefault("provenance", {})
        prov["last_reviewed"], prov["curators"] = TODAY, [CURATOR]
        prov["note"] = (f"Verified on {TODAY} against the relevant article sections (author list and affiliations, methods, data availability, funding, ethics and acknowledgements): every field checked.") + (f" {note}" if note else "")
        done.append(rid)
        if apply:
            lib.dump_record(rec, path)

    for rid in done:
        print(f"{rid}: verified")
    if skipped:
        print(f"\nAlready verified, skipped: {', '.join(skipped)}")
    if problems:
        print("\nNot applied (fix in the sheet and run again):")
        for rid, why in problems:
            print(f"  {rid}: {why}")
    print(f"\n{len(done)} records {'verified' if apply else 'ready to verify'}." + ("" if apply else " Add --apply to write them."))


if __name__ == "__main__":
    main()
