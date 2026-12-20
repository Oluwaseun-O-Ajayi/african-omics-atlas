"""Static, citable pages: one per AOA identifier, plus sitemap.xml and robots.txt.

Each page is plain HTML that works without JavaScript, carries schema.org JSON-LD so search
engines (including Google Dataset Search) can index it, and shows the exact sentence authors
can paste into a data availability statement. Withdrawn records keep their page as a tombstone.
"""
from __future__ import annotations

import re

import html
import json
from pathlib import Path

from atlas_lib import clean_title, display_journal

LABELS = {
    "leadership": {"african_led": "African-led", "co_led": "Co-led", "external": "Led from outside Africa", "unknown": "Unknown"},
    "measurement": {"in_africa": "Measured in Africa", "partly": "Partly measured in Africa", "abroad": "Measured outside Africa", "unknown": "Not stated in article", "not_reviewed": "Not yet reviewed", "not_applicable": "No new measurements (computational)"},
    "data_custody": {"in_africa": "Data held in Africa", "partly": "Data partly held in Africa", "abroad": "Data held outside Africa", "not_deposited": "Not deposited in a repository", "unknown": "Unknown", "not_reviewed": "Not yet reviewed"},
    "funding": {"african": "African-funded", "mixed": "Mixed African and external funding", "external": "Funded from outside Africa", "none": "No external funding (stated in article)", "unknown": "Not stated in article", "not_reviewed": "Not yet reviewed"},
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
    "verified": "Verified field by field against the relevant article sections by an Atlas curator.",
    "indexed": "Indexed from bibliographic metadata; verification against the article pending.",
    "registered": "Registered by its authors before publication. Details are as declared and will be checked at publication.",
    "withdrawn": "This record has been withdrawn. The identifier is permanent and is never reused.",
}

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731


def record_url(base: str, rid: str) -> str:
    return f"{base.rstrip('/')}/s/{rid}.html" if base else f"s/{rid}.html"


FOUNDER = "Oluwaseun O. Ajayi"
CREATOR = "Ajayi, O. O."  # creator as cited (DataCite order: family name, initials)
RELEASE = {"version": "", "doi": "", "year": ""}  # set by build.py from CITATION.cff


def _release_parts():
    year = RELEASE.get("year") or ""
    # The version is cited only once a release is archived with a DOI; before that it names nothing a reader can retrieve.
    version = f" (Version {RELEASE['version']})" if RELEASE.get("version") and RELEASE.get("doi") else ""
    return year, version


def atlas_citation(base: str, name: str) -> str:
    """Citation of the Atlas as a whole, in the DataCite form: Creator (Year). Title (Version) [Data set]. DOI or URL."""
    year, version = _release_parts()
    link = f"https://doi.org/{RELEASE['doi']}" if RELEASE.get("doi") else base
    return f"{CREATOR} ({year or 'n.d.'}). {name}{version} [Data set]. {link}".strip()


def citation_text(r: dict, base: str, name: str) -> str:
    """Citation of one record within the Atlas, followed by the article it describes."""
    year, version = _release_parts()
    url = record_url(base, r["id"]) if base else ""
    doi = (r.get("identifiers") or {}).get("doi")
    article = f" Original article: https://doi.org/{doi}" if doi else ""
    title = re.sub(r"<[^>]+>", "", r["title"]).strip().rstrip(".")
    return (f"{CREATOR} ({year or 'n.d.'}). {r['id']}: {title}. In {name}{version} [Data set]. {url}."
            f"{article}").replace(" .", ".").strip()


def availability_sentence(r: dict, name: str) -> str:
    if r["status"] == "registered":
        return f"Study metadata are registered in the {name} under accession {r['id']}."
    return f"Study metadata are available in the {name} under accession {r['id']}."


def jsonld(r: dict, base: str, name: str, countries: dict) -> dict:
    ids = r.get("identifiers", {})
    doc = {
        "@context": "https://schema.org", "@type": "Dataset",
        "name": f"{r['id']}: {clean_title(r['title'])}",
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


PROFILE_OPTOUT: set[str] = set()  # set by write_pages from data/profile_optout.csv


def ror_link(r: dict, role: str, name: str) -> str:
    """Links to the organisation's ROR record and its Atlas institution page, when the name has been matched."""
    for o in r.get("organisations") or []:
        if o["role"] == role and o["name"] == name and o.get("ror"):
            slug = o["ror"].rstrip("/").rsplit("/", 1)[-1]
            return (f' <a class="ror" href="{e(o["ror"])}" title="Research Organization Registry: {e(o.get("ror_name") or name)}">ROR</a>'
                    f' <a class="ror" href="../o/{e(slug)}.html">Atlas page</a>')
    return ""


def profile_link(p: dict) -> str:
    """Link to the researcher's Atlas profile, which exists for every author identified by ORCID."""
    o = (p or {}).get("orcid")
    return f' <a class="ror" href="../r/{e(o)}.html">Profile</a>' if o and o not in PROFILE_OPTOUT else ""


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
        comp = (f'<p class="note">Method details recorded: <strong>{c["filled"]} of {c["total"]}</strong> checklist items. '
                f'A missing item may be absent from the article or not yet extracted by the Atlas; authors can add it from this page.</p>'
                + (f"<details><summary>Details not yet recorded</summary><ul>{miss}</ul></details>" if miss else ""))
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


SUB_NAV = ('<nav aria-label="Main"><ul><li><a href="../index.html#catalog">Catalog</a></li><li><a href="../index.html#explore">Explore</a></li>'
           '<li><a href="../facilities.html">Facilities</a></li><li><a href="../report.html">Report</a></li><li><a href="../about.html">About</a></li>'
           '<li><a href="../get-involved.html">Get involved</a></li><li class="nav-cta"><a href="../deposit.html">Add your study</a></li></ul></nav>')
SUB_FOOTER = ('<footer class="site-footer"><div class="wrap">'
              '<p class="footer-invite"><strong>Contribute:</strong> <a href="../deposit.html">Add your study</a> <span aria-hidden="true">·</span> <a href="../facilities.html#register">List your laboratory</a> <span aria-hidden="true">·</span> <a href="../get-involved.html#interest">Join as a curator</a></p> '
              '{name}. Founded by Oluwaseun O. Ajayi.{extra} '
              '<span data-needs-contact hidden>Contact: <a data-contact href="#"></a>.</span> <a href="#" data-needs-contact hidden data-mail-subject="Suggestion for the Atlas" data-mail-body="What would make the Atlas more useful to you?\\n\\nPage or record (if any):\\n">Suggestions and feedback</a> <a href="../docs/privacy.html">Privacy</a>.</div></footer>')


def _attr(text: str) -> str:
    """Attribute-safe text with line breaks kept as the two characters \\n (contact.js turns them back)."""
    return e(text.replace("\n", "\\n"))


def improve_html(r: dict, base: str, name: str) -> str:
    """Ways for readers and authors to improve a record. Addresses come from contact.js at view time."""
    rid = r["id"]
    url = record_url(base, rid) if base else f"{rid}.html"
    title = clean_title(r.get("title") or "")[:150]
    corr = (f"Record: {rid} ({url})\nField to change (for example omics type, platform, sample origin, an author's country, a dataset):\n"
            "Current value:\nSuggested value:\nEvidence (section, table or figure of the article, or a data accession):\n"
            "Your name and affiliation (optional):\n")
    auth = (f"Record: {rid} ({url})\nYour name, ORCID and role in the study (first, last or corresponding author):\n"
            "What to confirm, correct or add (for example data accession, facility, funder, sample origin, ethics approval):\n")
    invite = (f'Hello,\n\nYour study "{title}" is listed in the {name}, an open catalog of omics research involving Africa:\n{url}\n\n'
              "Authors can confirm or complete the record from that page.\n\nBest regards,\n")
    return ('<h2 style="font-size:18px;margin-top:22px">Improve this record</h2><ul class="improve">'
            f'<li data-needs-contact hidden><a href="#" data-mail-subject="Correction: {e(rid)}" data-mail-body="{_attr(corr)}">Suggest a correction or a better category</a>. '
            "Say what should change and where the article shows it. A curator checks every suggestion against the article before the record changes.</li>"
            f'<li data-needs-contact hidden><a href="#" data-mail-subject="Author update: {e(rid)}" data-mail-body="{_attr(auth)}">Are you an author? Confirm or complete this record</a>. '
            "Write from your institutional address or include your ORCID. A curator checks the details before they are added, and the change appears in the record history.</li>"
            f'<li><a href="#" data-invite-subject="Your study is in the {e(name)} ({e(rid)})" data-invite-body="{_attr(invite)}">Know the authors? Tell them about this record</a>. '
            "This opens an email that you address yourself.</li></ul>")


RELATED_MAX = 5


def _related_keys(r: dict) -> dict:
    so = r.get("sample_origin") or {}
    a = r.get("authorship") or {}
    return {
        "topic": (r.get("topic") or "").strip().lower(),
        "omics": set(r.get("omics_types") or []),
        "countries": set(so.get("countries") or []) | set((so.get("material_origin") or {}).get("countries") or []),
        "organisms": {(o.get("name") or "").strip().lower() for o in r.get("organisms") or [] if o.get("name")},
        "keywords": {k.strip().lower() for k in r.get("keywords") or [] if k.strip()},
        "institutions": {(a.get(k) or {}).get("institution") for k in ("first_author", "senior_author")} - {None, ""},
    }


def related(records: list[dict]) -> dict:
    """For each listed record, up to RELATED_MAX others that share its topic, organism, country, omics type,
    keywords or lead institution, with the reasons shown to the reader. Computed from the records alone:
    no visitor data is used."""
    live = [r for r in records if r.get("status") in ("indexed", "verified") and not r.get("embargo")]
    keys = {r["id"]: _related_keys(r) for r in live}
    out = {}
    for r in live:
        k = keys[r["id"]]
        scored = []
        for o in live:
            if o["id"] == r["id"]:
                continue
            ko = keys[o["id"]]
            score, why = 0, []
            if k["topic"] and k["topic"] == ko["topic"]:
                score += 3; why.append(o.get("topic"))
            org = k["organisms"] & ko["organisms"] - {"homo sapiens"}
            if org:
                score += 2; why.append(sorted(org)[0].capitalize())
            if k["countries"] & ko["countries"]:
                score += 2; why.append(sorted(k["countries"] & ko["countries"])[0])
            kw = k["keywords"] & ko["keywords"] - {"africa"}
            if kw:
                score += min(len(kw), 3); why.append(sorted(kw)[0])
            if k["institutions"] & ko["institutions"]:
                score += 1; why.append("same lead institution")
            om = k["omics"] & ko["omics"]
            if om:
                score += 1; why.append(sorted(om)[0])
            if score >= 4 and (k["topic"] == ko["topic"] or org or kw):
                scored.append((-score, -(o.get("year") or 0), o["id"], o, why))
        scored.sort(key=lambda t: t[:3])
        out[r["id"]] = [(o, why) for _, _, _, o, why in scored[:RELATED_MAX]]
    return out


def related_html(items: list, countries: dict) -> str:
    if not items:
        return ""
    li = []
    for o, why in items:
        reasons = ", ".join(countries.get(w, w) for w in why[:3])
        li.append(f'<li><a href="{e(o["id"])}.html">{e(clean_title(o["title"]))}</a> <span class="note">({e(o.get("year") or "")}; shared: {e(reasons)})</span></li>')
    return ('<h2 style="font-size:18px;margin-top:22px">Related studies in the Atlas</h2>'
            '<p class="note">Chosen from shared topic, organism, sample country, keywords, lead institution and omics type. '
            'No reading history is used.</p><ul class="related">' + "".join(li) + "</ul>")


def share_html(r: dict, base: str, name: str) -> str:
    url = record_url(base, r["id"]) if base else f'{r["id"]}.html'
    text = f'{clean_title(r["title"])[:180]} ({r["id"]}, {name})'
    from urllib.parse import quote
    return ('<h2 style="font-size:18px;margin-top:22px">Share this record</h2><p class="share">'
            f'<button type="button" class="btn-link" data-copy="{e(url)}">Copy link</button> · '
            f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={quote(url, safe="")}" rel="noopener">LinkedIn</a> · '
            f'<a href="https://bsky.app/intent/compose?text={quote(text + " " + url, safe="")}" rel="noopener">Bluesky</a> · '
            f'<a href="https://x.com/intent/post?text={quote(text, safe="")}&amp;url={quote(url, safe="")}" rel="noopener">X</a> · '
            f'<a href="https://wa.me/?text={quote(text + " " + url, safe="")}" rel="noopener">WhatsApp</a></p>'
            '<p class="note">Plain links: no sharing buttons or scripts from these services are loaded on this page.</p>'
            + badge_html(r, base))


def badge_html(r: dict, base: str) -> str:
    """Badge that authors and laboratories can put on a website or CV, linking back to the record."""
    if not base:
        return ""
    b = base.rstrip("/")
    snippet = (f'<a href="{record_url(base, r["id"])}"><img src="{b}/brand/aoa-badge.svg" '
               f'alt="Listed in the African Omics Atlas: {r["id"]}" width="178" height="20"></a>')
    return ('<details class="badge-box"><summary>Add a badge to your website or CV</summary>'
            f'<p><img src="../brand/aoa-badge.svg" alt="" width="178" height="20"></p>'
            '<p class="note">Copy this code into a web page. The badge links readers to this record.</p>'
            f'<pre>{e(snippet)}</pre><p><button type="button" class="btn-link" data-copy="{e(snippet)}">Copy code</button></p></details>')


def page(r: dict, ind: dict | None, base: str, name: str, countries: dict, rel: list | None = None) -> str:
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
            def ind_label(k):
                # "Not stated in article" is a finding of the full-text check; before that check it would overstate.
                if ind[k] == "unknown" and r.get("status") != "verified":
                    return "Not yet recorded"
                return LABELS[k].get(ind[k], ind[k])
            own = "".join(f'<div class="own"><span class="k">{DIM_NAMES[k]}</span><span class="v">{e(ind_label(k))}</span></div>'
                          for k in DIM_NAMES if k in ind)
        else:
            own = ""
        row("Omics", e(", ".join(o.capitalize() for o in r.get("omics_types") or [])) + (f"; {e(', '.join(r.get('platforms') or []))}" if r.get("platforms") else ""))
        row("Topic", e(r.get("topic")))
        row("Keywords", e(", ".join(r.get("keywords") or [])))
        orgs = ", ".join(o.get("name", "") for o in r.get("organisms") or [] if o.get("name"))
        row("Organisms", e(orgs or (r.get("organism_group") or "").replace("_", " ").capitalize()))
        st = ", ".join(t.replace("_", " ") for t in r.get("sample_types") or [])
        size = (r.get("sample_size") or {}).get("detail")
        row("Samples", e((st[:1].upper() + st[1:]) if st else "") + (f". {e(size)}" if size else ""))
        so = r.get("sample_origin") or {}
        checked = r.get("status") == "verified"
        row("Sample origin", e(", ".join(cname(c) for c in so.get("countries", []))
                               or ("Not stated in article" if checked else "Not yet recorded")))
        mo = so.get("material_origin")
        if mo:
            row("Material of African origin", e(f'{mo["description"]} (from {", ".join(cname(c) for c in mo["countries"])})'))
        a = r.get("authorship") or {}
        for key, label in (("first_author", "First author"), ("senior_author", "Last author")):
            p = a.get(key)
            if p:
                row(label, e(p["name"]) + (f", {e(p.get('institution'))}{ror_link(r, key, p['institution'])}" if p.get("institution") else "")
                    + f" ({e(' / '.join(cname(c) for c in p.get('countries', [])) or 'country unknown')})" + profile_link(p))
        n_af, n_all = a.get("authors_with_african_affiliation"), a.get("author_count")
        if isinstance(n_af, int) and isinstance(n_all, int) and n_all:
            row("Authors based in Africa", f"{n_af} of {n_all} (main affiliation)")
        africa_set = set(countries)
        also = [a[k]["name"] for k in ("first_author", "senior_author") if a.get(k)
                and (a[k].get("countries") or [""])[0] not in africa_set
                and any(c in africa_set for c in (a[k].get("countries") or [])[1:])]
        if also:
            row("Also affiliated in Africa", e(", ".join(dict.fromkeys(also))))
        corr = [p for p in a.get("corresponding_authors") or [] if p.get("name")]
        if corr:
            row("Corresponding", "<br>".join(e(p["name"]) + (f", {e(p['institution'])}" if p.get("institution") else "") + profile_link(p) for p in corr))
        m = r.get("measurement")
        if m:
            row("Measured in", e(", ".join(cname(c) for c in m.get("countries", []))
                                 or {"not_stated": "Not stated in article" if checked else "Not yet recorded",
                                     "not_reviewed": "Not yet reviewed"}.get(m["evidence"], m["evidence"].replace("_", " ").capitalize())))
            if m.get("facilities"):
                row("Facilities", "; ".join(e(x) + ror_link(r, "facility", x) for x in m["facilities"]))
        d = r.get("data")
        if d:
            deps = "; ".join(f"{x['repository']} {x['accession']}" for x in d.get("deposits") or [])
            row("Data", e({"not_reviewed": "Not yet reviewed", "not_stated": "Not stated in the article"}.get(d["status"], d["status"].replace("_", " ").capitalize())) + (f": {e(deps)}" if deps else ""))
        f = r.get("funding")
        if f:
            none_stated = f.get("evidence") == "stated" and not f.get("countries") and not f.get("funders")
            row("Funding", "; ".join(e(x) + ror_link(r, "funder", x) for x in f.get("funders") or [])
                or e(", ".join(cname(c) for c in f.get("countries", []))
                     or ("No external funding stated in the article" if none_stated else {"not_reviewed": "Not yet reviewed", "not_stated": "Not stated in the article"}.get(f["evidence"], f["evidence"].replace("_", " ").capitalize()))))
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
            + (f"; second check by {e(prov['second_check']['curator'])} on {e(prov['second_check']['date'])}" if prov.get("second_check") else "")
            + (f'. <a href="../api/records/{e(r["id"])}.json">Machine-readable record (JSON)</a>'))
        body = (f'<div class="ownership">{own}</div><dl class="dl">{"".join(rows)}</dl>' + extra_html(r) + assays_html(r) +
                f'<h2 style="font-size:18px;margin-top:22px">Cite this record</h2>'
                f'<p class="note">For a data availability statement:</p><pre>{e(availability_sentence(r, name))}</pre>'
                f'<p class="note">Reference:</p><pre>{e(citation_text(r, base, name))}</pre>'
                f'<p class="note">Reuse is free under CC BY 4.0. Cite this record and the original article; '
                f'for reuse of the Atlas as a whole, cite <a href="../about.html#cite">the Atlas release</a>.</p>'
                + share_html(r, base, name) + improve_html(r, base, name) + related_html(rel or [], countries))
    canonical = f'<link rel="canonical" href="{e(record_url(base, r["id"]))}">' if base else ""
    ld = json.dumps(jsonld(r, base, name, countries), ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(r['id'])}: {e(clean_title(r['title'])[:120])}</title>
<meta name="description" content="{e(describe(r, name))}">
{'<meta name="robots" content="noindex">' if r['status'] == 'withdrawn' else ''}{canonical}<link rel="icon" href="../brand/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="../brand/favicon-180.png"><meta name="theme-color" content="#174a7c"><link rel="stylesheet" href="../styles.css">
<script type="application/ld+json">{ld}</script><script src="../i18n.js" defer></script><script src="../contact.js" defer></script></head>
<body><header class="site-header"><div class="wrap"><a class="brand" href="../index.html"><img src="../brand/aoa-mark-small.svg" alt="" width="26" height="26"> {e(name)}</a>
{SUB_NAV}</div></header>
<main class="wrap" style="padding:32px 20px">
<p class="note">{e(r['id'])} · <span class="badge {e(r['status'])}">{e(r['status'])}</span> · {e(STATUS_TEXT_EMBARGO if r.get('embargo') else STATUS_TEXT[r['status']])}</p>
<h1 style="font-size:clamp(22px,3vw,30px);line-height:1.25;margin:6px 0 8px">{e(clean_title(r['title']))}</h1>
<p style="color:var(--ink-2);margin:0 0 12px">{e(display_journal(r.get('journal') or ''))} {e(r.get('year') or '')} {' · '.join(links)}</p>
{body}
</main>{SUB_FOOTER.format(name=e(name), extra=" Record data CC BY 4.0.")}</body></html>
"""


def describe(r: dict, name: str) -> str:
    """Meta description: what the study is, where it appeared, and the record's status."""
    status = STATUS_TEXT_EMBARGO if r.get("embargo") else STATUS_TEXT[r["status"]]
    if r.get("embargo") or r["status"] == "withdrawn":
        return f"{name} record {r['id']}. {status}"
    where = ", ".join(str(x) for x in (display_journal(r.get("journal") or ""), r.get("year")) if x)
    head = clean_title(r.get("title") or "")
    if len(head) > 150:
        head = head[:150].rsplit(" ", 1)[0] + "…"
    return f"{head}" + (f" ({where})" if where else "") + f". {name} record {r['id']}. {status}"


def write_pages(site_dir: Path, records: list[dict], base: str, name: str, countries: dict, revision_date: str):
    import profiles
    PROFILE_OPTOUT.clear()
    PROFILE_OPTOUT.update(profiles.optouts())
    out = site_dir / "s"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("AOA*.html"):
        old.unlink()
    rel = related(records)
    for r in records:
        (out / f"{r['id']}.html").write_text(page(r, r.get("indicators"), base, name, countries, rel.get(r["id"])), encoding="utf-8")
    lines = ["User-agent: *", "Allow: /"]
    if base:
        lines.append(f"Sitemap: {base.rstrip('/')}/sitemap.xml")
        b = base.rstrip("/")
        urls = [f"{b}/{p}" for p in ("index.html", "about.html", "report.html", "report.fr.html", "facilities.html", "deposit.html", "get-involved.html")] + \
               [f"{b}/docs/{d}{v}.html" for d in ("curation-guide", "deposit-guide", "accuracy", "research-use", "governance", "privacy") for v in ("", ".fr")] + [record_url(base, r["id"]) for r in records if r["status"] != "withdrawn" and not r.get("embargo")] + \
               [f"{b}/{p.relative_to(site_dir).as_posix()}" for d in ("r", "o") for p in sorted((site_dir / d).glob("*.html"))]
        xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        xml += [f"  <url><loc>{html.escape(u)}</loc><lastmod>{revision_date}</lastmod></url>" for u in urls]
        xml.append("</urlset>")
        (site_dir / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    (site_dir / "robots.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


FEED_MAX = 100


def _atom(title: str, self_url: str, site_url: str, entries: list[dict], updated: str, base: str, name: str) -> str:
    def iri(rid):
        return record_url(base, rid) if base else f"urn:aoa:{rid}"
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom">',
           f"  <title>{html.escape(title)}</title>", f"  <id>{html.escape(self_url)}</id>",
           f"  <updated>{updated}T00:00:00Z</updated>", f"  <author><name>{html.escape(name)}</name></author>"]
    if base:
        out += [f'  <link rel="self" href="{html.escape(self_url)}"/>', f'  <link rel="alternate" href="{html.escape(site_url)}"/>']
    for r in entries:
        when = (r.get("provenance") or {}).get("created") or updated
        summary = "; ".join(x for x in (
            ", ".join(o.capitalize() for o in r.get("omics_types") or []),
            f"{display_journal(r.get('journal') or '')} {r.get('year') or ''}".strip(),
            r["id"]) if x)
        out += ["  <entry>", f"    <title>{html.escape(clean_title(r['title']))}</title>", f"    <id>{html.escape(iri(r['id']))}</id>",
                f'    <link href="{html.escape(iri(r["id"]))}"/>' if base else "", f"    <updated>{when}T00:00:00Z</updated>",
                f"    <summary>{html.escape(summary)}</summary>", "  </entry>"]
    out.append("</feed>")
    return "\n".join(x for x in out if x) + "\n"


def write_feeds(site_dir: Path, records: list[dict], base: str, name: str, countries: dict, generated: str) -> dict:
    """Atom feeds of the studies most recently added to the Atlas (by date added, not publication date): all, per African country, per omics type, and per country and omics type.
    Readers subscribe in a feed reader or forward a feed to email with any feed-to-email service."""
    out = site_dir / "feeds"
    if out.exists():
        for old in out.rglob("*.xml"):
            old.unlink()
    (out / "c").mkdir(parents=True, exist_ok=True)
    (out / "o").mkdir(parents=True, exist_ok=True)
    live = [r for r in records if r.get("status") in ("indexed", "verified") and not r.get("embargo")]
    live.sort(key=lambda r: ((r.get("provenance") or {}).get("created") or "", r["id"]), reverse=True)
    b = base.rstrip("/") if base else ""
    groups: dict[str, tuple[str, list]] = {"all": (f"{name}: newly added studies", live)}
    for r in live:
        cs = r.get("atlas_countries") or []
        for c in cs:
            groups.setdefault(f"c/{c}", (f"{name}: newly added studies, {countries.get(c, c)}", []))[1].append(r)
        for o in r.get("omics_types") or []:
            groups.setdefault(f"o/{o}", (f"{name}: newly added {o} studies", []))[1].append(r)
            for c in cs:
                groups.setdefault(f"c/{c}-{o}", (f"{name}: newly added {o} studies, {countries.get(c, c)}", []))[1].append(r)
    index = {}
    for key, (title, rs) in groups.items():
        path = f"feeds/{key}.xml"
        self_url = f"{b}/{path}" if b else path
        (site_dir / path).write_text(_atom(title, self_url, b + "/" if b else "", rs[:FEED_MAX], generated, base, name), encoding="utf-8")
        index[key] = len(rs)
    (out / "index.json").write_text(json.dumps(index, sort_keys=True), encoding="utf-8")
    return index
