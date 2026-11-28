"""Fill funders and funder countries from publisher funding metadata, via OpenAlex.

Publishers deposit funder names with Crossref; OpenAlex links them to funder records that carry a
country. For records whose funding is still "not_reviewed", this module records those funders with
evidence "structured_metadata". It never records "no funding": metadata that names no funder means
nothing was deposited, not that the work was unfunded, so those records stay "not_reviewed".

Funder countries are filled only when every listed funder has a known country, so a study is never
classed as African-funded because a foreign funder's country was missing. Otherwise the funders are
recorded without countries and the funding indicator reads "not stated" until a curator checks the
article's funding statement. Fifty DOIs are checked per request.
"""
from __future__ import annotations

import datetime as dt
import os

import atlas_lib as lib

WORKS = "https://api.openalex.org/works"
FUNDERS = "https://api.openalex.org/funders"
BATCH = 50
NOTE = ("Funders from the publisher's funding metadata (via OpenAlex), filled {date}. "
        "The article's funding statement has not yet been checked by a curator.")


def _doi(r: dict) -> str:
    return ((r.get("identifiers") or {}).get("doi") or "").lower().strip()


def _short(oa_id: str) -> str:
    return (oa_id or "").rstrip("/").rsplit("/", 1)[-1]


def _iso3(code: str) -> str:
    if not code:
        return ""
    if len(code) == 3:
        return code.upper()
    import pycountry
    c = pycountry.countries.get(alpha_2=code.upper())
    return c.alpha_3 if c else ""


def _params(extra: dict) -> dict:
    key = os.environ.get("OPENALEX_API_KEY")
    return {**extra, **({"api_key": key} if key else {})}


def fill(client, records: list[dict] | None = None, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    records = records if records is not None else lib.load_records()
    todo = {_doi(r): r for r in records if r.get("status") in ("indexed", "verified") and _doi(r)
            and (r.get("funding") or {}).get("evidence", "not_reviewed") == "not_reviewed"}
    dois = sorted(todo)
    work_funders: dict[str, list[dict]] = {}
    for i in range(0, len(dois), BATCH):
        chunk = dois[i:i + BATCH]
        data = client.get(WORKS, _params({"filter": "doi:" + "|".join(chunk), "select": "doi,funders",
                                          "per-page": BATCH})) or {}
        for w in data.get("results") or []:
            d = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            fs = [f for f in w.get("funders") or [] if f.get("id")]
            if d in todo and fs:
                work_funders[d] = fs
    # Look up each funder once for its country and ROR.
    ids = sorted({_short(f["id"]) for fs in work_funders.values() for f in fs})
    info: dict[str, dict] = {}
    for i in range(0, len(ids), BATCH):
        chunk = ids[i:i + BATCH]
        data = client.get(FUNDERS, _params({"filter": "ids.openalex:" + "|".join(chunk),
                                            "select": "id,display_name,country_code,ids", "per-page": BATCH})) or {}
        for f in data.get("results") or []:
            info[_short(f.get("id"))] = f
    filled, partial = [], []
    for d, fs in sorted(work_funders.items()):
        r = todo[d]
        names, countries, complete = [], [], True
        for f in fs:
            meta = info.get(_short(f["id"]), {})
            name = meta.get("display_name") or f.get("display_name")
            if name and name not in names:
                names.append(name)
            c = _iso3(meta.get("country_code") or "")
            if not c:
                complete = False
            elif c not in countries:
                countries.append(c)
        if not names:
            continue
        r["funding"] = {"countries": sorted(countries) if complete else [], "funders": names,
                        "evidence": "structured_metadata",
                        "note": NOTE.format(date=today.isoformat())
                        + ("" if complete else " At least one funder has no country on record, so no funder countries are given.")}
        r.setdefault("provenance", {})["last_modified"] = today.isoformat()
        lib.dump_record(r, lib.STUDIES_DIR / f"{r['id']}.yaml")
        (filled if complete else partial).append(r["id"])
    return {"checked": len(dois), "filled": filled, "names_only": partial}
