#!/usr/bin/env python3
"""Build the website data and the downloadable release files from data/studies.

Outputs:
    site/data/atlas.json     records with derived indicators, for the website
    site/data/summary.json   counts and Omics Sovereignty Index by group
    dist/atlas-studies.csv   flat table, one row per study
    dist/atlas-studies.json  full records plus indicators

Run scripts/validate.py first; build.py refuses to run on invalid records.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402
import pages  # noqa: E402
import methods  # noqa: E402

SITE_DATA = lib.ROOT / "site" / "data"
DIST = lib.ROOT / "dist"


def attributed_countries(record: dict, africa: set[str]) -> list[str]:
    """African countries a study is counted under on the map and in country tables.

    Sample-origin countries in Africa come first. A study with no African sample
    origin (for example, African-led work on imported cell lines) is counted under
    the African primary-affiliation countries of its first, senior and
    corresponding authors.
    """
    so = record.get("sample_origin") or {}
    origin = [c for c in so.get("countries", []) if c in africa]
    if origin:
        return origin
    material = [c for c in (so.get("material_origin") or {}).get("countries", []) if c in africa]
    if material:
        return material
    a = record.get("authorship") or {}
    people = [a.get("first_author"), a.get("senior_author"), *(a.get("corresponding_authors") or [])]
    out = []
    for p in people:
        if p and p.get("countries") and p["countries"][0] in africa and p["countries"][0] not in out:
            out.append(p["countries"][0])
    return out


def flat_row(r: dict, ind: dict, countries: list[str]) -> dict:
    ids = r["identifiers"]
    a = r["authorship"]
    return {
        "id": r["id"],
        "status": r["status"],
        "year": r["year"],
        "title": lib.clean_title(r["title"]),
        "journal": lib.display_journal(r.get("journal", "")),
        "doi": ids.get("doi", ""),
        "pmid": ids.get("pmid", ""),
        "omics_types": ";".join(r["omics_types"]),
        "platforms": ";".join(r["platforms"]),
        "organism_group": r["organism_group"],
        "topic": r.get("topic", ""),
        "sample_size": (r.get("sample_size") or {}).get("total") or "",
        "atlas_countries": ";".join(countries),
        "sample_origin_countries": ";".join(r["sample_origin"].get("countries", [])),
        "first_author_country": ";".join(a["first_author"].get("countries", [])[:1]),
        "senior_author_country": ";".join(a["senior_author"].get("countries", [])[:1]),
        "measurement_countries": ";".join(r["measurement"].get("countries", [])),
        "data_status": r["data"]["status"],
        "repositories": ";".join(d["repository"] for d in r["data"].get("deposits") or []),
        "funding_countries": ";".join(r["funding"].get("countries", [])),
        "funders": ";".join(r["funding"].get("funders") or []),
        "funding_evidence": r["funding"].get("evidence", ""),
        "ind_leadership": ind["leadership"],
        "ind_measurement": ind["measurement"],
        "ind_data_custody": ind["data_custody"],
        "ind_funding": ind["funding"],
        "ethics_approval_countries": ";".join(dict.fromkeys(a["country"] for a in (r.get("ethics") or {}).get("approvals") or [])),
        "ind_ethics": ind["ethics"],
        "consent": (r.get("ethics") or {}).get("consent", ""),
        "ind_benefit_sharing": ind["benefit_sharing"],
    }


def csv_safe(value):
    """Stop spreadsheet formula injection: cells must never start with = + - @ or a control character."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def git_dates() -> dict[str, str]:
    """Date each record file last changed, from git history (empty outside a git checkout)."""
    try:
        out = subprocess.check_output(["git", "log", "--format=@%cs", "--name-only", "--", "data/studies"],
                                      cwd=lib.ROOT, stderr=subprocess.DEVNULL, text=True)
    except Exception:
        return {}
    dates, current = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            current = line[1:]
        elif line.strip().endswith(".yaml"):
            rid = Path(line.strip()).stem
            dates.setdefault(rid, current)
    return dates


def write_api(site_records: list[dict], generated: str):
    """Machine-readable copies: one JSON file per AOA ID, an index, and assay rows as CSV."""
    api = lib.ROOT / "site" / "api"
    (api / "records").mkdir(parents=True, exist_ok=True)
    for old in (api / "records").glob("AOA*.json"):
        old.unlink()
    index = []
    for r in site_records:
        doc = {**r, "assays": [methods.annotate(a) for a in r.get("assays") or []]}
        (api / "records" / f"{r['id']}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        index.append({"id": r["id"], "status": r["status"], "title": r.get("title"), "year": r.get("year"),
                      "doi": (r.get("identifiers") or {}).get("doi"), "url": f"records/{r['id']}.json"})
    (api / "index.json").write_text(json.dumps({"generated": generated, "schema": f"urn:african-omics-atlas:schema:study:{lib.STUDY_SCHEMA_VERSION}",
                                                "count": len(index), "records": index}, ensure_ascii=False, indent=1), encoding="utf-8")
    fields = ["record_id", "assay", "omics_type", "platform", "instrument_vendor", "instrument_model", "instrument_cv",
              "separation", "ionization", "polarity", "mass_analyzer", "ion_mobility", "acquisition", "quantification",
              "n_samples", "software", "evidence"]
    DIST.mkdir(parents=True, exist_ok=True)
    with open(DIST / "atlas-assays.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in site_records:
            for i, a in enumerate(r.get("assays") or [], 1):
                ann = methods.annotate(a)
                j = lambda k: ";".join(x["value"] for x in ann.get(k, [])) if isinstance(ann.get(k), list) else ""  # noqa: E731
                w.writerow({k: csv_safe(v) for k, v in {
                    "record_id": r["id"], "assay": i, "omics_type": a.get("omics_type"), "platform": a.get("platform"),
                    "instrument_vendor": a.get("instrument_vendor", ""), "instrument_model": a.get("instrument_model", ""),
                    "instrument_cv": (ann.get("instrument_model") or {}).get("cv", "") if isinstance(ann.get("instrument_model"), dict) else "",
                    "separation": j("separation"), "ionization": j("ionization"), "polarity": j("polarity"),
                    "mass_analyzer": j("mass_analyzer"), "ion_mobility": j("ion_mobility"), "acquisition": j("acquisition"),
                    "quantification": j("quantification"), "n_samples": a.get("n_samples", ""),
                    "software": ";".join(a.get("software") or []), "evidence": a.get("evidence")}.items()})
    import shutil
    shutil.copy(DIST / "atlas-assays.csv", SITE_DATA / "atlas-assays.csv")


def git_revision() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=lib.ROOT,
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return "uncommitted"


def absolutize_social(site: Path, base: str) -> None:
    """Link previews need absolute addresses: point og:image at the configured site address."""
    import re as _re
    if not base:
        return
    for p in sorted(site.glob("*.html")):
        t = p.read_text(encoding="utf-8")
        t2 = _re.sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{base}/brand/social-card.png">', t)
        if t2 != t:
            p.write_text(t2, encoding="utf-8")


def catalog_jsonld(config: dict, summary: dict) -> dict:
    """schema.org description of the Atlas as a whole, for Google Dataset Search and other indexes."""
    base = (config.get("site_url") or "").rstrip("/")
    name = config.get("name", "African Omics Atlas")
    founder = {"@type": "Person", "name": "Oluwaseun O. Ajayi", "identifier": "https://orcid.org/0000-0003-0040-7217",
               "sameAs": "https://orcid.org/0000-0003-0040-7217"}
    cite = config.get("cite") or {}
    t = summary["totals"]
    dataset = {
        "@type": "Dataset", "@id": f"{base}/#dataset" if base else "#dataset",
        "name": f"{name}: catalog of omics studies involving Africa",
        "description": (f"Curated catalog of {t['studies']} omics studies (proteomics, metabolomics, lipidomics, glycomics, genomics and related fields) "
                        f"involving {t['countries']} African countries, recording who leads, measures, holds and funds each study, "
                        "with ethics approval and benefit-sharing permits where stated. Each study has a permanent AOA identifier."),
        "creator": founder, "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
        "keywords": ["omics", "Africa", "proteomics", "metabolomics", "lipidomics", "glycomics", "genomics", "research equity", "data sovereignty"],
        "spatialCoverage": {"@type": "Place", "name": "Africa"},
        "dateModified": summary["generated"], "inLanguage": "en",
        "citation": cite.get("atlas", ""),
    }
    if base:
        dataset["url"] = f"{base}/"
        dataset["distribution"] = [
            {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{base}/data/atlas-studies.csv"},
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{base}/api/index.json"},
        ]
    if cite.get("version"):
        dataset["version"] = cite["version"]
    if cite.get("doi"):
        dataset["identifier"] = f"https://doi.org/{cite['doi']}"
    catalog = {"@type": "DataCatalog", "name": name, "creator": founder, "dataset": {"@id": dataset["@id"]},
               "license": dataset["license"], **({"url": f"{base}/"} if base else {})}
    dataset["includedInDataCatalog"] = {"@type": "DataCatalog", "name": name}
    return {"@context": "https://schema.org", "@graph": [catalog, dataset]}


def write_catalog_jsonld(site: Path, config: dict, summary: dict) -> None:
    import re as _re
    p = site / "index.html"
    t = p.read_text(encoding="utf-8")
    ld = json.dumps(catalog_jsonld(config, summary), ensure_ascii=False).replace("</", "<\\/")
    t2 = _re.sub(r'<script type="application/ld\+json" id="catalog-ld">.*?</script>',
                 lambda m: f'<script type="application/ld+json" id="catalog-ld">{ld}</script>', t, flags=_re.S)
    if t2 != t:
        p.write_text(t2, encoding="utf-8")


def prerender_index(site: Path, summary: dict, records: list) -> None:
    """Write the headline figures and the latest studies into index.html itself, so they are in the page
    that search engines and readers without JavaScript receive; app.js redraws both when it runs."""
    import html as _h
    import re as _re
    p = site / "index.html"
    t = p.read_text(encoding="utf-8")
    tot = summary["totals"]
    lead = summary["groups"].get("all", {}).get("all", {}).get("dimensions", {}).get("leadership", {})
    share = f"{round(100 * (lead.get('counts') or {}).get('african_led', 0) / lead['assessed'])}%" if lead.get("assessed") else "n/a"
    tiles = [(tot["studies"], "studies in the Atlas"),
             (tot["countries"], f"of the {tot['countries_searched']} African countries and territories represented"
              if tot.get("countries_searched") else "African countries represented"),
             (tot["verified"], "records verified against the relevant article sections"),
             (share, "African-led (first and last author)")]
    stats = "".join(f'<div class="stat"><div class="value">{_h.escape(str(v))}</div><div class="label">{_h.escape(l)}</div></div>'
                    for v, l in tiles)
    latest = sorted(records, key=lambda r: r["id"], reverse=True)[:5]
    recent = "".join(
        f'<li><a href="s/{r["id"]}.html">{_h.escape(lib.clean_title(r.get("title") or ""))}</a>'
        f'<span class="meta">{_h.escape(" ".join(str(x) for x in (lib.display_journal(r.get("journal") or ""), r.get("year") or "") if x))}</span></li>'
        for r in latest)
    t2 = _re.sub(r'(<div class="stats" id="stats" aria-live="polite">).*?(</div>\s*</section>)',
                 lambda m: m.group(1) + stats + m.group(2), t, count=1, flags=_re.S)
    t2 = _re.sub(r'(<ul class="recent" id="recent-list">).*?(</ul>)', lambda m: m.group(1) + recent + m.group(2), t2, count=1, flags=_re.S)
    if t2 != t:
        p.write_text(t2, encoding="utf-8")


def fill_contact(site: Path, email: str) -> None:
    """Put the contact address into every page's footer link, so it shows without JavaScript too."""
    import html as _h
    import re as _re
    if not email:
        return
    href = "mailto:" + _h.escape(email, quote=True)
    pat = _re.compile(r'<a data-contact href="[^"]*">[^<]*</a>')
    new = f'<a data-contact href="{href}">{_h.escape(email)}</a>'
    for p in site.rglob("*.html"):
        t = p.read_text(encoding="utf-8")
        if "data-contact" not in t:
            continue
        t2 = pat.sub(new, t)
        if t2 != t:
            p.write_text(t2, encoding="utf-8")


DOC_PAGES = ["accuracy", "translation", "governance", "contributor-terms", "privacy", "curation-guide", "deposit-guide", "ownership-and-continuity", "critique", "sustainability", "security", "research-use"]


def write_doc_pages(out: Path, name: str, repo: str = "") -> None:
    """Render the reader-facing guides as plain HTML pages in the site's style, in English and, where a
    translation exists in docs/fr/, in French (<slug>.fr.html). i18n.js sends readers to their language's page."""
    import html as _html
    import re as _re
    import textwrap as _tw
    import markdown
    for slug in DOC_PAGES:
        src = lib.ROOT / "docs" / f"{slug}.md"
        if not src.exists():
            continue
        fr_src = lib.ROOT / "docs" / "fr" / f"{slug}.md"
        versions = [("en", src)] + ([("fr", fr_src)] if fr_src.exists() else [])
        for lang, path in versions:
            text = path.read_text(encoding="utf-8")
            body = markdown.markdown(text, extensions=["tables", "fenced_code"])

            def fix(m, lang=lang):  # other guides: their rendered page; other repository files: the file on GitHub
                target = m.group(1)
                stem = Path(target).stem
                if target.endswith(".md") and stem in DOC_PAGES:
                    fr_ok = (lib.ROOT / "docs" / "fr" / f"{stem}.md").exists()
                    return f'href="{stem}.fr.html"' if lang == "fr" and fr_ok else f'href="{stem}.html"'
                path_ = target.replace("../", "")
                if not path_.startswith("docs/") and Path(target).parent.name in ("", ".") and "/" not in target:
                    path_ = "docs/" + path_
                return f'href="{repo}/blob/main/{path_}"' if repo else m.group(0)
            body = _re.sub(r'href="((?!https?:|#|mailto:)[^"]+)"', fix, body)
            title = text.splitlines()[0].lstrip("# ").strip()
            first_para = next((ln.strip() for ln in text.splitlines()[1:] if ln.strip() and not ln.lstrip().startswith(("#", "|", "-", "*", ">", "<"))), title)
            desc = _tw.shorten(_re.sub(r"[*_`]|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", first_para), 200, placeholder="...")
            if lang == "fr":
                alt = f' data-en-version="{slug}.html"'
                note = (f'<p class="note">Traduction française. La <a href="{slug}.html" lang="en" '
                        f'onclick="try{{localStorage.setItem(\'aoa-lang\',\'en\')}}catch(e){{}}">version anglaise</a> fait foi en cas de divergence.</p>\n')
                links = f'<link rel="alternate" hreflang="en" href="{slug}.html">'
            else:
                alt = f' data-fr-version="{slug}.fr.html"' if len(versions) > 1 else ""
                note = ""
                links = f'<link rel="alternate" hreflang="fr" href="{slug}.fr.html">' if len(versions) > 1 else ""
            page = f"""<!DOCTYPE html>
<html lang="{lang}"{alt}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_html.escape(title)} · {_html.escape(name)}</title><meta name="description" content="{_html.escape(desc, quote=True)}">{links}<link rel="icon" href="../brand/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="../brand/favicon-180.png"><meta name="theme-color" content="#174a7c"><link rel="stylesheet" href="../styles.css"><script src="../i18n.js" defer></script><script src="../contact.js" defer></script></head>
<body><header class="site-header"><div class="wrap"><a class="brand" href="../index.html"><img src="../brand/aoa-mark-small.svg" alt="" width="26" height="26"> {_html.escape(name)}</a>
{pages.SUB_NAV}</div></header>
<main><div class="wrap narrow prose doc">{note}{body}</div></main>
{pages.SUB_FOOTER.format(name=_html.escape(name), extra="")}</body></html>
"""
            (out / (f"{slug}.html" if lang == "en" else f"{slug}.fr.html")).write_text(page, encoding="utf-8")


ASSETS = ("app.js", "about.js", "deposit.js", "facilities.js", "i18n.js", "contact.js", "styles.css")


def write_llms_txt(site: Path, config: dict, summary: dict) -> None:
    """A plain-text guide for AI assistants and search tools: what the Atlas is and where its data live
    (the llms.txt convention). Facts only; every number comes from this build."""
    b = (config.get("site_url") or "").rstrip("/")
    u = (lambda path: f"{b}/{path}") if b else (lambda path: path)
    t = summary.get("totals", {})
    lines = [
        f"# {config.get('name', 'African Omics Atlas')}",
        "",
        f"> Open, curated catalog of omics research involving Africa (proteomics, metabolomics, lipidomics, glycomics, "
        f"genomics, metagenomics and related fields). For each study it records who led it, where it was measured, "
        f"where the data are held and who funded it. {t.get('studies', 0)} studies "
        f"({t.get('verified', 0)} verified against the relevant article sections) as of {summary.get('generated', '')}.",
        "",
        "Each study has a permanent identifier of the form AOA000123 and a page at " + u("s/") + "<identifier>.html.",
        "Records are licensed CC BY 4.0. Cite the record and the original article.",
        "",
        "## Data",
        f"- [All records, JSON]({u('data/atlas-studies.json')})",
        f"- [All records, CSV]({u('data/atlas-studies.csv')})",
        f"- [API index]({u('api/index.json')}): one JSON file per record at api/records/<identifier>.json",
        f"- [Feed of newly added studies]({u('feeds/all.xml')})",
        "",
        "## Rules and method",
        f"- [Method, accuracy, reuse and citation]({u('about.html')})",
        f"- [Curation guide]({u('docs/curation-guide.html')}): scope and how each field is decided",
        f"- [Accuracy method]({u('docs/accuracy.html')})",
        f"- [Using the Atlas for research]({u('docs/research-use.html')})",
        "",
        "## Notes for automated readers",
        "- Each field carries an evidence level. Records with status 'indexed' may contain values extracted "
        "automatically and not yet checked; status 'verified' means each field was checked against the relevant article sections.",
        "- Withdrawn records keep their page with the reason; do not treat them as part of the catalog.",
    ]
    (site / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def stamp_assets(site: Path) -> None:
    """Add ?v=<content hash> to script and style links, so browsers load the new files after each release
    instead of an old cached copy that no longer matches the page."""
    import hashlib
    import re as _re
    ver = {a: hashlib.sha256((site / a).read_bytes()).hexdigest()[:10] for a in ASSETS if (site / a).exists()}
    pat = _re.compile(r'((?:src|href)=")((?:\.\./)?)(' + "|".join(_re.escape(a) for a in ver) + r')(?:\?v=[0-9a-f]*)?"')
    for page in site.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        new = pat.sub(lambda m: f'{m.group(1)}{m.group(2)}{m.group(3)}?v={ver[m.group(3)]}"', text)
        if new != text:
            page.write_text(new, encoding="utf-8")


# The homepage loads every record at once, so it gets a slim copy: the fields its filters, charts and
# catalog use. The record's remaining words go to search.json, which the page fetches only when someone
# first types a search. Full records stay in the study pages, the API and the downloads.
CATALOG_KEYS = ("id", "status", "title", "year", "journal", "omics_types", "platforms", "tags", "organism_group",
                "topic", "study_design", "sample_types", "facets", "indicators", "atlas_countries")


def catalog_record(r: dict, countries_meta: dict) -> dict:
    def person(p):
        return {k: p[k] for k in ("name", "institution", "countries") if p and p.get(k)} if p else None
    a = r.get("authorship") or {}
    m, d, f = r.get("measurement") or {}, r.get("data") or {}, r.get("funding") or {}
    out = {k: r[k] for k in CATALOG_KEYS if r.get(k) not in (None, [], {}, "")}
    out["title"] = lib.clean_title(r["title"])
    if out.get("journal"):
        out["journal"] = lib.display_journal(out["journal"])
    out["authorship"] = {"first_author": person(a.get("first_author")), "senior_author": person(a.get("senior_author")),
                         "corresponding_authors": [person(p) for p in a.get("corresponding_authors") or []]}
    out["organisms"] = [{"name": o["name"]} for o in r.get("organisms") or [] if o.get("name")]
    out["measurement"] = {"countries": m.get("countries") or [], "facilities": m.get("facilities") or []}
    out["data"] = {"status": d.get("status"),
                   "deposits": [{k: x[k] for k in ("repository", "name", "operator_country") if x.get(k)}
                                for x in d.get("deposits") or []]}
    out["funding"] = {"countries": f.get("countries") or []}
    out["organisations"] = [{k: o[k] for k in ("role", "name", "ror", "ror_name") if o.get(k)}
                            for o in r.get("organisations") or []]
    if r.get("completeness"):
        out["completeness"] = {"percent": r["completeness"].get("percent")}
    words: set[str] = set()

    def walk(v):
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif v is not None and not isinstance(v, bool):
            t = str(v)
            words.update(t.lower().split())
            if len(t) == 3 and t.isupper() and t in countries_meta:
                words.update(countries_meta[t]["name"].lower().split())
    walk({k: v for k, v in r.items() if k not in ("indicators", "completeness")})
    out["q"] = " ".join(sorted(words))
    return out


def main() -> int:
    validate = subprocess.run([sys.executable, str(lib.ROOT / "scripts" / "validate.py")],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
    if validate.returncode != 0:
        print(validate.stdout)
        print("Build stopped: fix the validation errors above first.")
        return 1

    africa = lib.african_iso3()
    countries_meta = {c["iso3"]: c for c in lib.load_countries()}
    repositories = lib.load_repositories()
    all_records = lib.load_records()
    records = [r for r in all_records
               if r["status"] in lib.COUNTED_STATUSES and "retracted" not in (r.get("tags") or [])]
    other_records = [r for r in all_records if r not in records]

    rows, site_records = [], []
    groups = defaultdict(list)
    modified = git_dates()
    from pipeline import ror
    ror_cache, ror_overrides = ror.load_cache(), ror.load_overrides()
    org_counts = defaultdict(lambda: defaultdict(set))  # role group -> ROR id -> study ids

    def enrich(r):
        r = dict(r)
        r.setdefault("provenance", {})
        if r["id"] in modified:
            r["provenance"] = {**r["provenance"], "last_modified": modified[r["id"]]}
        r["completeness"] = methods.completeness(r) if r.get("status") != "withdrawn" and not r.get("embargo") else None
        r["facets"] = methods.facets(r)
        r["organisations"] = ror.organisations(r, ror_cache, ror_overrides)
        return r

    for r in other_records:
        site_records.append({**enrich(r), "indicators": None, "atlas_countries": attributed_countries(r, africa)
                             if r.get("sample_origin") else []})
    for r in records:
        ind = lib.indicators(r, africa, repositories)
        countries = attributed_countries(r, africa)
        row = flat_row(r, ind, countries)
        row["completeness_percent"] = methods.completeness(r)["percent"]
        site = {**enrich(r), "indicators": ind, "atlas_countries": countries}
        orgs = site["organisations"]
        for role in ("first_author", "senior_author"):
            row[f"{role}_ror"] = next((o.get("ror", "") for o in orgs if o["role"] == role), "")
        row["facility_rors"] = ";".join(dict.fromkeys(o["ror"] for o in orgs if o["role"] == "facility" and o.get("ror")))
        row["funder_rors"] = ";".join(dict.fromkeys(o["ror"] for o in orgs if o["role"] == "funder" and o.get("ror")))
        for o in orgs:
            if o.get("ror"):
                grp = {"first_author": "leading", "senior_author": "leading", "corresponding_author": "leading"}.get(o["role"], o["role"])
                org_counts[grp][(o["ror"], o.get("ror_name") or o["name"], o.get("ror_country", ""))].add(r["id"])
        rows.append(row)
        site_records.append(site)
        groups[("all", "all")].append(ind)
        groups[("status", r["status"])].append(ind)
        # How the record arrived, so author-declared values can be compared with curated ones.
        tags = r.get("tags") or []
        src = "author-submitted" if "author-submitted" in tags else "auto-indexed" if "auto-indexed" in tags else "curated"
        groups[("source", src)].append(ind)
        groups[("year", str(r["year"]))].append(ind)
        groups[("organism_group", r["organism_group"])].append(ind)
        for o in r["omics_types"]:
            groups[("omics_type", o)].append(ind)
        regions = set()
        for c in countries:
            groups[("country", c)].append(ind)
            regions.add(countries_meta[c]["m49_subregion"])
        for reg in regions:
            groups[("region", reg)].append(ind)

    summary = {"generated": dt.date.today().isoformat(), "revision": git_revision(),
               "osi_min_assessed": lib.OSI_MIN_ASSESSED,
               "totals": {"studies": len(records),
                          "registered": sum(1 for r in all_records if r["status"] == "registered"),
                          "withdrawn": sum(1 for r in all_records if r["status"] == "withdrawn"),
                          "author_deposits": sum(1 for r in all_records if r["provenance"]["source"] in ("author_registration", "community_submission")),
                          "distinct_depositors": len({c for r in all_records if r["provenance"]["source"] in ("author_registration", "community_submission") for c in r["provenance"]["curators"]}),
                          "auto_indexed": sum(1 for r in all_records if "auto-indexed" in (r.get("tags") or [])),
                          "verified": sum(1 for r in records if r["status"] == "verified"),
                          "indexed": sum(1 for r in records if r["status"] == "indexed"),
                          "countries": len({c for row in rows for c in row["atlas_countries"].split(";") if c}),
                          "countries_searched": len(lib.african_iso3())},
               "groups": {},
               "organisations": {grp: [{"ror": k[0], "name": k[1], "country": k[2], "studies": len(v)}
                                       for k, v in sorted(d.items(), key=lambda kv: (-len(kv[1]), kv[0][1]))[:100]]
                                 for grp, d in sorted(org_counts.items())},
               "ror_linked": {"names": sum(1 for r in site_records for o in r.get("organisations") or []),
                              "linked": sum(1 for r in site_records for o in r.get("organisations") or [] if o.get("ror"))},
               "reach": __import__("metrics").latest(),
               "accuracy": json.loads((lib.ROOT / "data" / "accuracy.json").read_text(encoding="utf-8"))
               if (lib.ROOT / "data" / "accuracy.json").exists() else {}}
    for (kind, key), inds in sorted(groups.items()):
        summary["groups"].setdefault(kind, {})[key] = lib.osi(inds)

    SITE_DATA.mkdir(parents=True, exist_ok=True)
    DIST.mkdir(parents=True, exist_ok=True)
    with open(SITE_DATA / "atlas.json", "w", encoding="utf-8") as fh:
        catalog = [catalog_record(r, countries_meta) for r in site_records]
        search = {c["id"]: c.pop("q") for c in catalog}
        json.dump({"generated": summary["generated"], "records": catalog}, fh, ensure_ascii=False, separators=(",", ":"))
    with open(SITE_DATA / "search.json", "w", encoding="utf-8") as fh:
        json.dump(search, fh, ensure_ascii=False, separators=(",", ":"))
    with open(SITE_DATA / "summary.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(SITE_DATA / "countries.json", "w", encoding="utf-8") as fh:
        json.dump(lib.load_countries(), fh, ensure_ascii=False)
    with open(DIST / "atlas-studies.json", "w", encoding="utf-8") as fh:
        json.dump(site_records, fh, ensure_ascii=False, indent=1)
    if rows:
        with open(DIST / "atlas-studies.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows([{k: csv_safe(v) for k, v in row.items()} for row in rows])

    import shutil
    config_path = lib.ROOT / "atlas.config.json"
    config = lib.load_json(config_path) if config_path.exists() else {}
    cff = (lib.ROOT / "CITATION.cff").read_text(encoding="utf-8") if (lib.ROOT / "CITATION.cff").exists() else ""
    for field in ("version", "doi", "date-released"):
        m = re.search(rf'^{field}:\s*"?([^"\n]+)"?\s*$', cff, re.M)
        pages.RELEASE["year" if field == "date-released" else field] = (m.group(1).strip()[:4] if field == "date-released" else m.group(1).strip()) if m else ""
    config["cite"] = {"atlas": pages.atlas_citation(config.get("site_url", ""), config.get("name", "African Omics Atlas")),
                      "version": pages.RELEASE["version"], "doi": pages.RELEASE["doi"]}
    with open(SITE_DATA / "config.json", "w", encoding="utf-8") as fh:
        json.dump(config, fh, ensure_ascii=False)
    if rows:
        shutil.copy(DIST / "atlas-studies.csv", SITE_DATA / "atlas-studies.csv")
    shutil.copy(DIST / "atlas-studies.json", SITE_DATA / "atlas-studies.json")
    (lib.ROOT / "site" / "docs").mkdir(exist_ok=True)
    shutil.copy(lib.ROOT / "docs" / "curation-guide.md", lib.ROOT / "site" / "docs" / "curation-guide.md")
    absolutize_social(lib.ROOT / "site", (config.get("site_url") or "").rstrip("/"))
    # custom domain for GitHub Pages (Actions deployments read it from site/CNAME)
    host = re.sub(r"^https?://", "", (config.get("site_url") or "")).split("/")[0]
    cname_file = lib.ROOT / "site" / "CNAME"
    if host and not host.endswith("github.io"):
        cname_file.write_text(host + "\n", encoding="utf-8")
    elif cname_file.exists():
        cname_file.unlink()
    write_catalog_jsonld(lib.ROOT / "site", config, summary)
    prerender_index(lib.ROOT / "site", summary, records)
    # Facility registry: linked studies are recomputed at every build, so new studies attach themselves.
    import facilities as fac_mod
    facs = [f for f in fac_mod.load_all() if f.get("status") != "withdrawn"]
    for f in facs:
        f["studies"] = sorted(set(f.get("studies") or []) | set(fac_mod.link_studies(f, records)))
    seeded = fac_mod.from_studies(site_records, facs)
    with open(SITE_DATA / "facilities.json", "w", encoding="utf-8") as fh:
        json.dump({"generated": dt.date.today().isoformat(), "services": fac_mod.SERVICES, "groups": fac_mod.GROUPS, "terms": fac_mod.TERMS,
                   "facilities": facs + seeded}, fh, ensure_ascii=False)
    write_doc_pages(lib.ROOT / "site" / "docs", config.get("name", "African Omics Atlas"), (config.get("repository_url") or "").rstrip("/"))

    write_api(site_records, summary["generated"])
    for name in ("methods.json", "instruments.json", "software.json", "terms.json", "repositories.json"):
        shutil.copy(lib.VOCAB_DIR / name, SITE_DATA / f"vocab-{name}")
    names = {c["iso3"]: c["name"] for c in lib.load_countries()}
    import pycountry
    for c in pycountry.countries:
        names.setdefault(c.alpha_3, getattr(c, "common_name", None) or c.name)
    # World country list for the deposit form (people, facilities and funders can be anywhere).
    with open(SITE_DATA / "world.json", "w", encoding="utf-8") as fh:
        json.dump(sorted(({"iso3": k, "name": v} for k, v in names.items()), key=lambda x: x["name"]), fh, ensure_ascii=False)
    import report
    report.write_report(lib.ROOT / "site", site_records, summary, config, names)
    import profiles
    prof = profiles.write_profiles(lib.ROOT / "site", site_records, config.get("site_url", ""),
                                   config.get("name", "African Omics Atlas"), names)
    pages.write_pages(lib.ROOT / "site", site_records, config.get("site_url", ""),
                      config.get("name", "African Omics Atlas"), names, summary["generated"])
    write_llms_txt(lib.ROOT / "site", config, summary)
    pages.write_feeds(lib.ROOT / "site", site_records, config.get("site_url", ""),
                      config.get("name", "African Omics Atlas"), names, summary["generated"])

    fill_contact(lib.ROOT / "site", (config.get("contact_email") or "").strip())
    stamp_assets(lib.ROOT / "site")
    t = summary["totals"]
    print(f"Built {t['studies']} studies ({t['verified']} verified, {t['indexed']} indexed) "
          f"across {t['countries']} African countries; {prof['researchers']} researcher profiles, {prof['institutions']} institution pages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
