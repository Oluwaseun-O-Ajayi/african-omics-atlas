#!/usr/bin/env python3
"""Mint, register and withdraw Atlas records. Every ID passes through data/ids.csv.

    python scripts/records.py register --title "..." --submitter "Ada Obi" --orcid 0000-0000-0000-0000 \
        --omics metabolomics --organism human --countries NGA --first-author "Ada Obi" --first-country NGA \
        --senior-author "Kunle Ade" --senior-country NGA --venue "Journal of Proteome Research"
    python scripts/records.py withdraw AOA000123 --reason duplicate --superseded-by AOA000045
    python scripts/records.py publish AOA000123 --doi 10.1234/abcd --year 2027

register  mints an ID for authors before or at publication (status 'registered').
publish   adds the DOI to a registered record and moves it to 'indexed' (fill the rest, then verify).
withdraw  turns a record into a tombstone. The ID keeps resolving and is never reused.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402


def cmd_register(a) -> int:
    today = dt.date.today().isoformat()
    rid = lib.mint_id("registration", note=a.title[:100])
    record = {
        "id": rid, "schema_version": lib.STUDY_SCHEMA_VERSION, "status": "registered", "title": a.title, "year": None,
        "identifiers": ({"preprint_doi": a.preprint_doi} if a.preprint_doi else {}),
        "omics_types": a.omics, "organism_group": a.organism,
        "sample_origin": {"countries": a.countries, "evidence": "stated" if a.countries else "not_reviewed",
                          "note": "As declared by the submitting author at registration."},
        "authorship": {
            "first_author": {"name": a.first_author, "countries": [a.first_country]},
            "senior_author": {"name": a.senior_author, "countries": [a.senior_country]},
            "evidence": "stated",
            "note": "As declared by the submitting author at registration; checked again at publication.",
        },
        "registration": {"submitter": a.submitter, "submitter_orcid": a.orcid, "submitted": today,
                         **({"planned_venue": a.venue} if a.venue else {}),
                         **({"expected_publication": a.expected} if a.expected else {})},
        "provenance": {"source": "author_registration", "created": today, "curators": [a.curator]},
    }
    lib.dump_record(record, lib.STUDIES_DIR / f"{rid}.yaml")
    print(f"Registered {rid}. Authors can now cite: 'Study metadata are registered in the African Omics Atlas under {rid}.'")
    return 0


def cmd_publish(a) -> int:
    path = lib.STUDIES_DIR / f"{a.id}.yaml"
    rec = lib.load_record(path)
    if rec["status"] != "registered":
        print(f"{a.id} is '{rec['status']}', not 'registered'.")
        return 1
    if a.year > dt.date.today().year:
        print(f"Year {a.year} is in the future; publish the record once the article is out.")
        return 1
    rec["identifiers"]["doi"] = a.doi
    rec["year"] = a.year
    rec["status"] = "indexed"
    rec["schema_version"] = lib.STUDY_SCHEMA_VERSION
    rec.setdefault("publication_type", "research_article")
    rec.setdefault("platforms", ["other"])
    rec.setdefault("measurement", {"countries": [], "evidence": "not_reviewed"})
    rec.setdefault("data", {"status": "not_reviewed", "evidence": "not_reviewed"})
    rec.setdefault("funding", {"countries": [], "evidence": "not_reviewed"})
    rec["provenance"]["note"] = (rec["provenance"].get("note", "") + f" Published as {a.doi}.").strip()
    lib.dump_record(rec, path)
    print(f"{a.id} is now indexed. Set platforms and review the article before verifying.")
    return 0


def cmd_withdraw(a) -> int:
    path = lib.STUDIES_DIR / f"{a.id}.yaml"
    rec = lib.load_record(path)
    rec["status"] = "withdrawn"
    rec["withdrawal"] = {"date": dt.date.today().isoformat(), "reason": a.reason,
                         **({"superseded_by": a.superseded_by} if a.superseded_by else {}),
                         **({"note": a.note} if a.note else {})}
    lib.dump_record(rec, path)
    print(f"{a.id} withdrawn ({a.reason}). Its page will show a tombstone"
          + (f" pointing to {a.superseded_by}." if a.superseded_by else "."))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("register")
    r.add_argument("--title", required=True)
    r.add_argument("--submitter", required=True)
    r.add_argument("--orcid", required=True)
    r.add_argument("--omics", nargs="+", required=True)
    r.add_argument("--organism", required=True)
    r.add_argument("--countries", nargs="*", default=[])
    r.add_argument("--first-author", required=True)
    r.add_argument("--first-country", required=True)
    r.add_argument("--senior-author", required=True)
    r.add_argument("--senior-country", required=True)
    r.add_argument("--venue")
    r.add_argument("--expected", help="YYYY or YYYY-MM")
    r.add_argument("--preprint-doi")
    r.add_argument("--curator", default="registration-desk")
    r.set_defaults(func=cmd_register)
    p = sub.add_parser("publish")
    p.add_argument("id")
    p.add_argument("--doi", required=True)
    p.add_argument("--year", type=int, required=True)
    p.set_defaults(func=cmd_publish)
    w = sub.add_parser("withdraw")
    w.add_argument("id")
    w.add_argument("--reason", required=True,
                   choices=["duplicate", "out_of_scope", "retracted", "registration_abandoned", "merged", "other"])
    w.add_argument("--superseded-by")
    w.add_argument("--note")
    w.set_defaults(func=cmd_withdraw)
    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
