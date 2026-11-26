"""Link institution, facility and funder names to ROR, the Research Organization Registry.

Names in records are kept exactly as printed. This module resolves each distinct name to a ROR
identifier, so that "University of Ibadan", "Univ. Ibadan" and "UI, Ibadan" count as one
organisation. Only ROR's own single best match (`chosen: true` from its affiliation service) is
accepted; ROR advises against choosing matches by score, and an unmatched name is better than a
wrong one. Curators can correct any match in data/ror_overrides.csv.

Files:
    data/ror.json            cache: normalised name -> {"ror", "name", "country", "checked"} or no match
    data/ror_overrides.csv   curator decisions: name,ror  (ror "none" blocks a wrong match)

Run (Terminal or PowerShell, repository folder):
    python scripts/run_pipeline.py ror            # resolve names not yet looked up
    python scripts/run_pipeline.py ror --max 200  # at most 200 lookups this run
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE_FILE = ROOT / "data" / "ror.json"
OVERRIDES_FILE = ROOT / "data" / "ror_overrides.csv"
API = "https://api.ror.org/v2/organizations"
ROR_ID = re.compile(r"^https://ror\.org/0[a-z0-9]{6}\d{2}$")
RECHECK_DAYS = 365  # names with no match are tried again after a year; ROR grows

_GRANT_WORDS = re.compile(r"\([^)]*\)|\[[^\]]*\]|\b(grant|award|project|fellowship|contract|programme|program)\b.*$", re.I)
_GRANT_CODE = re.compile(r"\b(?=[A-Za-z0-9/-]*\d)[A-Za-z0-9]+[-/][A-Za-z0-9/-]{2,}\b"
                         r"|\b(?=\w*\d\w*\d)(?=\w*[A-Za-z])\w{6,}\b|\b(19|20)\d\d\b")


def normalise(name: str) -> str:
    """Key used to group spellings of the same name: case, accents, punctuation and spacing ignored."""
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def query_text(name: str, role: str) -> str:
    """Text sent to ROR. Funder strings often carry grant numbers and programme names; drop them."""
    s = (name or "").strip()
    if role == "funder":
        s = _GRANT_CODE.sub(" ", _GRANT_WORDS.sub(" ", s))
        s = s.split(";")[0]
        s = re.sub(r"\s+", " ", s).strip(" ,.-")
    return s[:300]


def load_cache(path: Path | None = None) -> dict:
    path = path or CACHE_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_cache(cache: dict, path: Path | None = None) -> None:
    path = path or CACHE_FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(sorted(cache.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_overrides(path: Path | None = None) -> dict[str, str]:
    path = path or OVERRIDES_FILE
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as fh:
        return {normalise(r["name"]): (r.get("ror") or "").strip() for r in csv.DictReader(fh) if r.get("name")}


def names_in(record: dict) -> list[tuple[str, str]]:
    """(role, name) pairs for every organisation named in a record."""
    out = []
    a = record.get("authorship") or {}
    for role, people in (("first_author", [a.get("first_author")]), ("senior_author", [a.get("senior_author")]),
                         ("corresponding_author", a.get("corresponding_authors") or [])):
        for p in people:
            if p and (p.get("institution") or "").strip():
                out.append((role, p["institution"].strip()))
    for f in (record.get("measurement") or {}).get("facilities") or []:
        if f.strip():
            out.append(("facility", f.strip()))
    for f in (record.get("funding") or {}).get("funders") or []:
        if f.strip():
            out.append(("funder", f.strip()))
    return out


def best_match(payload: dict | None) -> dict | None:
    """ROR's chosen match from an affiliation response, or None."""
    for item in (payload or {}).get("items") or []:
        if item.get("chosen"):
            org = item.get("organization") or {}
            rid = org.get("id", "")
            if not ROR_ID.match(rid):
                return None
            names = org.get("names") or []
            display = next((n["value"] for n in names if "ror_display" in (n.get("types") or [])), names[0]["value"] if names else "")
            loc = (org.get("locations") or [{}])[0].get("geonames_details") or {}
            return {"ror": rid, "name": display, "country": loc.get("country_code", "")}
    return None


def resolve(records: list[dict], client=None, max_lookups: int = 500, today: dt.date | None = None,
            cache_path: Path | None = None) -> dict:
    """Look up names not yet in the cache. Returns counts. Stops cleanly at max_lookups."""
    today = today or dt.date.today()
    cache = load_cache(cache_path)
    todo: dict[str, tuple[str, str]] = {}
    for r in records:
        for role, name in names_in(r):
            key = normalise(name)
            if not key:
                continue
            hit = cache.get(key)
            if hit and (hit.get("ror") or (today - dt.date.fromisoformat(hit["checked"])).days < RECHECK_DAYS):
                continue
            todo.setdefault(key, (role, name))
    if not todo:
        return {"looked_up": 0, "matched": 0, "pending": 0}
    if client is None:
        from pipeline.http import Client
        client = Client(max_age_days=30)
        if os.environ.get("ROR_CLIENT_ID"):
            client.s.headers["Client-Id"] = os.environ["ROR_CLIENT_ID"]
    looked = matched = 0
    try:
        for key, (role, name) in list(todo.items())[:max_lookups]:
            q = query_text(name, role)
            m = best_match(client.get(API, {"affiliation": q})) if q else None
            cache[key] = {**(m or {"ror": ""}), "checked": today.isoformat()}
            looked += 1
            matched += bool(m)
            if looked % 50 == 0:
                save_cache(cache, cache_path)
    finally:
        save_cache(cache, cache_path)
    return {"looked_up": looked, "matched": matched, "pending": max(0, len(todo) - looked)}


def organisations(record: dict, cache: dict, overrides: dict[str, str]) -> list[dict]:
    """Organisations named in a record, each with its ROR link when known."""
    out = []
    for role, name in names_in(record):
        key = normalise(name)
        o = {"role": role, "name": name}
        ov = overrides.get(key)
        if ov and ov.lower() != "none" and ROR_ID.match(ov):
            hit = next((v for v in cache.values() if v.get("ror") == ov), {})
            o.update(ror=ov, ror_name=hit.get("name", ""), ror_country=hit.get("country", ""), ror_source="curator")
        elif not ov:
            hit = cache.get(key) or {}
            if hit.get("ror"):
                o.update(ror=hit["ror"], ror_name=hit.get("name", ""), ror_country=hit.get("country", ""), ror_source="ror_affiliation")
        out.append(o)
    return out
