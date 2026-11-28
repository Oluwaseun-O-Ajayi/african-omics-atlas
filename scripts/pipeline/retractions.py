"""Check indexed and verified records against OpenAlex's retraction flag.

A retracted article keeps its record and AOA identifier (identifiers are permanent), gains the tag
`retracted` and a dated note, and is left out of every count and indicator (see build.py).
Fifty DOIs are checked per request, so the whole catalog costs a few dozen requests.

For each newly retracted article, other live records with the same first or last author and at least two
shared title words are listed for a curator, who decides whether they report the same work. Nothing is
changed automatically, because a later paper by the same team may be sound.
"""
from __future__ import annotations

import datetime as dt
import os

import re

import atlas_lib as lib

API = "https://api.openalex.org/works"
BATCH = 50


def _doi(r: dict) -> str:
    return ((r.get("identifiers") or {}).get("doi") or "").lower().strip()


def check(client, records: list[dict] | None = None, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    records = records if records is not None else lib.load_records()
    live = [r for r in records if r.get("status") in ("indexed", "verified") and _doi(r)
            and "retracted" not in (r.get("tags") or [])]
    by_doi = {_doi(r): r for r in live}
    dois = sorted(by_doi)
    found = []
    key = os.environ.get("OPENALEX_API_KEY")
    for i in range(0, len(dois), BATCH):
        chunk = dois[i:i + BATCH]
        params = {"filter": "doi:" + "|".join(chunk), "select": "doi,is_retracted", "per-page": BATCH}
        if key:
            params["api_key"] = key
        data = client.get(API, params) or {}
        for w in data.get("results") or []:
            d = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            if w.get("is_retracted") and d in by_doi:
                r = by_doi[d]
                r["tags"] = sorted(set(r.get("tags") or []) | {"retracted"})
                prov = r.setdefault("provenance", {})
                note = f"Article flagged as retracted in OpenAlex on {today.isoformat()}; left out of counts and indicators."
                prov["note"] = (prov.get("note", "") + " " + note).strip()
                prov["last_modified"] = today.isoformat()
                lib.dump_record(r, lib.STUDIES_DIR / f"{r['id']}.yaml")
                found.append(r["id"])
    return {"checked": len(dois), "retracted": found, "review": related(records, found)}


STOP = {"of", "the", "and", "in", "a", "an", "from", "for", "to", "on", "with", "by", "study", "analysis", "based"}


def _authors(r: dict) -> set[str]:
    a = r.get("authorship") or {}
    names = [(a.get(k) or {}).get("name") for k in ("first_author", "senior_author")]
    return {n.split()[-1].lower() for n in names if n}


def _words(r: dict) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", (r.get("title") or "").lower()) if w not in STOP}


def related(records: list[dict], retracted_ids: list[str]) -> dict[str, list[str]]:
    out = {}
    for rid in retracted_ids:
        r = next(x for x in records if x["id"] == rid)
        hits = [x["id"] for x in records if x["id"] != rid and x.get("status") in ("indexed", "verified")
                and "retracted" not in (x.get("tags") or []) and _authors(x) & _authors(r)
                and len(_words(x) & _words(r)) >= 2]
        if hits:
            out[rid] = hits
    return out
