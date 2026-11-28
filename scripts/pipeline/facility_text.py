"""Name the measurement facility of indexed records from the Methods of the open full text.

Many articles say where samples were measured ("analysed at the Proteomics Core Facility, University of
Nairobi"). For live records that name no facility yet and have open full text in Europe PMC, this module
reads the Methods and records each named facility in `measurement.facilities`, with a note that the names
were taken from the text by machine. It never changes the measurement countries or any indicator, and it
never overwrites facilities a curator or depositor entered.

Progress is printed every 10 articles. Each record is saved as soon as it is read, so a run that is
stopped (Ctrl+C) or cut short keeps what it has done, and the next run continues with the rest.

A facility name is kept only when it sits in a sentence about measurement (an instrument or an analysis
verb), follows "at", "by" or "in" the facility, and contains a facility word (Facility, Core, Centre or
Center, Platform, Unit, Laboratory, Institute, Service).
"""
from __future__ import annotations

import datetime as dt
import re
import xml.etree.ElementTree as ET

import atlas_lib as lib
from pipeline import enrich as E
from pipeline.http import HttpError

UP = "A-ZÀ-ÖØ-Þ"
WORD = rf"[{UP}][\w'’\-]*"
LINK = r"(?:of|for|and|&|de|du|des|the|in|et|la|le)"
KEY = r"(?:Facility|Facilities|Core|Centre|Center|Platform|Unit|Laborator(?:y|ies)|Institute|Service|Network)"
NAME = rf"((?:{WORD}\s+(?:{LINK}\s+)*){{0,8}}{KEY}\b(?:\s+(?:{LINK}\s+)*{WORD}){{0,6}})"
ORG = rf"((?:{WORD}\s*(?:{LINK}\s+)*){{1,8}})"
FAC = re.compile(rf"\b(?:at|by|in|within)\s+(?:the\s+)?{NAME}(?:\s*\([{UP}][\w\-]{{1,9}}\))?(?:,\s*(?:the\s+)?{ORG})?")
ORG_WORD = re.compile(r"Universit|Institut|College|Council|Hospital|Research|School|Academy|Agency|Ministry", re.I)
# The sentence must be about producing omics data, not about ethics, statistics or sample handling.
MEASURE = re.compile(r"mass spectrom|\bMS\b|LC-?MS|GC-?MS|[UH]PLC|\bNMR\b|Orbitrap|Q-?TOF|MALDI|ICP|spectrometer|"
                     r"sequenc|proteom|metabolom|lipidom|glycom|transcriptom|genotyp|microarray|chromatograph", re.I)
# Names that are not places where samples are measured: ethics bodies, standards and guidelines, databases,
# computing and statistics units, people, and instrument or reagent companies named for their products.
BLOCK = re.compile(r"Committee|Ethic|Board|Standards?\b|Guide|Council|Information|Computing|Statistic|Engineer|"
                   r"Bio-Rad|Sigma|Merck|Thermo|Agilent|Waters|Bruker|Shimadzu|Illumina|Qiagen|Sciex|Care and Use|['’]s$", re.I)
GENERIC = {"central", "national", "regional", "research", "laboratory", "laboratories", "lab", "centre", "center", "unit",
           "university", "clinical", "institute", "institution", "analytical", "facility", "facilities", "core", "platform",
           "service", "services", "medical", "hospital", "science", "sciences", "technology", "teaching", "specialized",
           "of", "for", "and", "the", "in", "de", "du", "des", "et", "la", "le", "&"}
LEADING = re.compile(r"^(?:the\s+)?(?:our|this|a|an)\b", re.I)


def acceptable(name: str) -> bool:
    """A specific, named place where samples are measured."""
    words = name.replace(",", " ").split()
    if len(words) < 2 or LEADING.search(name) or BLOCK.search(name):
        return False
    if all(w.lower() in GENERIC for w in words):
        return False
    # A name cut off before its noun ("Laboratory for Genetic") is dropped rather than shown incomplete.
    last = re.sub(r"[^\w]", "", words[-1])
    return not (re.search(r"(?:ic|al|ary)$", last, re.I) and last.lower() not in GENERIC and not re.fullmatch(KEY, last))


NOTE = "Measurement facility names taken from the article's Methods by machine on {date}; not yet checked by a curator."


def extract(methods_text: str) -> list[str]:
    out: list[str] = []
    for s in E.sentences(methods_text):
        if not MEASURE.search(s):
            continue
        for m in FAC.finditer(s):
            name = re.sub(r"\s+", " ", m.group(1)).strip(" ,")
            org = re.sub(r"\s+", " ", m.group(2) or "").strip(" ,")
            if org and ORG_WORD.search(org) and org not in name:
                name = f"{name}, {org}"
            # Judged with its institution, so "Central Analytical Facility, Stellenbosch University" is kept
            # while a bare "Central Analytical Facility" is not.
            if not acceptable(name):
                continue
            if _same(name) not in {_same(o) for o in out}:
                out.append(name)
    return out[:4]


def _same(name: str) -> str:
    """Key under which spelling variants of one facility coincide (Center/Centre, Labs/Laboratories)."""
    k = re.sub(r"\bcenter\b", "centre", name.lower())
    k = re.sub(r"\blabs?\b", "laboratories", k)
    k = re.sub(r"\blaboratory\b", "laboratories", k)
    k = re.sub(r"\s+(?:of the|in)\s+.*$", "", re.sub(r",.*$", "", k))
    return re.sub(r"[^a-z]", "", k)


class _ReadOnly:
    """Read-only view of the candidate database, used only to look up PMCIDs. It takes no write lock,
    so it runs alongside a harvest or linking run."""
    def __init__(self, path):
        import sqlite3
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=60) if path.exists() else None


def read_only_store():
    from pipeline.store import DB_PATH
    s = _ReadOnly(DB_PATH)
    return s if s.db else None


def _pmcid(r: dict, store) -> str:
    pm = ((r.get("identifiers") or {}).get("pmcid") or "").upper()
    if pm or store is None:
        return pm
    doi = ((r.get("identifiers") or {}).get("doi") or "").lower()
    if not doi:
        return ""
    row = store.db.execute("SELECT pmcid FROM candidates WHERE lower(doi) = ? AND pmcid IS NOT NULL LIMIT 1", (doi,)).fetchone()
    return (row[0] or "").upper() if row else ""


def clear_machine_names(records: list[dict]) -> list[str]:
    """Remove facility names this module filled earlier, so they can be read again under the current rules.
    Names entered by a curator or depositor are never touched."""
    cleared = []
    for r in records:
        m = r.get("measurement") or {}
        note = m.get("note") or ""
        if "by machine" in note and m.get("facilities"):
            m["facilities"] = []
            m["note"] = re.sub(r"\s*Measurement facility names taken from the article's Methods by machine on [0-9-]+; "
                               r"not yet checked by a curator\.", "", note).strip()
            lib.dump_record(r, lib.STUDIES_DIR / f"{r['id']}.yaml")
            cleared.append(r["id"])
    return cleared


def fill(client, store=None, records: list[dict] | None = None, max_records: int = 300, today: dt.date | None = None,
         redo: bool = False) -> dict:
    today = today or dt.date.today()
    records = records if records is not None else lib.load_records()
    cleared = clear_machine_names(records) if redo else []
    todo = [r for r in records if r.get("status") in ("indexed", "verified")
            and not (r.get("measurement") or {}).get("facilities")]
    checked = fails = 0
    filled: list[str] = []
    for r in todo:
        pm = _pmcid(r, store)
        if not pm:
            continue
        if checked >= max_records:
            break
        checked += 1
        if checked % 10 == 0:
            print(f"  read {checked} articles; named a facility in {len(filled)} so far", flush=True)
        try:
            xml = client.get(E.FULLTEXT.format(pmcid=pm), kind="text")
        except HttpError:  # not marked: the record is tried again on the next run
            fails += 1
            if fails >= 10:
                break
            continue
        fails = 0
        if not xml:
            continue
        try:
            sec = E.sections(ET.fromstring(xml))
        except ET.ParseError:
            continue
        names = extract(" ".join(sec["methods"]))
        if not names:
            continue
        m = r.setdefault("measurement", {})
        m["facilities"] = names
        m["note"] = ((m.get("note") or "") + " " + NOTE.format(date=today.isoformat())).strip()
        r.setdefault("provenance", {})["last_modified"] = today.isoformat()
        lib.dump_record(r, lib.STUDIES_DIR / f"{r['id']}.yaml")
        filled.append(r["id"])
    return {"candidates": len(todo), "checked": checked, "filled": filled, "cleared": cleared}
