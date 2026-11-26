#!/usr/bin/env python3
"""Validate every record in data/studies against the schema, the controlled
vocabularies and the cross-field rules in docs/curation-guide.md.

Usage:
    python scripts/validate.py            # all records
    python scripts/validate.py FILE ...   # selected files

Exit code 0 when every record passes, 1 otherwise.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pycountry
from jsonschema import Draft202012Validator, FormatChecker

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402
import methods  # noqa: E402

VALID_ISO3 = {c.alpha_3 for c in pycountry.countries}


def iso3_fields(record: dict):
    """Yield (path, code) for every ISO3 code in a record."""
    for key in ("sample_origin", "measurement", "funding"):
        for code in record.get(key, {}).get("countries", []) or []:
            yield f"{key}.countries", code
    a = record.get("authorship", {})
    for role in ("first_author", "senior_author"):
        for code in (a.get(role) or {}).get("countries", []) or []:
            yield f"authorship.{role}.countries", code
    for i, person in enumerate(a.get("corresponding_authors") or []):
        for code in person.get("countries", []) or []:
            yield f"authorship.corresponding_authors[{i}].countries", code
    for i, dep in enumerate(record.get("data", {}).get("deposits") or []):
        if "operator_country" in dep:
            yield f"data.deposits[{i}].operator_country", dep["operator_country"]


def check_record(record: dict, path: Path, ctx: dict) -> list[str]:
    errors = []
    for err in ctx["validator"].iter_errors(record):
        loc = ".".join(str(p) for p in err.absolute_path) or "(record)"
        errors.append(f"schema: {loc}: {err.message}")
    if errors:
        return errors  # later checks assume a structurally valid record

    terms = ctx["terms"]
    rid = record["id"]
    status = record["status"]
    if path.stem != rid:
        errors.append(f"file name {path.name} does not match id {rid}")

    def vocab(field, value, allowed):
        if value not in allowed:
            errors.append(f"{field}: '{value}' is not in the controlled vocabulary")

    if "publication_type" in record:
        vocab("publication_type", record["publication_type"], terms["publication_type"])
    if "organism_group" in record:
        vocab("organism_group", record["organism_group"], terms["organism_groups"])
    if "data" in record:
        vocab("data.status", record["data"]["status"], terms["data_status"])
    if "study_design" in record:
        vocab("study_design", record["study_design"], terms["study_designs"])
    for v in record.get("omics_types", []):
        vocab("omics_types", v, terms["omics_types"])
    for v in record.get("platforms", []):
        vocab("platforms", v, terms["platforms"])
    for v in record.get("sample_types", []):
        vocab("sample_types", v, terms["sample_types"])

    for field, code in iso3_fields(record):
        if code not in VALID_ISO3:
            errors.append(f"{field}: '{code}' is not an ISO 3166-1 alpha-3 code")

    if "data" in record:
        deposits = record["data"].get("deposits") or []
        for i, dep in enumerate(deposits):
            if dep["repository"] not in ctx["repositories"] and "operator_country" not in dep:
                errors.append(
                    f"data.deposits[{i}]: repository '{dep['repository']}' is not in "
                    "schema/vocab/repositories.json, so operator_country is required"
                )
        if record["data"]["status"] in ("public_repository", "controlled_access") and not deposits:
            errors.append(f"data.status is {record['data']['status']} but no deposits are listed")
        if deposits and record["data"]["status"] not in ("public_repository", "controlled_access"):
            errors.append("deposits are listed but data.status is not public_repository or controlled_access")

    for dim in ("measurement", "funding"):
        block = record.get(dim)
        if not block:
            continue
        if block["evidence"] in ("not_reviewed", "not_stated") and block.get("countries"):
            errors.append(f"{dim}: countries are given but evidence is {block['evidence']}")
        if block["evidence"] == "inferred" and not block.get("note"):
            errors.append(f"{dim}: inferred evidence needs a note explaining the reasoning")

    if status == "verified":
        for dim in ("sample_origin", "authorship", "measurement", "data", "funding"):
            if record[dim]["evidence"] == "not_reviewed":
                errors.append(f"verified record has {dim}.evidence = not_reviewed")
        if record["data"]["status"] == "not_reviewed":
            errors.append("verified record has data.status = not_reviewed")
        if "last_reviewed" not in record["provenance"]:
            errors.append("verified record needs provenance.last_reviewed")
        if record["authorship"]["evidence"] == "structured_metadata":
            errors.append("verified record must have authorship checked against the article (evidence 'stated')")

    for field, other in (("study_design", "study_design_other"), ("sample_types", "sample_types_other")):
        val = record.get(field)
        has_other = val == "other" or (isinstance(val, list) and "other" in val)
        if has_other and not (record.get(other) or "").strip():
            errors.append(f"{field} is 'other', so {other} must describe it")
        if record.get(other) and not has_other:
            errors.append(f"{other} is set but {field} does not include 'other'")

    for i, assay in enumerate(record.get("assays") or []):
        errors.extend(methods.validate_assay(assay, i))
        if assay.get("omics_type") and assay["omics_type"] not in (record.get("omics_types") or []):
            errors.append(f"assays[{i}]: omics_type '{assay['omics_type']}' is not listed in omics_types")
        if assay.get("platform") and assay["platform"] not in (record.get("platforms") or []):
            errors.append(f"assays[{i}]: platform '{assay['platform']}' is not listed in platforms")
    if status == "verified" and not record.get("assays"):
        errors.append("verified record needs at least one assay (method details)")
    if status == "verified":
        for i, assay in enumerate(record.get("assays") or []):
            if assay.get("evidence") == "inferred":
                errors.append(f"assays[{i}]: verified records cannot keep text-mined (inferred) method details; confirm and set evidence 'stated'")

    emb = record.get("embargo")
    if emb:
        until = dt.date.fromisoformat(emb["until"])
        start = dt.date.fromisoformat(record["registration"]["submitted"])
        if (until - start).days > 3 * 366:
            errors.append("embargo: the maximum embargo is three years from registration (renewable on request)")
        if record.get("title") != "Embargoed record":
            errors.append("embargo: the public stub must have the title 'Embargoed record'")
        public_ok = {"id", "schema_version", "status", "title", "identifiers", "registration", "embargo", "provenance", "year"}
        extra = set(record) - public_ok
        if extra:
            errors.append(f"embargo: the public stub must not contain {sorted(extra)}")
        reg = record["registration"]
        if set(reg) - {"submitted"}:
            errors.append("embargo: the public stub's registration must hold only the submission date")

    if record.get("publication_type") == "dataset" and "accession" not in record["identifiers"]:
        errors.append("dataset records need identifiers.accession")

    if status != "withdrawn" and not emb and not lib.is_african_connected(record, ctx["africa"]):
        errors.append(
            "out of scope: no African sample origin and no African-affiliated first, "
            "senior or corresponding author (curation guide, section 1)"
        )

    today = dt.date.today()
    for key in ("created", "last_reviewed"):
        value = record["provenance"].get(key)
        if value and dt.date.fromisoformat(value) > today:
            errors.append(f"provenance.{key} is in the future")
    if record.get("year") and record["year"] > today.year:
        errors.append("year is in the future")
    return errors


def check_ledger(record_files: dict, ctx: dict) -> list[str]:
    """The ID ledger is append-only: unique, increasing, and every minted ID has a record file."""
    errors = []
    rows = lib.read_ledger()
    if not rows:
        return ["data/ids.csv is missing or empty"]
    prev = 0
    seen = set()
    for i, row in enumerate(rows, 2):
        rid = row.get("id", "")
        if not rid.startswith("AOA") or len(rid) != 9 or not rid[3:].isdigit():
            errors.append(f"line {i}: malformed id '{rid}'")
            continue
        n = int(rid[3:])
        if rid in seen:
            errors.append(f"line {i}: {rid} minted twice")
        if n <= prev:
            errors.append(f"line {i}: {rid} is not greater than the previous id (ledger must only grow)")
        if row.get("kind") not in lib.ID_KINDS:
            errors.append(f"line {i}: kind '{row.get('kind')}' must be one of {sorted(lib.ID_KINDS)}")
        seen.add(rid)
        prev = max(prev, n)
        if rid not in record_files:
            errors.append(f"{rid} is in the ledger but has no record file; withdraw it with a tombstone instead of deleting it")
    for rid in record_files:
        if rid not in seen:
            errors.append(f"{rid} has a record file but was never minted in data/ids.csv (use scripts/mint_id.py)")
    records = {p.stem: lib.load_record(p) for p in lib.record_paths()}
    for rid, rec in records.items():
        sup = (rec.get("withdrawal") or {}).get("superseded_by")
        if sup:
            if sup not in records:
                errors.append(f"{rid}: superseded_by {sup} does not exist")
            elif records[sup]["status"] == "withdrawn":
                errors.append(f"{rid}: superseded_by {sup} is itself withdrawn")
    return errors


def main(argv: list[str]) -> int:
    schema = lib.load_json(lib.SCHEMA_DIR / "study.schema.json")
    ctx = {
        "validator": Draft202012Validator(schema, format_checker=FormatChecker()),
        "terms": lib.load_terms(),
        "repositories": lib.load_repositories(),
        "africa": lib.african_iso3(),
    }
    paths = [Path(a) for a in argv] if argv else lib.record_paths()
    if not paths:
        print("No records found in data/studies.")
        return 0

    failures = 0
    seen_ids, seen_dois, seen_pmids = {}, {}, {}
    for path in paths:
        try:
            record = lib.load_record(path)
        except Exception as exc:  # YAML syntax errors
            print(f"FAIL {path.name}: cannot parse: {exc}")
            failures += 1
            continue
        errors = check_record(record, path, ctx)
        ids = record.get("identifiers", {}) if isinstance(record, dict) else {}
        for key, seen, label in ((record.get("id"), seen_ids, "id"),
                                 ((ids.get("doi") or "").lower() or None, seen_dois, "DOI"),
                                 (ids.get("pmid"), seen_pmids, "PMID")):
            if key:
                if key in seen:
                    errors.append(f"duplicate {label} {key} (also in {seen[key]})")
                seen[key] = path.name
        if errors:
            failures += 1
            print(f"FAIL {path.name}")
            for e in errors:
                print(f"     - {e}")
    if not argv:
        ledger_errors = check_ledger(seen_ids, ctx)
        if ledger_errors:
            failures += 1
            print("FAIL data/ids.csv")
            for e in ledger_errors:
                print(f"     - {e}")
        import facilities
        fac_errors = facilities.validate_all()
        if fac_errors:
            failures += 1
            print("FAIL data/facilities")
            for e in fac_errors:
                print(f"     - {e}")
    total = len(paths)
    print(f"\n{total - failures}/{total} records valid.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
