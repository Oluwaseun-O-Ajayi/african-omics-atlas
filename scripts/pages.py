"""Static, citable pages: one per AOA identifier, plus sitemap.xml and robots.txt.

Each page is plain HTML that works without JavaScript, carries schema.org JSON-LD so search
engines (including Google Dataset Search) can index it, and shows the exact sentence authors
can paste into a data availability statement. Withdrawn records keep their page as a tombstone.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

LABELS = {
    "leadership": {"african_led": "African-led", "co_led": "Co-led", "external": "Led from outside Africa", "unknown": "Unknown"},
    "measurement": {"in_africa": "Measured in Africa", "partly": "Partly measured in Africa", "abroad": "Measured outside Africa", "unknown": "Not stated in article", "not_reviewed": "Not yet reviewed", "not_applicable": "No new measurements (computational)"},
    "data_custody": {"in_africa": "Data held in Africa", "partly": "Data partly held in Africa", "abroad": "Data held outside Africa", "not_deposited": "Not deposited in a repository", "unknown": "Unknown", "not_reviewed": "Not yet reviewed"},
    "funding": {"african": "African-funded", "mixed": "Mixed African and external funding", "external": "Funded from outside Africa", "unknown": "Not stated in article", "not_reviewed": "Not yet reviewed"},
}
DIM_NAMES = {"leadership": "Leadership", "measurement": "Measurement", "data_custody": "Data custody", "funding": "Funding"}
ETHICS_TEXT = {"approved": "Approved", "not_required": "Not required", "not_stated": "Not stated in the article"}
ETHICS_OVERSIGHT = {"in_sample_country": "Approved in a country where samples were collected",
                    "outside_sample_country": "No approval from a country where samples were collected is recorded"}
CONSENT_TEXT = {"individual": "Individual informed consent", "community_and_individual": "Community or group consent in addition to individual consent",
                "waived": "Waived by the committee", "not_applicable": "No human participants", "not_stated": "Not stated in the article"}
BENEFIT_TEXT = {"permits_held": "Permits obtained", "no_permit_required": "No permit required", "not_applicable": "No non-human biological material collected",
                "not_stated": "Not stated in the article"}
PERMIT_TEXT = {"nagoya_ircc": "Internationally recognised certificate of compliance (Nagoya Protocol)", "national_abs_permit": "National access and benefit-sharing permit",
               "research_or_collection_permit": "Research or collection permit", "export_or_import_permit": "Export or import permit",
               "material_transfer_agreement": "Material transfer agreement", "other": "Other permit"}
STATUS_TEXT_EMBARGO = "Registered by its authors and under embargo. Details become public on the embargo date."
STATUS_TEXT = {
    "verified": "Verified against the full text by Atlas curators.",
    "indexed": "Indexed from bibliographic metadata; full-text verification pending.",
    "registered": "Registered by its authors before publication. Details are as declared and will be checked at publication.",
    "withdrawn": "This record has been withdrawn. The identifier is permanent and is never reused.",
}

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731


def record_url(base: str, rid: str) -> str:
    return f"{base.rstrip('/')}/s/{rid}.html" if base else f"s/{rid}.html"


FOUNDER = "Oluwaseun O. Ajayi"
RELEASE = {"version": "", "doi": ""}  # set by build.py from CITATION.cff


def release_text() -> str:
    parts = [f"release {RELEASE['version']}"] if RELEASE.get("version") else []
    if RELEASE.get("doi"):
        parts.append(f"doi:{RELEASE['doi']}")
    return ", ".join(parts)


def atlas_citation(base: str, name: str) -> str:
    """Credit for the Atlas as a whole, as defined in LICENSE-DATA.md."""
    rel = release_text()
    return f"{name} (founded by {FOUNDER}){', ' + rel if rel else ''}. {base}".strip()


def citation_text(r: dict, base: str, name: str) -> str:
    url = record_url(base, r["id"]) if base else ""
    rel = release_text()
    doi = (r.get("identifiers") or {}).get("doi")
    article = f" Original article: https://doi.org/{doi}." if doi else ""
    return (f"{name} (founded by {FOUNDER}). Record {r['id']}: {r['title']}."
            f"{' ' + rel[0].upper() + rel[1:] + '.' if rel else ''}{article} {url}").strip()


def availability_sentence(r: dict, name: str) -> str:
    if r["status"] == "registered":
        return f"Study metadata are registered in the {name} under accession {r['id']}."
    return f"Study metadata are available in the {name} under accession {r['id']}."


def jsonld(r: dict, base: str, name: str, countries: dict) -> dict:
    ids = r.get("identifiers", {})
    doc = {
        "@context": "https://schema.org", "@type": "Dataset",
        "name": f"{r['id']}: {r['title']}",
        "description": (f"{name} record for a {', '.join(r.get('omics_types') or ['omics'])} study"
                        + (f" on samples from {', '.join(countries.get(c, c) for c in r.get('sample_origin', {}).get('countries', []))}" if r.get("sample_origin", {}).get("countries") else "")
                        + ". Includes leadership, measurement location, data custody and funding."),
        "identifier": r["id"], "license": "https://creativecommons.org/licenses/by/4.0/",
        "keywords": list(dict.fromkeys((r.get("omics_types") or []) + (r.get("tags") or []) + ["Africa"])),
        "includedInDataCatalog": {"@type": "DataCatalog", "name": name},
        "isAccessibleForFree": True,
    }
    if base:
        doc["url"] = record_url(base, r["id"])
    if ids.get("doi"):
        doc["citation"] = f"https://doi.org/{ids['doi']}"
    sp = [countries.get(c, c) for c in (r.get("sample_origin") or {}).get("countries", [])]
    if sp:
        doc["spatialCoverage"] = [{"@type": "Place", "name": n} for n in sp]
    if r.get("year"):
        doc["temporalCoverage"] = str(r["year"])
    funders = [{"@type": "Organization", "name": o["name"], **({"identifier": o["ror"], "sameAs": o["ror"]} if o.get("ror") else {})}
               for o in r.get("organisations") or [] if o["role"] == "funder"]
    if funders:
        doc["funder"] = funders
    return doc


def ror_link(r: dict, role: str, name: str) -> str:
    """A link to the organisation's ROR record, when the name has been matched."""
    for o in r.get("organisations") or []:
        if o["role"] == role and o["name"] == name and o.get("ror"):
            return f' <a class="ror" href="{e(o["ror"])}" title="Research Organization Registry: {e(o.get("ror_name") or name)}">ROR</a>'
    return ""


def assays_html(r: dict) -> str:
    import sys as _s
    from pathlib import Path as _P
    _s.path.insert(0, str(_P(__file__).resolve().parent))
    import methods
    F = methods.vocab()["fields"]
    blocks = []
    for i, a in enumerate(r.get("assays") or [], 1):
        ann = methods.annotate(a)
        rows = []
        for k, spec in F.items():
            if k in ("label", "evidence") or k not in ann:
                continue
            v = ann[k]
            if isinstance(v, list) and v and isinstance(v[0], dict):
                txt = ", ".join(x["label"] + (f" [{x['cv']}]" if x.get("cv") else "") for x in v)
            elif isinstance(v, dict):
                txt = str(v["value"]) + (f" [{v['cv']}]" if v.get("cv") else "")
            elif isinstance(v, list):
                txt = ", ".join(map(str, v))
            else:
                txt = str(v)
            rows.append(f"<dt>{e(spec['question'])}</dt><dd>{e(txt)}</dd>")
        if a.get("note"):
            rows.append(f"<dt>Note</dt><dd>{e(a['note'])}</dd>")
        ev = {"stated": "stated in the article or by the authors", "inferred": "extracted automatically, not yet checked",
              "not_reviewed": "not yet reviewed"}.get(a.get("evidence"), a.get("evidence"))
        blocks.append(f'<h3 style="font-size:16px;margin:18px 0 4px">Assay {i}: {e(a.get("label") or (a["omics_type"] + ", " + a["platform"]))}</h3>'
                      f'<p class="note">Evidence: {e(ev)}. Bracketed codes are PSI-MS controlled vocabulary terms.</p><dl class="dl">{"".join(rows)}</dl>')
    c = r.get("completeness")
    comp = ""
    if c:
        miss = "".join(f"<li>{e(m)}</li>" for m in c["missing"])
        comp = (f'<p class="note">Reporting completeness: <strong>{c["percent"]}%</strong> ({c["filled"]} of {c["total"]} checklist items).</p>'
                + (f"<details><summary>Not yet reported</summary><ul>{miss}</ul></details>" if miss else ""))
    return (f'<h2 style="font-size:18px;margin-top:22px">Methods</h2>{comp}' + "".join(blocks)) if blocks or comp else ""


REL_NAMES = {"preprint": "Preprint", "protocol": "Protocol", "code": "Code or software", "dataset": "Dataset",
             "related_article": "Related article", "thesis": "Thesis", "website": "Website", "other": "Other"}


def link_for(identifier: str) -> str:
    x = identifier.strip()
    if x.lower().startswith(("https://", "http://")):
        return f'<a href="{e(x)}" rel="noopener">{e(x)}</a>'
    if x.startswith("10."):
        return f'<a href="https://doi.org/{e(x)}" rel="noopener">doi:{e(x)}</a>'
    return e(x)


def extra_html(r: dict) -> str:
    out = ""
    if r.get("additional_information"):
        paras = "".join(f"<p>{e(p)}</p>" for p in r["additional_information"].split("\n") if p.strip())
        out += f'<h2 style="font-size:18px;margin-top:22px">About the study</h2><div class="prose">{paras}</div>'
    if r.get("related"):
        items = "".join(f"<li>{e(REL_NAMES.get(x['relation'], x['relation']))}: {link_for(x['identifier'])}"
                        f"{(' (' + e(x['note']) + ')') if x.get('note') else ''}</li>" for x in r["related"])
        out += f'<h2 style="font-size:18px;margin-top:22px">Related outputs</h2><ul>{items}</ul>'
    return out


def page(r: dict, ind: dict | None, base: str, name: str, countries: dict) -> str:
    ids = r.get("identifiers", {})
    links = []
    if ids.get("doi"):
        links.append(f'<a href="https://doi.org/{e(ids["doi"])}">doi:{e(ids["doi"])}</a>')
    if ids.get("pmid"):
        links.append(f'<a href="https://pubmed.ncbi.nlm.nih.gov/{e(ids["pmid"])}/">PubMed {e(ids["pmid"])}</a>')
    if ids.get("accession"):
        links.append(f"Dataset {e(ids['accession'])}")
    cname = lambda c: countries.get(c, c)  # noqa: E731
    rows = []

    def row(k, v):
        if v:
            rows.append(f"<dt>{e(k)}</dt><dd>{v}</dd>")

    if r.get("embargo"):
        body = (f'<p>{e(STATUS_TEXT_EMBARGO)}</p><dl class="dl"><dt>Registered</dt><dd>{e(r["registration"]["submitted"])}</dd>'
                f'<dt>Embargo ends</dt><dd>{e(r["embargo"]["until"])}</dd></dl>'
                f'<p class="note">For a data availability statement:</p><pre>{e(availability_sentence(r, name))}</pre>')
    elif r["status"] == "withdrawn":
        w = r["withdrawal"]
        sup = w.get("superseded_by")
        body = (f'<p>{e(STATUS_TEXT["withdrawn"])} Reason: {e(w["reason"].replace("_", " "))}, {e(w["date"])}.</p>'
                + (f'<p>See <a href="{e(sup)}.html">{e(sup)}</a>.</p>' if sup else ""))
    else:
        if ind:
            own = "".join(f'<div class="own"><span class="k">{DIM_NAMES[k]}</span><span class="v">{e(LABELS[k].get(ind[k], ind[k]))}</span></div>'
                          for k in DIM_NAMES if k in ind)
        else:
            own = ""
        row("Omics", e(", ".join(o.capitalize() for o in r.get("omics_types") or [])) + (f"; {e(', '.join(r.get('platforms') or []))}" if r.get("platforms") else ""))
        row("Topic", e(r.get("topic")))
        row("Keywords", e(", ".join(r.get("keywords") or [])))
        so = r.get("sample_origin") or {}
        row("Sample origin", e(", ".join(cname(c) for c in so.get("countries", [])) or "Not stated"))
        mo = so.get("material_origin")
        if mo:
            row("Material of African origin", e(f'{mo["description"]} (from {", ".join(cname(c) for c in mo["countries"])})'))
        a = r.get("authorship") or {}
        for key, label in (("first_author", "First author"), ("senior_author", "Last author")):
            p = a.get(key)
            if p:
                row(label, e(p["name"]) + (f", {e(p.get('institution'))}{ror_link(r, key, p['institution'])}" if p.get("institution") else "")
                    + f" ({e(' / '.join(cname(c) for c in p.get('countries', [])) or 'country unknown')})")
        m = r.get("measurement")
        if m:
            row("Measured in", e(", ".join(cname(c) for c in m.get("countries", [])) or m["evidence"].replace("_", " ")))
            if m.get("facilities"):
                row("Facilities", "; ".join(e(x) + ror_link(r, "facility", x) for x in m["facilities"]))
        d = r.get("data")
        if d:
            deps = "; ".join(f"{x['repository']} {x['accession']}" for x in d.get("deposits") or [])
            row("Data", e(d["status"].replace("_", " ").capitalize()) + (f": {e(deps)}" if deps else ""))
        f = r.get("funding")
        if f:
            row("Funding", "; ".join(e(x) + ror_link(r, "funder", x) for x in f.get("funders") or [])
                or e(", ".join(cname(c) for c in f.get("countries", [])) or f["evidence"].replace("_", " ")))
        eth = r.get("ethics")
        if eth:
            appr = "; ".join(f"{a['body']} ({cname(a['country'])})" + (f", {a['reference']}" if a.get("reference") else "")
                             for a in eth.get("approvals") or [])
            row("Ethics approval", e(ETHICS_TEXT.get(eth["approval"], eth["approval"])) + (f": {e(appr)}" if appr else "")
                + (f'. {e(ETHICS_OVERSIGHT[ind["ethics"]])}' if ind and ind.get("ethics") in ETHICS_OVERSIGHT else ""))
            if eth.get("consent"):
                row("Consent", e(CONSENT_TEXT.get(eth["consent"], eth["consent"])))
            if eth.get("benefit_sharing"):
                permits = "; ".join(f"{PERMIT_TEXT.get(x['kind'], x['kind'])} ({cname(x['country'])})" + (f", {x['reference']}" if x.get("reference") else "")
                                    for x in eth.get("permits") or [])
                row("Benefit-sharing and permits", e(BENEFIT_TEXT.get(eth["benefit_sharing"], eth["benefit_sharing"])) + (f": {e(permits)}" if permits else ""))
        reg = r.get("registration")
        if reg:
            row("Registered", f"{e(reg['submitted'])} by {e(reg['submitter'])} (ORCID {e(reg['submitter_orcid'])})"
                + (f"; planned venue {e(reg.get('planned_venue'))}" if reg.get("planned_venue") else ""))
        prov = r.get("provenance", {})
        row("Record history", f"Created {e(prov.get('created'))}" + (f", last reviewed {e(prov.get('last_reviewed'))}" if prov.get("last_reviewed") else "")
            + (f", last changed {e(prov.get('last_modified'))}" if prov.get("last_modified") else "")
            + (f'. <a href="../api/records/{e(r["id"])}.json">Machine-readable record (JSON)</a>'))
        body = (f'<div class="ownership">{own}</div><dl class="dl">{"".join(rows)}</dl>' + extra_html(r) + assays_html(r) +
                f'<h2 style="font-size:18px">Cite this record</h2>'
                f'<p class="note">For a data availability statement:</p><pre>{e(availability_sentence(r, name))}</pre>'
                f'<p class="note">Reference:</p><pre>{e(citation_text(r, base, name))}</pre>'
                f'<p class="note">Reuse is free under CC BY 4.0. Cite this record and the original article; '
                f'for reuse of the Atlas as a whole, cite <a href="../index.html#cite">the Atlas release</a>.</p>')
    canonical = f'<link rel="canonical" href="{e(record_url(base, r["id"]))}">' if base else ""
    ld = json.dumps(jsonld(r, base, name, countries), ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(r['id'])}: {e(r['title'][:120])}</title>
<meta name="description" content="{e(name)} record {e(r['id'])}. {e(STATUS_TEXT_EMBARGO if r.get('embargo') else STATUS_TEXT[r['status']])}">
{canonical}<link rel="icon" href="../brand/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="../brand/favicon-180.png"><meta name="theme-color" content="#174a7c"><link rel="stylesheet" href="../styles.css">
<script type="application/ld+json">{ld}</script></head>
<body><header class="site-header"><div class="wrap"><a class="brand" href="../index.html"><img src="../brand/aoa-mark-small.svg" alt="" width="26" height="26"> {e(name)}</a>
<nav aria-label="Main"><ul><li><a href="../index.html#catalog">Catalog</a></li><li><a href="../index.html#method">Method</a></li><li><a href="../report.html">Report</a></li><li><a href="../facilities.html">Facilities</a></li><li><a href="../deposit.html">Deposit</a></li></ul></nav></div></header>
<main class="wrap" style="padding:32px 20px">
<p class="note">{e(r['id'])} · <span class="badge {e(r['status'])}">{e(r['status'])}</span> · {e(STATUS_TEXT_EMBARGO if r.get('embargo') else STATUS_TEXT[r['status']])}</p>
<h1 style="font-size:clamp(22px,3vw,30px);line-height:1.25;margin:6px 0 8px">{e(r['title'])}</h1>
<p style="color:var(--ink-2);margin:0 0 12px">{e(r.get('journal') or '')} {e(r.get('year') or '')} {' · '.join(links)}</p>
{body}
</main><footer><div class="wrap">{e(name)}. Record data CC BY 4.0.</div></footer></body></html>
"""


def write_pages(site_dir: Path, records: list[dict], base: str, name: str, countries: dict, revision_date: str):
    out = site_dir / "s"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("AOA*.html"):
        old.unlink()
    for r in records:
        (out / f"{r['id']}.html").write_text(page(r, r.get("indicators"), base, name, countries), encoding="utf-8")
    lines = ["User-agent: *", "Allow: /"]
    if base:
        lines.append(f"Sitemap: {base.rstrip('/')}/sitemap.xml")
        b = base.rstrip("/")
        urls = [f"{b}/{p}" for p in ("index.html", "report.html", "report.fr.html", "facilities.html", "deposit.html")] + \
               [f"{b}/docs/{d}.html" for d in ("curation-guide", "deposit-guide", "accuracy")] + [record_url(base, r["id"]) for r in records]
        xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        xml += [f"  <url><loc>{html.escape(u)}</loc><lastmod>{revision_date}</lastmod></url>" for u in urls]
        xml.append("</urlset>")
        (site_dir / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    (site_dir / "robots.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
