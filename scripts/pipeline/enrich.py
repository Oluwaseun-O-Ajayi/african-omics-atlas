"""Pre-fill the hard fields from open-access full text (Europe PMC JATS XML).

For each candidate with a PMCID, this suggests:
  data      repository accessions found anywhere in the text, and a data-status guess
            from the data availability statement
  funding   funder names and countries from <funding-group> and the acknowledgements
  measured  countries named in Methods sentences about instruments, facilities or shipping

Every suggestion carries a short evidence snippet so the curator can confirm it in seconds.
Snippets stay in the local candidate store and the local triage sheets; they are never
committed or published, because article text belongs to its publisher.
"""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atlas_lib as lib  # noqa: E402
from pipeline import methods_mine as MM  # noqa: E402

FULLTEXT = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"

ACCESSION_PATTERNS = {
    "MetaboLights": r"\bMTBLS\d{1,6}\b",
    "PRIDE": r"\bPXD\d{6}\b",
    "MassIVE": r"\bMSV\d{9}\b",
    "Metabolomics Workbench": r"\bST\d{6}\b",
    "GlycoPOST": r"\bGPST\d{6}\b",
    "jPOST": r"\bJPST\d{6}\b",
    "iProX": r"\bIPX\d{7,10}\b",
    "PeptideAtlas": r"\bPASS\d{5}\b",
    "MetaboBank": r"\bMTBKS\d+\b",
    "Mendeley Data": r"\b10\.17632/[a-z0-9]+(?:\.\d+)?",
    "Zenodo": r"\b10\.5281/zenodo\.\d+",
    "Figshare": r"\b10\.6084/m9\.figshare\.\d+(?:\.v\d+)?",
    "Dryad": r"\b10\.5061/dryad\.[a-z0-9]+",
}
DATA_STATUS_RULES = [
    ("not_available", r"not (publicly )?available|cannot be shared|not be shared|restrictions apply"),
    ("on_request", r"(up)?on (reasonable )?request|from the corresponding author"),
    ("supplement_only", r"supplementary|supporting information|within the (article|paper|manuscript)"),
]
INSTRUMENT = re.compile(r"mass spectromet|orbitrap|q-?tof|qtrap|q exactive|exploris|timstof|synapt|triple quad|"
                        r"nmr|spectrometer|bruker|thermo|waters|agilent|sciex|shimadzu|lc-ms|gc-ms|maldi", re.I)
PLACE_CUE = re.compile(r"\b(at the|facility|core|platform|centre|center|laborator|institute|universit|"
                       r"shipped|sent to|transported to|analy[sz]ed (at|by|in)|performed (at|by|in)|service)\b", re.I)


def _text(el) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


def sections(root) -> dict[str, list[str]]:
    out = {"methods": [], "data": [], "funding": [], "ack": [], "all": []}
    for sec in root.iter("sec"):
        title = _text(sec.find("title")).lower()
        stype = (sec.get("sec-type") or "").lower()
        body = _text(sec)
        if "method" in title or "method" in stype or "experimental" in title or "material" in title:
            out["methods"].append(body)
        if "data availability" in title or "availability of data" in title or "data-availability" in stype \
                or "data access" in title or "accession" in title:
            out["data"].append(body)
    for fg in root.iter("funding-group"):
        out["funding"].append(_text(fg))
    for ack in root.iter("ack"):
        out["ack"].append(_text(ack))
    for notes in root.iter("notes"):
        t = _text(notes)
        if re.search(r"data availability|availability of data", t, re.I):
            out["data"].append(t)
        if re.search(r"\bfund", t, re.I):
            out["funding"].append(t)
    body = root.find(".//body")
    back = root.find(".//back")
    out["all"].append(_text(body) + " " + _text(back))
    return out


def snippet(text: str, start: int, end: int, width: int = 140) -> str:
    a, b = max(0, start - width), min(len(text), end + width)
    return ("…" if a else "") + text[a:b].strip() + ("…" if b < len(text) else "")


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.;])\s+(?=[A-Z])", text) if s.strip()]


def suggest_from_xml(xml: str, name_to_iso3: dict[str, str], funders: list[dict]) -> dict:
    root = ET.fromstring(xml)
    sec = sections(root)
    alltext = " ".join(sec["all"])
    out: dict = {"deposits": [], "data_status": None, "data_snippet": None,
                 "funders": [], "funding_countries": [], "funding_snippet": None,
                 "measured_countries": [], "measured_snippets": []}
    seen = set()
    for repo, pat in ACCESSION_PATTERNS.items():
        for m in re.finditer(pat, alltext, re.I):
            acc = m.group(0)
            if acc.upper() not in seen:
                seen.add(acc.upper())
                out["deposits"].append({"repository": repo, "accession": acc,
                                        "snippet": snippet(alltext, m.start(), m.end(), 80)})
    data_text = " ".join(sec["data"])
    if out["deposits"]:
        out["data_status"] = "public_repository"
    elif data_text:
        for status, pat in DATA_STATUS_RULES:
            if re.search(pat, data_text, re.I):
                out["data_status"] = status
                break
    if data_text:
        out["data_snippet"] = data_text[:300]
    # Hosts named in the data availability statement, so repositories the Atlas does not yet know are noticed.
    out["data_hosts"] = sorted({h.lower().removeprefix("www.") for h in re.findall(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})", data_text)})
    fund_text = " ".join(sec["funding"] + [a for a in sec["ack"] if re.search(r"fund|grant|support", a, re.I)])
    for f in funders:
        m = re.search(f["pattern"], fund_text, re.I)
        if m:
            out["funders"].append(f["name"])
            if f["country"] not in out["funding_countries"]:
                out["funding_countries"].append(f["country"])
    if fund_text:
        out["funding_snippet"] = fund_text[:300]
    out["assays"] = MM.mine(" ".join(sec["methods"]) or alltext)
    # Omics types and platforms named in Methods (or the whole text when there is no Methods section).
    # Abstracts often say "metabolomic profiling" without the instrument; Methods name it.
    method_text = " ".join(sec["methods"]) or alltext
    import harvest_openalex as oa
    out["omics_types"] = [k for k, pat in oa.OMICS_PATTERNS.items() if re.search(pat, method_text, re.I)]
    out["platforms"] = [k for k, pat in oa.PLATFORM_PATTERNS.items() if re.search(pat, method_text, re.I)]
    for s in sentences(" ".join(sec["methods"])):
        if INSTRUMENT.search(s) and PLACE_CUE.search(s):
            hits = []
            for name, code in name_to_iso3.items():
                if re.search(r"\b" + re.escape(name) + r"\b", s) and code not in hits:
                    hits.append(code)
            if hits:
                for h in hits:
                    if h not in out["measured_countries"]:
                        out["measured_countries"].append(h)
                if len(out["measured_snippets"]) < 3:
                    out["measured_snippets"].append(s[:300])
    return out


def enrich(store, client, ctx: dict, limit: int | None = None, refresh: bool = False, max_fails: int = 10,
           max_minutes: float | None = None) -> int:
    import time
    from pipeline.http import HttpError
    t0 = time.time()
    funders = lib.load_json(lib.VOCAB_DIR / "funders.json")["funders"]
    where = "pmcid IS NOT NULL AND state IN ('new','sheet')" + ("" if refresh else " AND enriched_at IS NULL")
    rows = store.rows(where, order="score DESC")
    n = fails = 0
    for row in rows[:limit] if limit else rows:
        if max_minutes and (time.time() - t0) / 60 >= max_minutes:
            print(f"  Time budget of {max_minutes:g} min reached after {n} full texts; the next run continues.", flush=True)
            break
        try:
            xml = client.get(FULLTEXT.format(pmcid=row["pmcid"]), kind="text")
        except HttpError as exc:  # not marked, so the next run tries it again
            fails += 1
            print(f"  {row['pmcid']}: {exc}", flush=True)
            if fails >= max_fails:
                print(f"  Europe PMC failed {fails} times in a row; stopping. Run enrich again later.", flush=True)
                break
            continue
        fails = 0
        if not xml:
            store.set(row["key"], enriched_at="no-fulltext")
            continue
        try:
            sug = suggest_from_xml(xml, ctx["name_to_iso3"], funders)
        except ET.ParseError:
            store.set(row["key"], enriched_at="parse-error")
            continue
        import datetime as dt
        g = row.get("guesses") or {}
        # Fill only what the title and abstract left empty, and say where it came from.
        for field in ("platforms", "omics_types"):
            if not g.get(field) and sug.get(field):
                g[field] = sug[field]
                g.setdefault("from_fulltext", []).append(field)
        store.set(row["key"], enrichment=json.dumps(sug, ensure_ascii=False), guesses=g,
                  enriched_at=dt.date.today().isoformat())
        n += 1
        if n % 10 == 0:
            store.commit()
        if n % 50 == 0:
            print(f"  {n} full texts read", flush=True)
    store.commit()
    return n
