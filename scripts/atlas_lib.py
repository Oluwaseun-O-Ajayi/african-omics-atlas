"""Shared helpers for the African Omics Atlas: loading vocabularies and records,
and deriving the four ownership indicators and the Omics Sovereignty Index.

Every indicator is computed here and nowhere else, so the published numbers
always follow docs/curation-guide.md section 4.
"""
from __future__ import annotations

import re

import json
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"
STUDY_SCHEMA_VERSION = "1.3"  # current version of schema/study.schema.json; new and updated records use it
VOCAB_DIR = SCHEMA_DIR / "vocab"
STUDIES_DIR = ROOT / "data" / "studies"
CANDIDATES_DIR = ROOT / "candidates"

OSI_MIN_ASSESSED = 10


# ---------------------------------------------------------------- vocabularies

def load_json(path: Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_countries() -> list[dict]:
    return load_json(VOCAB_DIR / "countries.json")["countries"]


def african_iso3() -> set[str]:
    return {c["iso3"] for c in load_countries()}


def load_terms() -> dict:
    return load_json(VOCAB_DIR / "terms.json")


def load_repositories() -> dict[str, dict]:
    return {r["key"]: r for r in load_json(VOCAB_DIR / "repositories.json")["repositories"]}


# --------------------------------------------------------------------- records

def record_paths() -> list[Path]:
    return sorted(STUDIES_DIR.glob("AOA*.yaml"))


def load_record(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_records() -> list[dict]:
    return [load_record(p) for p in record_paths()]


LEDGER = ROOT / "data" / "ids.csv"
LEDGER_FIELDS = ["id", "minted", "kind", "note"]
ID_KINDS = {"record", "registration"}
COUNTED_STATUSES = {"indexed", "verified"}


def read_ledger(path: Path | None = None) -> list[dict]:
    import csv
    path = path or LEDGER
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def next_id(existing_ids: set[str] | None = None, ledger_path: Path | None = None) -> str:
    """Next free identifier. The ledger is authoritative; existing_ids is a safety net."""
    numbers = [int(r["id"][3:]) for r in read_ledger(ledger_path)]
    numbers += [int(i[3:]) for i in (existing_ids or set()) if i.startswith("AOA")]
    return f"AOA{(max(numbers) + 1) if numbers else 1:06d}"


def mint_id(kind: str, note: str = "", ledger_path: Path | None = None) -> str:
    """Append a new identifier to the ledger and return it. IDs are never reused or renumbered."""
    import csv
    import datetime as _dt
    if kind not in ID_KINDS:
        raise ValueError(f"kind must be one of {sorted(ID_KINDS)}")
    path = ledger_path or LEDGER
    new = next_id(ledger_path=path)
    exists = path.exists()
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=LEDGER_FIELDS)
        if not exists:
            w.writeheader()
        w.writerow({"id": new, "minted": _dt.date.today().isoformat(), "kind": kind, "note": note[:120]})
    return new


def clean_title(title: str) -> str:
    """Drop inline markup that publishers put in titles (<i>Species</i>, CO<sub>2</sub>) and decode entities."""
    import html
    import re as _re
    t = _re.sub(r"</?(?:i|em|b|strong|sup|sub|scp|span|u|sc|mml:[a-z]+)\b[^>]*>", "", title or "", flags=_re.I)
    return _re.sub(r"\s+", " ", html.unescape(t)).strip()


SMALL_WORDS = {"a", "an", "and", "as", "at", "by", "de", "des", "du", "et", "for", "in", "la", "le", "of", "on", "or", "the", "to", "und", "with"}


def display_journal(name: str) -> str:
    """Journal name as readers expect it: 'Scientific reports' -> 'Scientific Reports'; drops NLM subtitles after ' : '.
    Names that already carry capitals after the first letter (PLoS ONE, eLife, Journal of Proteome Research) are kept."""
    j = clean_title(name or "").split(" : ")[0].strip().rstrip(".")
    j = re.sub(r"\s*\([^()]*,[^()]*\)$", "", j)  # NLM place qualifier: "Molecules (Basel, Switzerland)"
    if not j:
        return j
    words = j.split(" ")
    brand_first = words[0].islower() and any(c.isupper() for c in j)  # npj Science of Food, eLife
    out = []
    for i, w in enumerate(words):
        if not w.islower() or (i == 0 and brand_first) or (i and w in SMALL_WORDS):
            out.append(w)  # keeps PLoS, ONE, eLife, and "of", "and" inside the name
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


def dump_record(record: dict, path: Path) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        yaml.safe_dump(record, fh, sort_keys=False, allow_unicode=True, width=100)


# ------------------------------------------------------------------ indicators

def _primary_is_african(person: dict | None, africa: set[str]) -> bool | None:
    if not person or not person.get("countries"):
        return None
    return person["countries"][0] in africa


def leadership(record: dict, africa: set[str]) -> str:
    a = record["authorship"]
    first = _primary_is_african(a.get("first_author"), africa)
    senior = _primary_is_african(a.get("senior_author"), africa)
    if first is None or senior is None:
        return "unknown"
    if first and senior:
        return "african_led"
    if first or senior:
        return "co_led"
    return "external"


def _share_category(countries: list[str], africa: set[str], yes: str, part: str, no: str) -> str:
    inside = sum(1 for c in countries if c in africa)
    if inside == len(countries):
        return yes
    if inside:
        return part
    return no


def measurement(record: dict, africa: set[str]) -> str:
    m = record["measurement"]
    if (record.get("platforms") or []) == ["computational"]:
        return "not_applicable"  # no new measurements: left out of this dimension
    if m["evidence"] == "not_reviewed":
        return "not_reviewed"
    if not m.get("countries"):
        return "unknown"
    return _share_category(m["countries"], africa, "in_africa", "partly", "abroad")


def data_custody(record: dict, africa: set[str], repositories: dict[str, dict]) -> str:
    d = record["data"]
    if d["evidence"] == "not_reviewed" or d["status"] == "not_reviewed":
        return "not_reviewed"
    deposits = d.get("deposits") or []
    if not deposits:
        return "not_deposited"
    countries = []
    for dep in deposits:
        repo = repositories.get(dep["repository"])
        countries.append(dep.get("operator_country") or (repo or {}).get("operator_country"))
    countries = [c for c in countries if c]
    if not countries:
        return "unknown"
    return _share_category(countries, africa, "in_africa", "partly", "abroad")


def funding(record: dict, africa: set[str]) -> str:
    f = record["funding"]
    if f["evidence"] == "not_reviewed":
        return "not_reviewed"
    if f["evidence"] == "not_stated":
        return "unknown"
    if not f.get("countries"):
        # The article states the work had no external funding: reported as such, left out of the funding share.
        return "none" if f["evidence"] == "stated" else "unknown"
    return _share_category(f["countries"], africa, "african", "mixed", "external")


DIMENSIONS = {
    "leadership": {"positive": "african_led", "partial": "co_led", "excluded": {"unknown"}},
    "measurement": {"positive": "in_africa", "partial": "partly", "excluded": {"unknown", "not_reviewed", "not_applicable"}},
    "data_custody": {"positive": "in_africa", "partial": "partly", "excluded": {"unknown", "not_reviewed"}},
    "funding": {"positive": "african", "partial": "mixed", "excluded": {"unknown", "not_reviewed", "none"}},
}


def ethics_oversight(record: dict) -> str:
    """Where the study's ethics approval was given, relative to where samples were collected.

    Descriptive only; not part of the Omics Sovereignty Index.
    """
    e = record.get("ethics")
    if not e:
        return "not_reviewed"
    if e.get("approval") in ("not_required", "not_stated"):
        return e["approval"]
    approved_in = {a.get("country") for a in e.get("approvals") or [] if a.get("country")}
    sampled_in = set((record.get("sample_origin") or {}).get("countries") or [])
    if not approved_in:
        return "not_stated"
    if not sampled_in:
        return "approved"
    return "in_sample_country" if approved_in & sampled_in else "outside_sample_country"


def benefit_sharing(record: dict) -> str:
    e = record.get("ethics")
    return (e or {}).get("benefit_sharing") or "not_reviewed"


def indicators(record: dict, africa: set[str], repositories: dict[str, dict]) -> dict:
    return {
        "leadership": leadership(record, africa),
        "measurement": measurement(record, africa),
        "data_custody": data_custody(record, africa, repositories),
        "funding": funding(record, africa),
        "ethics": ethics_oversight(record),
        "benefit_sharing": benefit_sharing(record),
    }


def osi(indicator_rows: list[dict]) -> dict:
    """Dimension scores and the Omics Sovereignty Index for a group of studies.

    Each dimension score is (positives + 0.5 * partials) / assessed. The OSI is
    the mean of the four scores, published only when every dimension has at
    least OSI_MIN_ASSESSED assessed studies.
    """
    out = {"n_studies": len(indicator_rows), "dimensions": {}}
    publishable = True
    scores = []
    for dim, rule in DIMENSIONS.items():
        counts = defaultdict(int)
        for row in indicator_rows:
            counts[row[dim]] += 1
        assessed = sum(v for k, v in counts.items() if k not in rule["excluded"])
        score = None
        if assessed:
            score = (counts[rule["positive"]] + 0.5 * counts[rule["partial"]]) / assessed
            scores.append(score)
        if assessed < OSI_MIN_ASSESSED:
            publishable = False
        out["dimensions"][dim] = {
            "assessed": assessed,
            "score": None if score is None else round(100 * score, 1),
            "counts": dict(sorted(counts.items())),
        }
    out["osi"] = round(100 * sum(scores) / 4, 1) if publishable and len(scores) == 4 else None
    out["osi_publishable"] = out["osi"] is not None
    return out


def is_african_connected(record: dict, africa: set[str]) -> bool:
    """Scope condition 3 in the curation guide."""
    so = record.get("sample_origin") or {}
    if any(c in africa for c in so.get("countries", [])):
        return True
    if any(c in africa for c in (so.get("material_origin") or {}).get("countries", [])):
        return True  # African species or material studied outside Africa
    a = record.get("authorship") or {}
    people = [a.get("first_author"), a.get("senior_author"), *(a.get("corresponding_authors") or [])]
    return any(_primary_is_african(p, africa) for p in people)
