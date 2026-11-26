"""Notice data sources the Atlas does not search yet.

Every enriched article contributes the web hosts named in its data availability statement. Hosts that
belong to no known repository, and that appear in at least `min_count` included or candidate studies,
are reported so a maintainer can decide whether to add them as a source or a repository. Nothing is
added automatically: a new source is verified by a person before the pipeline searches it.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

GENERIC = {"doi.org", "dx.doi.org", "github.com", "orcid.org", "creativecommons.org", "ncbi.nlm.nih.gov",
           "pubmed.ncbi.nlm.nih.gov", "europepmc.org", "scholar.google.com", "researchgate.net", "google.com"}


def known_hosts(repositories: list[dict]) -> set[str]:
    out = set(GENERIC)
    for r in repositories:
        host = urlparse((r.get("accession_url") or "").replace("{accession}", "x")).netloc.lower().removeprefix("www.")
        if host:
            out.add(host)
    return out


def report(store, repositories: list[dict], out_csv: Path, min_count: int = 2) -> list[tuple[str, int]]:
    known = known_hosts(repositories)
    counts: Counter = Counter()
    for c in store.rows("enrichment IS NOT NULL", order="key"):
        enr = c.get("enrichment") or {}
        if isinstance(enr, str):
            try:
                enr = json.loads(enr)
            except ValueError:
                continue
        for h in set(enr.get("data_hosts") or []):
            if not any(h == k or h.endswith("." + k) for k in known):
                counts[h] += 1
    rows = [(h, n) for h, n in counts.most_common() if n >= min_count]
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["host", "studies"])
        w.writerows(rows)
    return rows
