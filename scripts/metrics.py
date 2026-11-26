"""Record how the Atlas is used, without tracking anyone.

Appends one dated row per measure to data/metrics.csv. Only aggregate counts are kept; no visitor,
address or device is ever recorded. Measures that need a token or a setting are skipped when it is
missing. Run monthly by the `metrics` workflow, or by hand:

    python scripts/metrics.py            # Terminal, from the repository folder

Measures
  deposits, depositors          deposits made through the form, distinct depositors (from the records)
  literature_mentions           Europe PMC articles whose text mentions "African Omics Atlas"
  repo_stars, repo_forks        public GitHub counts
  repo_views_14d, repo_visitors_14d, repo_clones_14d
                                GitHub traffic for the last 14 days (needs secret AOA_METRICS_TOKEN)
  release_downloads             downloads of files attached to GitHub releases
  zenodo_views, zenodo_downloads
                                unique views and downloads of the Zenodo releases (needs zenodo_record in atlas.config.json)
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

OUT = ROOT / "data" / "metrics.csv"
FIELDS = ["date", "metric", "value"]


def get_json(url: str, token: str | None = None):
    req = urllib.request.Request(url, headers={"User-Agent": "african-omics-atlas-metrics", "Accept": "application/json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except Exception as exc:  # a missing measure must not stop the others
        print(f"  skipped {url.split('?')[0]}: {exc}")
        return None


def internal() -> dict:
    recs = lib.load_records()
    dep = [r for r in recs if (r.get("provenance") or {}).get("source") in ("author_registration", "community_submission")]
    people = {c for r in dep for c in (r.get("provenance") or {}).get("curators", [])}
    return {"deposits": len(dep), "depositors": len(people)}


def external(cfg: dict) -> dict:
    out = {}
    q = urllib.parse.quote('"African Omics Atlas"')
    epmc = get_json(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}&format=json&pageSize=1&resultType=lite")
    if epmc and "hitCount" in epmc:
        out["literature_mentions"] = epmc["hitCount"]
    repo = (cfg.get("repository_url") or "").replace("https://github.com/", "").strip("/")
    gh = os.environ.get("GITHUB_TOKEN")
    if repo:
        info = get_json(f"https://api.github.com/repos/{repo}", gh)
        if info:
            out["repo_stars"], out["repo_forks"] = info.get("stargazers_count", 0), info.get("forks_count", 0)
        rel = get_json(f"https://api.github.com/repos/{repo}/releases?per_page=100", gh)
        if isinstance(rel, list):
            out["release_downloads"] = sum(a.get("download_count", 0) for r in rel for a in r.get("assets", []))
        admin = os.environ.get("AOA_METRICS_TOKEN")
        if admin:
            v = get_json(f"https://api.github.com/repos/{repo}/traffic/views", admin)
            if v:
                out["repo_views_14d"], out["repo_visitors_14d"] = v.get("count", 0), v.get("uniques", 0)
            c = get_json(f"https://api.github.com/repos/{repo}/traffic/clones", admin)
            if c:
                out["repo_clones_14d"] = c.get("count", 0)
    zid = str(cfg.get("zenodo_record") or "").strip()
    if zid:
        z = get_json(f"https://zenodo.org/api/records/{zid}")
        stats = (z or {}).get("stats") or {}
        if stats:
            out["zenodo_views"] = stats.get("unique_views", 0)
            out["zenodo_downloads"] = stats.get("unique_downloads", 0)
    return out


def latest(path: Path = OUT) -> dict:
    """Most recent value of each measure, with its date (used by the site build)."""
    if not path.exists():
        return {}
    out = {}
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out[row["metric"]] = {"value": float(row["value"]) if "." in row["value"] else int(row["value"]), "date": row["date"]}
    return out


def main(argv=None) -> int:
    cfg = lib.load_json(ROOT / "atlas.config.json")
    today = dt.date.today().isoformat()
    values = {**internal(), **(external(cfg) if "--offline" not in (argv or sys.argv[1:]) else {})}
    new = not OUT.exists()
    with open(OUT, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for k, v in values.items():
            w.writerow({"date": today, "metric": k, "value": v})
    print(f"Recorded {len(values)} measures for {today}: " + ", ".join(f"{k}={v}" for k, v in values.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
