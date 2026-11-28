"""Facility registry: laboratories and core facilities in Africa that run omics instruments.

Facilities register themselves through the website form (format "aoa-facility/1"), submitted as a
GitHub issue labelled "facility". This script checks the submission, mints an AOAF identifier in the
append-only ledger data/facility_ids.csv, writes data/facilities/AOAF#####.yaml, and links the facility
to Atlas studies whose measurement facilities name it.

    python scripts/facilities.py --body-file issue.md --issue 12 --author github-user --out result.json
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402
import intake  # noqa: E402

FORMAT = "aoa-facility/1"
DIR = lib.ROOT / "data" / "facilities"
LEDGER = lib.ROOT / "data" / "facility_ids.csv"
SCHEMA = lib.ROOT / "schema" / "facility.schema.json"
SERVICES = {
    "sample_preparation": "Sample preparation", "proteomics": "Proteomics", "metabolomics": "Metabolomics",
    "lipidomics": "Lipidomics", "glycomics": "Glycomics", "metallomics": "Metallomics / elemental analysis",
    "targeted_quantification": "Targeted quantification", "nmr": "NMR analysis", "sequencing": "Sequencing",
    "imaging": "Imaging (MS or spectroscopic)", "data_analysis": "Data analysis and bioinformatics",
    "training": "Training and workshops", "method_development": "Method development", "other": "Other (please specify)",
}
GROUPS = {"own_institution": "Own institution", "academic_national": "Academic users in the same country",
          "academic_african": "Academic users elsewhere in Africa", "academic_international": "Academic users outside Africa",
          "students": "Students", "government_ngo": "Government and non-profit organisations", "industry": "Industry and commercial clients"}
TERMS = {"free": "Free of charge", "cost_recovery": "Paid, cost-recovery rate", "commercial_rate": "Paid, commercial rate",
         "collaboration": "Through collaboration or co-authorship", "on_request": "Terms on request", "not_offered": "Not offered"}
ACCESS = GROUPS  # kept for the site export


def read_ledger(path: Path | None = None) -> list[dict]:
    path = path or LEDGER
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def mint(note: str, path: Path | None = None) -> str:
    path = path or LEDGER
    nums = [int(r["id"][4:]) for r in read_ledger(path)]
    new = f"AOAF{(max(nums) + 1) if nums else 1:05d}"
    exists = path.exists() and path.stat().st_size > 0
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "minted", "kind", "note"])
        if not exists:
            w.writeheader()
        w.writerow({"id": new, "minted": dt.date.today().isoformat(), "kind": "facility", "note": note[:80]})
    return new


def load_all(directory: Path | None = None) -> list[dict]:
    directory = directory or DIR
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("AOAF*.yaml"))] if directory.exists() else []


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def existing_for(d: dict, directory: Path | None = None) -> str | None:
    key = (norm(d.get("name")), norm(d.get("institution")), d.get("country"))
    for f in load_all(directory):
        if (norm(f["name"]), norm(f["institution"]), f["country"]) == key:
            return f["id"]
    return None


def extract(body: str) -> dict | None:
    for c in re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", body or "", re.S) or [body or ""]:
        s, e = c.find("{"), c.rfind("}")
        if s == -1:
            continue
        try:
            d = json.loads(c[s:e + 1])
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and d.get("format") == FORMAT:
            return d
    return None


def build(d: dict, issue: int, user: str, orcid_names: list[str] | None, today: dt.date):
    errors: list[str] = []
    need = lambda ok, msg: ok or errors.append(msg)  # noqa: E731
    terms = lib.load_terms()
    africa = lib.african_iso3()
    need(len((d.get("name") or "").strip()) >= 3, "Facility name: required.")
    need(len((d.get("institution") or "").strip()) >= 2, "Institution: required.")
    need(d.get("country") in africa, "Country: the registry lists facilities located in African countries.")
    need(len((d.get("city") or "").strip()) >= 2, "City: required.")
    if d.get("website"):
        need(bool(re.match(r"^https?://\S+$", d["website"])), "Website: give a full address starting with https://")
    if d.get("contact_email"):
        need(bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", d["contact_email"])), "Contact email: check the address.")
    plats = d.get("platforms") or []
    need(bool(plats) and all(p in terms["platforms"] for p in plats), "Platforms: choose at least one.")
    if "other" in plats:
        need(bool((d.get("platform_other") or "").strip()), "Platforms: name the platform you chose as Other.")
    serv = d.get("services") or []
    need(bool(serv) and all(s in SERVICES for s in serv), "Services: choose at least one.")
    if "other" in serv:
        need(bool((d.get("services_other") or "").strip()), "Services: name the service you chose as Other.")
    terms_in = {k: v for k, v in (d.get("access_terms") or {}).items() if v}
    need(all(k in GROUPS and v in TERMS for k, v in terms_in.items()), "Access and fees: unknown option.")
    need(any(v != "not_offered" for v in terms_in.values()), "Access and fees: state the terms for at least one group of users.")
    acc = [k for k in GROUPS if terms_in.get(k) not in (None, "not_offered")]
    if d.get("pricing_url"):
        need(bool(re.match(r"^https?://\S+$", d["pricing_url"])), "Price list: give a full address starting with https://")
    if len(d.get("fee_notes") or "") > 500:
        errors.append("Fee notes: keep them under 500 characters.")
    insts = []
    for i in d.get("instruments") or []:
        if (i.get("model") or "").strip():
            x = {"model": i["model"].strip()[:150]}
            if (i.get("vendor") or "").strip():
                x["vendor"] = i["vendor"].strip()[:100]
            for k, lo, hi in (("count", 1, 100), ("year_installed", 1950, today.year)):
                v = i.get(k)
                if v not in (None, ""):
                    ok = isinstance(v, int) and lo <= v <= hi
                    need(ok, f"Instrument {x['model']}: {k.replace('_', ' ')} must be a whole number between {lo} and {hi}.")
                    if ok:
                        x[k] = v
            insts.append(x)
    reg = d.get("registrant") or {}
    orcid = (reg.get("orcid") or "").strip().upper()
    need(len((reg.get("name") or "").strip()) >= 3, "Your name: required.")
    need(intake.orcid_ok(orcid), "ORCID iD: check the digits (format 0000-0000-0000-0000).")
    if orcid_names is None and intake.orcid_ok(orcid):
        errors.append("ORCID iD: this ORCID does not exist.")
    if orcid_names and reg.get("name") and not intake.name_matches(reg["name"], orcid_names):
        errors.append("ORCID iD: the name on this ORCID record does not match your name. Use your own ORCID.")
    decl = d.get("declarations") or {}
    need(bool(decl.get("authorised") and decl.get("accurate") and decl.get("public")), "Declarations: tick all three boxes.")
    if len((d.get("description") or "")) > 1500:
        errors.append("Description: keep it under 1,500 characters.")
    if errors:
        return None, errors
    rec = {"id": "AOAF00000", "schema_version": "1.0", "status": "registered", "name": d["name"].strip(),
           "institution": d["institution"].strip(), "country": d["country"], "city": d["city"].strip(),
           "platforms": plats, "services": serv, "access_terms": {k: terms_in[k] for k in GROUPS if k in terms_in}, "access": acc,
           "registration": {"registrant": reg["name"].strip(), "registrant_orcid": orcid, "submitted": today.isoformat(),
                            "issue": issue, "github": user}}
    for k in ("website", "contact_email", "platform_other", "services_other", "pricing_url", "fee_notes"):
        if (d.get(k) or "").strip():
            rec[k] = d[k].strip()
    if (reg.get("role") or "").strip():
        rec["registration"]["role"] = reg["role"].strip()[:100]
    if insts:
        rec["instruments"] = insts
    st = [s for s in d.get("sample_types") or [] if s in terms["sample_types"]]
    if st:
        rec["sample_types"] = st
    if (d.get("description") or "").strip():
        rec["description"] = d["description"].strip()
    return rec, []


def link_studies(fac: dict, records: list[dict]) -> list[str]:
    """Atlas studies whose recorded measurement facilities name this facility or its institution."""
    names = {norm(fac["name"]), norm(fac["institution"])}
    out = []
    for r in records:
        m = r.get("measurement") or {}
        if fac["country"] not in (m.get("countries") or []):
            continue
        if any(n and n in norm(f) for f in m.get("facilities") or [] for n in names):
            out.append(r["id"])
    return out


SCIENCE_WORDS = {"mass", "spectrometry", "proteomics", "proteomic", "metabolomics", "metabolomic", "genomics", "genomic",
                 "lipidomics", "sequencing", "analytical", "central", "laboratories", "unit", "centre", "network", "core",
                 "facility", "facilities", "platform", "research", "national", "regional", "institute", "for", "and", "of",
                 "the", "biotechnology", "molecular", "biology", "clinical", "medical", "university", "department"}


def _distinctive(name: str) -> bool:
    """True when a facility name says which facility it is, not only what it does
    ("Centre for Human Metabolomics", not "Mass Spectrometry Unit")."""
    head = re.split(r",|\s+(?:of the|in)\s+", name)[0]
    return any(w not in SCIENCE_WORDS for w in re.findall(r"[a-zà-ÿ]+", head.lower()))


def from_studies(records: list[dict], registered: list[dict]) -> list[dict]:
    """Facilities named in published studies that have not registered, for the directory.

    Only facts from the studies are used: the facility name as printed, its institution and country from ROR,
    the platforms of the linked studies and the studies themselves. A name is listed only when ROR places it
    in an African country. Contact details, services and access terms stay empty until the facility claims
    the entry by registering.
    """
    from profiles import iso3
    from pipeline.facility_text import _same
    africa = lib.african_iso3()
    taken = [(norm(f.get("name", "")), f.get("country")) for f in registered if norm(f.get("name", ""))]
    live = [r for r in records if r.get("status") in ("indexed", "verified") and "retracted" not in (r.get("tags") or [])]
    out: dict[str, dict] = {}

    def add(e, r):
        e["platforms"] = sorted(set(e["platforms"]) | set(r.get("platforms") or []))
        e["studies"] = sorted(set(e["studies"]) | {r["id"]})

    # First, facilities that ROR places in Africa. Spelling variants of one facility (Center/Centre,
    # Labs/Laboratories, with or without the city) become one entry.
    for r in live:
        for o in r.get("organisations") or []:
            if o.get("role") != "facility" or not o.get("ror"):
                continue
            country = iso3(o.get("ror_country") or "")
            if country not in africa:
                continue
            name = re.split(r"\s*\(", o["name"])[0].strip(" ,")
            n = norm(name)
            if not n or any(c == country and (t in n or n in t) for t, c in taken):
                continue
            key = f"{o['ror']}|{_same(name)}"
            e = out.get(key)
            if e is None:
                e = out[key] = {"id": "", "status": "from_studies", "name": name, "institution": o.get("ror_name") or "",
                                "ror": o["ror"], "country": country, "city": "", "platforms": [], "services": [], "studies": []}
            elif len(name) > len(e["name"]):
                e["name"] = name  # keep the fullest form of the name
            add(e, r)
    # Then studies that name one of those facilities without its institution ("Centre for Human Metabolomics").
    by_same = {}
    for k, e in out.items():
        if _distinctive(e["name"]):
            by_same.setdefault(k.split("|", 1)[1], []).append(e)
    for r in live:
        for f in (r.get("measurement") or {}).get("facilities") or []:
            hits = by_same.get(_same(re.split(r"\s*\(", f)[0]))
            if hits and len(hits) == 1:
                add(hits[0], r)
    return sorted(out.values(), key=lambda e: (e["country"], e["name"]))


def validate_all(directory: Path | None = None, ledger: Path | None = None) -> list[str]:
    directory, ledger = directory or DIR, ledger or LEDGER
    import jsonschema
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errs, ids = [], {r["id"] for r in read_ledger(ledger)}
    for p in sorted(directory.glob("AOAF*.yaml")) if directory.exists() else []:
        f = yaml.safe_load(p.read_text(encoding="utf-8"))
        for e in jsonschema.Draft202012Validator(schema).iter_errors(f):
            errs.append(f"{p.name}: {e.message}")
        if f.get("id") != p.stem:
            errs.append(f"{p.name}: id does not match file name")
        if f.get("id") not in ids:
            errs.append(f"{p.name}: id not in the facility ledger")
    return errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--body-file", required=True)
    ap.add_argument("--issue", type=int, default=0)
    ap.add_argument("--author", default="unknown")
    ap.add_argument("--out", default="facility-result.json")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    d = extract(Path(a.body_file).read_text(encoding="utf-8"))
    if d is None:
        result = {"ok": False, "errors": ["no facility file"], "message": "No facility registration was found. Use the form at Facilities > Register a facility on the Atlas website."}
    else:
        existing = existing_for(d)
        orcid = ((d.get("registrant") or {}).get("orcid") or "").strip()
        names = [] if a.offline else (intake.orcid_names(orcid) if intake.orcid_ok(orcid) else [])
        rec, errors = build(d, a.issue, a.author, names, dt.date.today())
        if errors:
            result = {"ok": False, "errors": errors, "message": "Please revise the following and edit this issue with the updated file:\n\n" + "\n".join(f"- {e}" for e in errors)}
        else:
            if existing:
                fid = existing
                old = yaml.safe_load((DIR / f"{fid}.yaml").read_text(encoding="utf-8"))
                rec["registration"] = old["registration"]
                rec["status"] = old.get("status", "registered")
                rec["last_updated"] = dt.date.today().isoformat()
            else:
                fid = mint(f"issue #{a.issue} {rec['name']}")
            rec["id"] = fid
            rec["studies"] = link_studies(rec, lib.load_records())
            if not rec["studies"]:
                rec.pop("studies")
            DIR.mkdir(parents=True, exist_ok=True)
            (DIR / f"{fid}.yaml").write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True), encoding="utf-8")
            verb = "updated" if existing else "registered"
            result = {"ok": True, "id": fid, "created": not existing,
                      "message": f"Thank you. **{rec['name']}** is {verb} in the African Omics Atlas facility registry as **{fid}** "
                                 "and will appear in the Facilities directory within minutes. To update the entry later, submit the form again with the same facility name."}
    Path(a.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result["message"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
