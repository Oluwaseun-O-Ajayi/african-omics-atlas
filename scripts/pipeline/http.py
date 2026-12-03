"""A polite HTTP client: on-disk cache, retries with backoff, and a per-host rate limit.

The cache makes every run resumable: re-running a harvest replays cached pages instantly
and only fetches what is new. Cache files live in .cache/ (never committed).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import time
from pathlib import Path
from urllib.parse import urlencode, urlparse

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get("AOA_CACHE_DIR", ROOT / ".cache" / "http"))
MIN_INTERVAL = {"api.openalex.org": 0.12, "www.ebi.ac.uk": 0.12, "eutils.ncbi.nlm.nih.gov": 0.35,
                "api.datacite.org": 0.25, "www.metabolomicsworkbench.org": 0.5,
                "api.ror.org": 0.2,
                "proteomecentral.proteomexchange.org": 0.5}


class HttpError(RuntimeError):
    pass


class BudgetExhausted(HttpError):
    """A service's daily allowance is spent; stop this source cleanly and resume on the next run."""


class Client:
    def __init__(self, cache: bool = True, max_age_days: float | None = None, timeout: float = 90, attempts: int = 7):
        import requests
        self.s = requests.Session()
        mailto = os.environ.get("OPENALEX_MAILTO") or os.environ.get("AOA_CONTACT_EMAIL") or ""
        self.s.headers["User-Agent"] = f"african-omics-atlas/0.2 (mailto:{mailto})" if mailto else "african-omics-atlas/0.2"
        self.cache = cache
        self.max_age = None if max_age_days is None else max_age_days * 86400
        self._last: dict[str, float] = {}
        self.stats = {"network": 0, "cache": 0}
        self.timeout, self.attempts = timeout, attempts

    def _key(self, url: str, params: dict | None) -> Path:
        clean = {k: v for k, v in (params or {}).items() if k not in ("api_key", "mailto", "email", "tool")}
        h = hashlib.sha256((url + "?" + urlencode(sorted(clean.items()), doseq=True)).encode()).hexdigest()
        return CACHE / urlparse(url).netloc / h[:2] / f"{h}.json.gz"

    def get(self, url: str, params: dict | None = None, kind: str = "json"):  # noqa: C901
        path = self._key(url, params)
        if self.cache and path.exists():
            if self.max_age is None or time.time() - path.stat().st_mtime < self.max_age:
                self.stats["cache"] += 1
                with gzip.open(path, "rt", encoding="utf-8") as fh:
                    payload = json.load(fh)
                return payload["body"]
        host = urlparse(url).netloc
        wait = MIN_INTERVAL.get(host, 0.2) - (time.time() - self._last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        last_err = None
        for attempt in range(self.attempts):
            try:
                resp = self.s.get(url, params=params, timeout=self.timeout)
            except Exception as exc:  # network hiccup
                last_err = exc
                time.sleep(min(60, 2 ** attempt))
                continue
            self._last[host] = time.time()
            if resp.status_code == 429:
                retry = resp.headers.get("Retry-After") or ""
                if "daily_budget" in resp.text or (retry.isdigit() and int(retry) > 300):
                    raise BudgetExhausted(f"{host}: daily request budget used up. Everything fetched so far is cached; "
                                          "run the same command again after midnight UTC to continue.")
            if resp.status_code in (429, 500, 502, 503, 504):
                retry = resp.headers.get("Retry-After")
                time.sleep(float(retry) if retry and retry.isdigit() else min(60, 2 ** attempt))
                last_err = HttpError(f"{resp.status_code} from {host}")
                continue
            if resp.status_code == 404:
                return None
            if resp.status_code >= 400:
                raise HttpError(f"{resp.status_code} from {url}: {resp.text[:200]}")
            if resp.status_code == 204 or not resp.content.strip():
                body = None  # some services answer an empty search with no body at all
            else:
                body = resp.json() if kind == "json" else resp.text
            self.stats["network"] += 1
            if self.cache:
                # A temporary name unique to this process, and a failed save is skipped: on Windows another
                # program reading the same cache file can block the rename, and the answer is already in hand.
                tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
                try:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
                        json.dump({"url": url, "fetched": time.time(), "body": body}, fh)
                    tmp.replace(path)
                except OSError:
                    try:
                        tmp.unlink()
                    except OSError:
                        pass
            return body
        raise HttpError(f"giving up on {url}: {last_err}")


def check_connectivity(hosts=("https://api.openalex.org/works?per-page=1",
                              "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=proteomics&format=json&pageSize=1",
                              "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi?retmode=json",
                              "https://api.datacite.org/dois?page[size]=1",
                              "https://www.metabolomicsworkbench.org/rest/study/study_id/ST000001/summary",
                              "https://proteomecentral.proteomexchange.org/api/proxi/v0.1/datasets?resultType=compact&pageSize=1",
                              "https://www.ebi.ac.uk/ena/portal/api/search?result=study&limit=1&format=json")) -> dict:
    import requests
    out = {}
    for url in hosts:
        try:
            r = requests.get(url, timeout=20)
            out[urlparse(url).netloc] = r.status_code
        except Exception as exc:
            out[urlparse(url).netloc] = f"unreachable ({type(exc).__name__})"
    return out
