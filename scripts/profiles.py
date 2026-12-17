"""Researcher profiles (keyed to ORCID) and institution pages (keyed to ROR).

Built at every release from the study records, so they are never edited by hand and always agree with
the catalog. Profiles use only what the records hold, which is what the articles print: no metrics,
no rankings and no scores. A researcher listed in data/profile_optout.csv gets no profile page; the
study records themselves are unchanged.
"""
from __future__ import annotations

import csv
import html
import json
from collections import Counter, defaultdict
from pathlib import Path

from atlas_lib import clean_title

import atlas_lib as lib
import pages

e = html.escape
ROLES = (("first_author", "First author"), ("senior_author", "Last author"))
ORG_ROLES = {"first_author": "First author's institution", "senior_author": "Last author's institution",
             "facility": "Measurement facility", "funder": "Funder"}
OPTOUT = lib.ROOT / "data" / "profile_optout.csv"
LIVE = ("indexed", "verified")


def optouts() -> set[str]:
    if not OPTOUT.exists():
        return set()
    with OPTOUT.open(encoding="utf-8") as fh:
        return {row["orcid"].strip() for row in csv.DictReader(fh) if row.get("orcid")}


def _shell(title: str, body: str, name: str, canonical: str, description: str) -> str:
    canon = f'<link rel="canonical" href="{e(canonical)}">' if canonical else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · {e(name)}</title>
<meta name="description" content="{e(description)}">
{canon}<link rel="icon" href="../brand/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="../brand/favicon-180.png"><meta name="theme-color" content="#174a7c"><link rel="stylesheet" href="../styles.css">
<script src="../i18n.js" defer></script><script src="../contact.js" defer></script></head>
<body><header class="site-header"><div class="wrap"><a class="brand" href="../index.html"><img src="../brand/aoa-mark-small.svg" alt="" width="26" height="26"> {e(name)}</a>
{pages.SUB_NAV}</div></header>
<main class="wrap" style="padding:32px 20px">
{body}
</main>{pages.SUB_FOOTER.format(name=e(name), extra="")}</body></html>
"""


def _study_rows(items: list[tuple[dict, str]], countries: dict) -> str:
    cname = lambda c: countries.get(c, c)  # noqa: E731
    rows = []
    for r, role in sorted(items, key=lambda x: (-(x[0].get("year") or 0), x[0]["id"])):
        so = ", ".join(cname(c) for c in (r.get("sample_origin") or {}).get("countries", [])) or "Not stated"
        mi = ", ".join(cname(c) for c in (r.get("measurement") or {}).get("countries", [])) or "Not stated"
        rows.append(f'<tr><td>{e(str(r.get("year") or ""))}</td><td><a href="../s/{e(r["id"])}.html">{e(clean_title(r["title"]))}</a> '
                    f'<span class="note">{e(r["id"])}</span></td><td>{e(role)}</td>'
                    f'<td>{e(", ".join(o.capitalize() for o in r.get("omics_types") or []))}</td><td>{e(so)}</td><td>{e(mi)}</td></tr>')
    return ('<div class="table-wrap"><table class="data-table"><thead><tr><th>Year</th><th>Study</th><th>Role</th><th>Omics</th>'
            '<th>Sample origin</th><th>Measured in</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")


def people_index(records: list[dict]) -> dict[str, dict]:
    """ORCID -> {"names": Counter, "items": [(record, role label)], "affiliations": Counter}."""
    out: dict[str, dict] = defaultdict(lambda: {"names": Counter(), "items": [], "affiliations": Counter()})
    for r in records:
        if r.get("status") not in LIVE or r.get("embargo"):
            continue
        a = r.get("authorship") or {}
        roles: dict[str, list[str]] = defaultdict(list)
        people: dict[str, dict] = {}
        for key, label in ROLES:
            p = a.get(key) or {}
            if p.get("orcid"):
                roles[p["orcid"]].append(label)
                people[p["orcid"]] = p
        for p in a.get("corresponding_authors") or []:
            if p.get("orcid") and "Corresponding author" not in roles[p["orcid"]]:
                roles[p["orcid"]].append("Corresponding author")
                people.setdefault(p["orcid"], p)
        for orcid, labels in roles.items():
            p = people[orcid]
            out[orcid]["names"][p.get("name", "")] += 1
            out[orcid]["items"].append((r, ", ".join(labels)))
            if p.get("institution"):
                out[orcid]["affiliations"][(p["institution"], "/".join(p.get("countries") or []))] += 1
    return out


def org_index(records: list[dict]) -> dict[str, dict]:
    """ROR id -> {"name", "country", "items": [(record, role label)]}."""
    out: dict[str, dict] = {}
    for r in records:
        if r.get("status") not in LIVE or r.get("embargo"):
            continue
        seen = set()
        for o in r.get("organisations") or []:
            if not o.get("ror") or (o["ror"], o["role"]) in seen:
                continue
            seen.add((o["ror"], o["role"]))
            d = out.setdefault(o["ror"], {"name": o.get("ror_name") or o["name"], "country": iso3(o.get("ror_country", "")), "items": []})
            d["items"].append((r, ORG_ROLES.get(o["role"], o["role"].replace("_", " "))))
    return out


def iso3(code: str) -> str:
    """ROR gives two-letter country codes; the Atlas uses three-letter codes."""
    if not code or len(code) == 3:
        return code or ""
    import pycountry
    c = pycountry.countries.get(alpha_2=code.upper())
    return c.alpha_3 if c else code


def ror_slug(ror: str) -> str:
    return ror.rstrip("/").rsplit("/", 1)[-1]


def write_profiles(site_dir: Path, records: list[dict], base: str, name: str, countries: dict) -> dict:
    b = base.rstrip("/") if base else ""
    rdir, odir = site_dir / "r", site_dir / "o"
    for d in (rdir, odir):
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.html"):
            old.unlink()
    cname = lambda c: countries.get(c, c)  # noqa: E731
    blocked = optouts()
    people = {k: v for k, v in people_index(records).items() if k not in blocked}
    listing = []
    for orcid, d in people.items():
        person = d["names"].most_common(1)[0][0]
        n = len(d["items"])
        counts = Counter(lbl for _, labels in d["items"] for lbl in labels.split(", "))
        affs = "; ".join(f"{e(inst)} ({e(' / '.join(cname(c) for c in cc.split('/') if c) or 'country unknown')})"
                         for (inst, cc), _ in d["affiliations"].most_common())
        omics = Counter(o for r, _ in d["items"] for o in r.get("omics_types") or [])
        samples = Counter(c for r, _ in d["items"] for c in (r.get("sample_origin") or {}).get("countries", []))
        body = (f'<p class="note">Researcher profile · <a href="https://orcid.org/{e(orcid)}">ORCID {e(orcid)}</a></p>'
                f'<h1 style="font-size:clamp(22px,3vw,30px);margin:6px 0 12px">{e(person)}</h1>'
                '<dl class="dl">'
                f"<dt>Studies in the Atlas</dt><dd>{n}</dd>"
                + "".join(f"<dt>{e(lbl)}</dt><dd>{counts[lbl]}</dd>" for lbl in ("First author", "Last author", "Corresponding author") if counts[lbl])
                + (f"<dt>Affiliations as printed</dt><dd>{affs}</dd>" if affs else "")
                + (f"<dt>Omics</dt><dd>{e(', '.join(f'{o.capitalize()} ({k})' for o, k in omics.most_common()))}</dd>" if omics else "")
                + (f"<dt>Sample origin</dt><dd>{e(', '.join(f'{cname(c)} ({k})' for c, k in samples.most_common()))}</dd>" if samples else "")
                + "</dl>"
                + _study_rows(d["items"], countries)
                + '<p class="note">This profile lists the studies in the Atlas in which this researcher is the first, last or corresponding author '
                  "and is identified by ORCID, with the details printed in each article. It is not a complete list of publications and carries no score.</p>"
                  '<p class="note" data-needs-contact hidden>To confirm, correct or remove this profile, write to <a data-contact href="#"></a>.</p>')
        canonical = f"{b}/r/{orcid}.html" if b else ""
        (rdir / f"{orcid}.html").write_text(_shell(f"{person}: researcher profile", body, name, canonical,
                                                   f"Studies by {person} in the {name}."), encoding="utf-8")
        listing.append((person, orcid, n))
    listing.sort(key=lambda x: (x[0].split()[-1].lower() if x[0] else "", x[0].lower()))
    rows = "".join(f'<li><a href="{e(o)}.html">{e(p)}</a> <span class="note">({n})</span></li>' for p, o, n in listing)
    (rdir / "index.html").write_text(_shell("Researchers", f"<h1>Researchers</h1><p>Researchers identified by ORCID as first, last or corresponding author of a study in the Atlas, with the number of studies.</p>" + (f"<ul class=\"cols\">{rows}</ul>" if rows else "<p class=\"note\">No researcher profiles yet.</p>"),
                                            name, f"{b}/r/index.html" if b else "", f"Researchers in the {name}."), encoding="utf-8")

    orgs = org_index(records)
    olist = []
    for ror, d in orgs.items():
        slug = ror_slug(ror)
        counts = Counter(lbl for _, lbl in d["items"])
        studies = {r["id"] for r, _ in d["items"]}
        body = (f'<p class="note">Institution · <a href="{e(ror)}">ROR {e(slug)}</a>{" · " + e(cname(d["country"])) if d["country"] else ""}</p>'
                f'<h1 style="font-size:clamp(22px,3vw,30px);margin:6px 0 12px">{e(d["name"])}</h1>'
                f'<dl class="dl"><dt>Studies in the Atlas</dt><dd>{len(studies)}</dd>'
                + "".join(f"<dt>{e(lbl)}</dt><dd>{counts[lbl]}</dd>" for lbl in ORG_ROLES.values() if counts[lbl])
                + "</dl>" + _study_rows(d["items"], countries)
                + '<p class="note">Roles are taken from the affiliations, facilities and funding statements printed in each article, '
                  "matched to the Research Organization Registry. The list covers studies in the Atlas only.</p>")
        (odir / f"{slug}.html").write_text(_shell(d["name"], body, name, f"{b}/o/{slug}.html" if b else "",
                                                  f"Studies involving {d['name']} in the {name}."), encoding="utf-8")
        olist.append((d["name"], slug, len(studies), d["country"]))
    olist.sort(key=lambda x: x[0].lower())
    rows = "".join(f'<li><a href="{e(s)}.html">{e(nm)}</a> <span class="note">({cname(c) + ", " if c else ""}{n})</span></li>' for nm, s, n, c in olist)
    (odir / "index.html").write_text(_shell("Institutions", f"<h1>Institutions</h1><p>Institutions matched to the Research Organization Registry, with the number of studies in which each is named as an author's institution, a measurement facility or a funder.</p>" + (f"<ul class=\"cols\">{rows}</ul>" if rows else "<p class=\"note\">No institutions matched yet. Names are matched to the registry each week.</p>"),
                                            name, f"{b}/o/index.html" if b else "", f"Institutions in the {name}."), encoding="utf-8")
    summary = {"researchers": len(listing), "institutions": len(olist)}
    (site_dir / "data" / "profiles.json").write_text(json.dumps(summary), encoding="utf-8")
    return summary


def person_link(p: dict, blocked: set[str] | None = None) -> str:
    """Link to a researcher profile from a study page, when the person has an ORCID with a profile."""
    o = (p or {}).get("orcid")
    if not o or (blocked and o in blocked):
        return ""
    return f' <a class="ror" href="../r/{e(o)}.html">Profile</a>'


def org_link(ror: str) -> str:
    return f' <a class="ror" href="../o/{e(ror_slug(ror))}.html">Atlas page</a>' if ror else ""
