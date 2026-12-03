"""SQLite store for harvested candidates.

One row per study, whatever source found it. Every identifier a candidate carries (DOI, PMID,
PMCID, OpenAlex ID, dataset accession, and a normalised title+year fingerprint) is an alias
that points to the same row, so the same article found by OpenAlex, Europe PMC and PubMed is
merged instead of triaged three times.

The database (candidates/atlas_candidates.sqlite) is local working state and is not committed:
it can be rebuilt from the HTTP cache at any time. Decisions that matter are committed as
records (data/studies) and exclusions (candidates/excluded.csv).
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "candidates" / "atlas_candidates.sqlite"

JSON_COLS = ("first_author", "senior_author", "corresponding", "sources", "queries", "guesses", "flags", "enrichment")
SCALAR_COLS = ("doi", "pmid", "pmcid", "openalex", "accession", "title", "year", "journal", "pub_type",
               "author_count", "african_authors", "is_oa")
STATES = ("new", "auto_excluded", "sheet", "included", "excluded", "known")

SCHEMA = """
CREATE TABLE IF NOT EXISTS candidates (
  key TEXT PRIMARY KEY,
  doi TEXT, pmid TEXT, pmcid TEXT, openalex TEXT, accession TEXT,
  title TEXT, year INTEGER, journal TEXT, pub_type TEXT,
  first_author TEXT, senior_author TEXT, corresponding TEXT,
  author_count INTEGER, african_authors INTEGER, is_oa INTEGER,
  sources TEXT, queries TEXT, guesses TEXT, flags TEXT,
  enrichment TEXT, enriched_at TEXT,
  score REAL, state TEXT NOT NULL DEFAULT 'new', sheet TEXT, record_id TEXT, reason TEXT,
  first_seen TEXT, last_seen TEXT
);
CREATE TABLE IF NOT EXISTS aliases (alias TEXT PRIMARY KEY, key TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs (
  source TEXT, query TEXT, slice TEXT, completed TEXT, n INTEGER,
  PRIMARY KEY (source, query, slice)
);
CREATE INDEX IF NOT EXISTS idx_state ON candidates(state);
CREATE INDEX IF NOT EXISTS idx_score ON candidates(score);
"""


def norm_title(title: str) -> str:
    t = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def aliases_of(c: dict) -> list[str]:
    out = []
    if c.get("doi"):
        out.append("doi:" + c["doi"].lower().strip())
    if c.get("pmid"):
        out.append("pmid:" + str(c["pmid"]))
    if c.get("pmcid"):
        out.append("pmcid:" + c["pmcid"].upper())
    if c.get("openalex"):
        out.append("oa:" + c["openalex"])
    if c.get("accession"):
        out.append("acc:" + c["accession"].upper())
    nt = norm_title(c.get("title", ""))
    if len(nt) >= 30 and c.get("year"):
        out.append("t:" + hashlib.sha1(nt.encode()).hexdigest()[:16] + ":" + str(c["year"]))
    return out


class Store:
    def __init__(self, path: Path = DB_PATH):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        # Several pipeline steps may run at once (harvest, link, enrich). Wait up to five minutes for another
        # writer to finish instead of failing, and use write-ahead logging so readers never block writers.
        self.db = sqlite3.connect(path, timeout=300)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA busy_timeout=300000")
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.commit()
        self.db.close()

    # ------------------------------------------------------------ runs (resume)
    def run_done(self, source: str, query: str, slice_: str) -> bool:
        return self.db.execute("SELECT 1 FROM runs WHERE source=? AND query=? AND slice=?",
                               (source, query, slice_)).fetchone() is not None

    def mark_run(self, source: str, query: str, slice_: str, n: int):
        self.db.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?)",
                        (source, query, slice_, dt.datetime.now().isoformat(timespec="seconds"), n))
        self.db.commit()

    def forget_runs(self, source: str | None = None):
        if source:
            self.db.execute("DELETE FROM runs WHERE source=?", (source,))
        else:
            self.db.execute("DELETE FROM runs")
        self.db.commit()

    # ---------------------------------------------------------------- upsert
    def find(self, c: dict) -> str | None:
        for a in aliases_of(c):
            row = self.db.execute("SELECT key FROM aliases WHERE alias=?", (a,)).fetchone()
            if row:
                return row["key"]
        return None

    def upsert(self, c: dict, source: str, query: str) -> tuple[str, bool]:
        """Insert or merge a candidate. Returns (key, created)."""
        now = dt.date.today().isoformat()
        key = self.find(c)
        created = False
        if key is None:
            als = aliases_of(c)
            if not als:
                return "", False
            key = als[0]
            # OR IGNORE: if the row already exists (written by another run, or present without its alias), this
            # becomes an update of that row instead of a crash.
            cur = self.db.execute("INSERT OR IGNORE INTO candidates (key, state, first_seen, last_seen, sources, queries, flags) "
                                  "VALUES (?, 'new', ?, ?, '[]', '[]', '[]')", (key, now, now))
            created = cur.rowcount == 1
        row = dict(self.db.execute("SELECT * FROM candidates WHERE key=?", (key,)).fetchone())
        updates = {"last_seen": now}
        for col in SCALAR_COLS:
            val = c.get({"african_authors": "authors_with_african_affiliation", "pub_type": "openalex_type"}.get(col, col))
            if val is None and col == "pub_type":
                val = c.get("pub_type")
            if val not in (None, "") and row.get(col) in (None, ""):
                updates[col] = val
        # Structured authorship (OpenAlex) beats parsed strings; keep the first non-empty otherwise.
        for col, ckey in (("first_author", "first_author"), ("senior_author", "senior_author"),
                          ("corresponding", "corresponding_authors")):
            val = c.get(ckey)
            if val and (row.get(col) in (None, "", "null", "[]") or source == "openalex"):
                updates[col] = json.dumps(val, ensure_ascii=False)
        for col, val in (("sources", [source]), ("queries", [query]), ("flags", c.get("flags") or [])):
            merged = sorted(set(json.loads(row.get(col) or "[]")) | set(val))
            updates[col] = json.dumps(merged, ensure_ascii=False)
        g_old = json.loads(row.get("guesses") or "{}")
        g_new = c.get("guesses") or {}
        merged_g = dict(g_old)
        for k, v in g_new.items():
            if isinstance(v, list) and any(isinstance(x, dict) for x in v + (g_old.get(k) or [])):
                seen, out = set(), []
                for x in (g_old.get(k) or []) + v:  # e.g. mined assays: keep each distinct one once
                    sig = json.dumps(x, sort_keys=True)
                    if sig not in seen:
                        seen.add(sig)
                        out.append(x)
                merged_g[k] = out
            elif isinstance(v, list):
                merged_g[k] = sorted(set(g_old.get(k) or []) | set(v))
            elif v and not g_old.get(k):
                merged_g[k] = v
        updates["guesses"] = json.dumps(merged_g, ensure_ascii=False)
        sets = ", ".join(f"{k}=?" for k in updates)
        self.db.execute(f"UPDATE candidates SET {sets} WHERE key=?", (*updates.values(), key))
        for a in aliases_of({**row, **c}):
            self.db.execute("INSERT OR IGNORE INTO aliases VALUES (?, ?)", (a, key))
        return key, created

    # ------------------------------------------------------------- bookkeeping
    def seed_known(self, records: list[dict], excluded_csv: Path):
        """Register IDs of studies already in the Atlas or already excluded, so they never re-enter triage."""
        n = 0
        for r in records:
            ids = r.get("identifiers", {})
            c = {"doi": ids.get("doi"), "pmid": ids.get("pmid"), "openalex": ids.get("openalex"),
                 "accession": ids.get("accession"), "title": r.get("title"), "year": r.get("year")}
            key, _ = self.upsert(c, "atlas", "records")
            if key:
                self.db.execute("UPDATE candidates SET state='known', record_id=? WHERE key=?", (r["id"], key))
                n += 1
        if excluded_csv.exists():
            with open(excluded_csv, newline="", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    key, _ = self.upsert({"doi": row.get("doi"), "pmid": row.get("pmid"),
                                          "openalex": row.get("openalex"), "title": row.get("title"),
                                          "year": int(row["year"]) if (row.get("year") or "").isdigit() else None},
                                         "atlas", "excluded")
                    if key:
                        self.db.execute("UPDATE candidates SET state='excluded', reason=? WHERE key=?",
                                        (row.get("reason"), key))
                        n += 1
        self.db.commit()
        return n

    def set(self, key: str, **fields):
        for k in fields:
            if k in JSON_COLS and not isinstance(fields[k], str):
                fields[k] = json.dumps(fields[k], ensure_ascii=False)
        sets = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE candidates SET {sets} WHERE key=?", (*fields.values(), key))

    def rows(self, where: str = "1=1", params: tuple = (), order: str = "score DESC") -> list[dict]:
        out = []
        for row in self.db.execute(f"SELECT * FROM candidates WHERE {where} ORDER BY {order}", params):
            d = dict(row)
            for col in JSON_COLS:
                if d.get(col):
                    try:
                        d[col] = json.loads(d[col])
                    except (TypeError, ValueError):
                        pass
            out.append(d)
        return out

    def counts(self) -> dict:
        return {r["state"]: r["n"] for r in self.db.execute("SELECT state, COUNT(*) n FROM candidates GROUP BY state")}

    def commit(self):
        self.db.commit()
