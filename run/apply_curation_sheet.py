"""Apply the rows marked Verify in candidates/curation/curation_sheet.xlsx.

An indexed record marked Verify becomes verified: every field as written in the sheet, evidence "stated",
curator and review date recorded. A verified record marked Verify is rechecked: only the groups of fields the
curator changed are rewritten, and the recheck is recorded. Method details, permits and notes already in a
record are kept wherever the sheet does not change them. Rows with a problem (unknown country code, missing
value, unlisted repository without a country) are listed and left unchanged; fix them in the sheet and run
again. A row already applied today is skipped, so the script can be run as often as needed.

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_curation_sheet import COLUMNS, sheet_values  # noqa: E402

SHEET = ROOT / "candidates" / "curation" / "curation_sheet.xlsx"
TODAY = dt.date.today().isoformat()
CURATOR = "oluwaseun-o-ajayi"
TERMS = json.loads((ROOT / "schema" / "vocab" / "terms.json").read_text(encoding="utf-8"))
REPOS = {r["key"].lower() for r in json.loads((ROOT / "schema" / "vocab" / "repositories.json").read_text(encoding="utf-8"))["repositories"]}
GROUPS = {
    "authors": ["First author countries", "Last author countries", "Number of authors", "Authors with an African affiliation"],
    "sample origin": ["Sample origin countries", "Sample sites"],
    "measurement": ["Measured in", "Measurement facility"],
    "data": ["Data status", "Repository", "Accession", "Repository country (if new)"],
    "funding": ["Funder countries", "Funders"],
    "ethics": ["Ethics approval", "Consent", "Approving bodies", "Approval countries", "Approval references", "Permits (non-human material)"],
    "assays": ["Assays"],
}
SECTIONS = "author list and affiliations, methods, data availability, funding, ethics and acknowledgements"
CURATOR_ID = __import__("re").compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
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
        prov0 = rec.get("provenance") or {}
        if rec.get("status") not in ("indexed", "verified") or (rec.get("status") == "verified" and prov0.get("last_reviewed") == TODAY):
            skipped.append(rid)
            continue
        errs = []
        curator = str(row.get("Checked by") or "").strip().lower() or CURATOR
        if not CURATOR_ID.match(curator):
            errs.append("Checked by: use lower case letters, digits and hyphens, for example a-b-surname")
        before = dict(zip([c[0] for c in COLUMNS], sheet_values(rec)))
        norm = lambda v: "; ".join(x.lower() for x in split(v)) if not isinstance(v, (int, float)) or isinstance(v, bool) else str(int(v))  # noqa: E731
        changed = [g for g, cols in GROUPS.items() if any(norm(row.get(c)) != norm(before.get(c)) for c in cols)]
        recheck = rec["status"] == "verified"
        use = lambda g: (not recheck) or g in changed  # noqa: E731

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
        old = repr(rec)
        if use("authors"):
            au = rec["authorship"]
            au["first_author"]["countries"], au["senior_author"]["countries"] = first, last
            au["author_count"], au["authors_with_african_affiliation"], au["evidence"] = n_auth, n_afr, "stated"
        if use("sample origin"):
            so_d = dict(rec.get("sample_origin") or {})
            so_d["countries"], so_d["evidence"] = so, ("stated" if so else "not_stated")
            if split(row.get("Sample sites")):
                so_d["sites"] = split(row.get("Sample sites"))
            else:
                so_d.pop("sites", None)
            rec["sample_origin"] = so_d
        if use("measurement"):
            if ms_raw == "not stated":
                rec["measurement"] = {"countries": [], "evidence": "not_stated", "note": "The article does not say where the instrument is located."}
            else:
                ms_d = {k: v for k, v in (rec.get("measurement") or {}).items() if k != "note" or "does not say" not in str(v)}
                ms_d["countries"], ms_d["evidence"] = ms_raw, "stated"
                if split(row.get("Measurement facility")):
                    ms_d["facilities"] = split(row.get("Measurement facility"))
                else:
                    ms_d.pop("facilities", None)
                rec["measurement"] = ms_d
        if use("data"):
            d_d = dict(rec.get("data") or {})
            d_d["status"], d_d["evidence"] = status, "stated"
            same_deposits = all(norm(row.get(c)) == norm(before.get(c)) for c in ("Repository", "Accession", "Repository country (if new)"))
            if deposits and not same_deposits:
                d_d["deposits"] = deposits
            elif not deposits:
                d_d.pop("deposits", None)
            rec["data"] = d_d
        if use("funding"):
            if fc == "none":
                rec["funding"] = {"countries": [], "evidence": "stated", "note": "The article states that the work received no external funding."}
            elif fc in ("not stated", "unknown") or not fc:
                rec["funding"] = {"countries": [], "evidence": "not_stated",
                                  "note": "Funders are named but their countries are not clear." if fc == "unknown" else "The article has no funding statement."}
            else:
                rec["funding"] = {"countries": fc, "evidence": "stated"}
            if funders:
                rec["funding"]["funders"] = funders
        if use("ethics"):
            old_et = rec.get("ethics") or {}
            et = {"approval": approval, "consent": consent, "benefit_sharing": permits, "evidence": "stated"}
            if approvals:
                et["approvals"] = approvals
            if permits == "permits_held" and old_et.get("permits"):
                et["permits"] = old_et["permits"]
            if old_et.get("note") and "ethics" not in changed:
                et["note"] = old_et["note"]
            rec["ethics"] = et
        if use("assays"):
            kept = {(a["omics_type"], a["platform"]): a for a in rec.get("assays") or []}
            rec["assays"] = [dict(kept.get((a["omics_type"], a["platform"]), a), evidence="stated") for a in assays]
            rec["omics_types"] = sorted({a["omics_type"] for a in assays})
            rec["platforms"] = sorted({a["platform"] for a in assays})
        rec["tags"] = [t for t in (rec.get("tags") or []) if t != "auto-indexed"]
        if not rec["tags"]:
            rec.pop("tags")
        prov = rec.setdefault("provenance", {})
        if repr(rec) != old or not recheck:
            prov["last_modified"] = TODAY
        prov["last_reviewed"] = TODAY
        prov["curators"] = list(dict.fromkeys((prov.get("curators") or []) + [curator])) if recheck else [curator]
        if recheck:
            what = ("fields changed: " + ", ".join(changed)) if changed else "no changes"
            prov["note"] = (prov.get("note") or "").rstrip() + f" Rechecked on {TODAY} against the relevant article sections ({what})." + (f" {note}" if note else "")
        else:
            prov["note"] = f"Verified on {TODAY} against the relevant article sections ({SECTIONS}): every field checked." + (f" {note}" if note else "")
        rec["status"] = "verified"
        done.append((rid, "rechecked" + (f" ({', '.join(changed)})" if changed else ", no changes") if recheck else "verified"))
        if apply:
            lib.dump_record(rec, path)

    for rid, what in done:
        print(f"{rid}: {what}")
    if skipped:
        print(f"\nAlready applied today, skipped: {', '.join(skipped)}")
    if problems:
        print("\nNot applied (fix in the sheet and run again):")
        for rid, why in problems:
            print(f"  {rid}: {why}")
    print(f"\n{len(done)} records {'written' if apply else 'ready'}." + ("" if apply else " Add --apply to write them."))


if __name__ == "__main__":
    main()
