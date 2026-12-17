"""The Atlas report: what the catalog shows, written from the data at every build.

Writes site/report.html (English) and site/report.fr.html (French). Every number is computed
from the records, printed with its denominator, and limited to studies where the field was
assessed; a comparison over time is stated only when both periods have enough assessed studies.
Charts are plain SVG in the page, so the report works without JavaScript, prints cleanly and
follows the site's light and dark colours.
"""
from __future__ import annotations

import html
from collections import Counter, defaultdict

import atlas_lib as lib

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731
MIN_COMPARE = 20  # assessed studies a period needs before its share is compared with another

DIM_KEYS = ["leadership", "measurement", "data_custody", "funding"]
BUCKET = {  # value -> bucket, matching the website's ownership colours
    "leadership": {"african_led": "pos", "co_led": "part", "external": "neg"},
    "measurement": {"in_africa": "pos", "partly": "part", "abroad": "neg"},
    "data_custody": {"in_africa": "pos", "partly": "part", "abroad": "neg", "not_deposited": "neg"},
    "funding": {"african": "pos", "mixed": "part", "external": "neg"},
}
BUCKET_KEYS = ["pos", "part", "neg", "na"]

T = {
    "en": {
        "lang": "en", "title": "Omics research involving Africa: what the Atlas shows", "page_title": "{name} report",
        "meta": "What the {name} shows about who leads, measures, holds and funds omics research involving Africa. Generated {gen}.",
        "generated": "Generated {gen} from the current records. The figures update as the Atlas grows; cite the date shown here.",
        "empty": "The report appears once the Atlas holds studies.",
        "span2": "from {y0} to {y1}", "span1": "in {y0}",
        "intro": ("The Atlas holds <strong>{n}</strong> omics studies involving <strong>{nc}</strong> of the {nall} African countries and territories it searches. "
                  "Searches cover every publication year; the studies found so far were published {span}. "
                  "{nv} are verified field by field against the relevant article sections; the rest are indexed from bibliographic metadata and automatic checks. Most common omics types: {top}."),
        "dims": {"leadership": ("Leadership", "were led by African institutions (first and last authors)"),
                 "measurement": ("Measurement", "were measured entirely in Africa"),
                 "data_custody": ("Data custody", "had their data held entirely by African-operated repositories"),
                 "funding": ("Funding", "were funded entirely from Africa")},
        "finding": "{pct} of studies {phrase}{extra} ({counts} assessed).{ver}", "extra": "; a further {pct} partly",
        "ver_only": " Among verified records only: {pct} ({counts}).",
        "counts2": "{a} and {b} of {n}", "counts1": "{a} of {n}",
        "unfunded1": "One study states that the work received no external funding; it is left out of the funding share.", "unfunded": "{n} studies state that the work received no external funding; they are left out of the funding share.", "abroad_h": "Samples sent abroad.",
        "abroad": "Of {n} studies on samples collected in Africa with a stated measurement location, {k} ({pct}) were measured wholly or partly outside Africa",
        "most_often": " (most often: {top})", "ethics_h": "Ethics oversight.",
        "ethics": "Of {n} approved studies with a recorded sampling country, {pct} had approval from a committee in a country where samples were collected.",
        "change_h": "Change over time.", "change": "The share of African-led studies was {p1} in {s1} (n = {n1}) and {p2} in {s2} (n = {n2}).",
        "h_findings": "Key findings", "h_year": "Studies per year", "early": "Plus {n} studies published before {y}.",
        "recent": "Recent years are incomplete while indexing catches up with publication.",
        "h_dims": "Who leads, measures, holds and funds", "h_time": "Leadership over time", "h_country": "By country",
        "country_note": ("Countries with the most studies (up to 25). Each share counts studies that are fully African on that dimension, "
                         "out of those assessed. A study counts for every African country it involves."),
        "cols": ["Country", "Studies", "African-led", "Measured in Africa", "Data held in Africa", "African-funded"], "of": "of",
        "orgs": {"leading": "Institutions of first and last authors", "facility": "Measurement facilities", "funder": "Funders"},
        "org_note": "Organisations are counted by their ROR identifier, so different spellings are counted together. Names not yet matched to ROR are not counted here.",
        "h_method": "Method and limits",
        "method": ("Studies are found by a continual search of OpenAlex, Europe PMC, PubMed, DataCite and omics data repositories in English, French and Portuguese, "
                   "and by author deposit. Indicators are derived from each record by fixed rules set out in the <a href=\"docs/curation-guide.html\">curation guide</a>; "
                   "a study counts in a share only where the field is known: stated in the article for verified records, or taken from publisher and indexing "
                   "metadata (author affiliations, funder lists) for indexed records. Indexed values have not yet been checked against the article and may change "
                   "at verification; each finding therefore also gives the share among verified records where there are at least 20.{acc} The report describes where control of the research sat; it does not measure scientific quality, "
                   "and collaboration across borders is not a fault."),
        "acc": " On a hand-checked random sample of {n} automatically indexed records, {rate} were correctly in scope (95% CI {lo} to {hi}).",
        "h_cite": "Cite this report", "cite_suffix": "Report generated {gen}.",
        "buckets": {"pos": "African", "part": "Partly African", "neg": "Outside Africa", "na": "Not stated or not yet reviewed"},
        "bar_title": "{label}: {name} {v} of {n} ({pct})", "col_title": "{y}: {v} studies",
        "nav": [("index.html#catalog", "Catalog"), ("index.html#explore", "Explore"), ("facilities.html", "Facilities"), ("report.html", "Report"), ("about.html", "About"), ("get-involved.html", "Get involved"), ("deposit.html", "Add your study")],
        "switch": ("report.fr.html", "Français", "fr"), "footer": "{name}. Founded by Oluwaseun O. Ajayi.", "privacy": "Privacy",
        "aria_bars": "Shares by category", "aria_cols": "Studies per year",
    },
    "fr": {
        "lang": "fr", "title": "La recherche omique impliquant l'Afrique : ce que montre l'Atlas", "page_title": "Rapport de l'{name}",
        "meta": "Ce que montre l'{name} sur qui dirige, mesure, conserve et finance la recherche omique impliquant l'Afrique. Produit le {gen}.",
        "generated": "Produit le {gen} à partir des fiches actuelles. Les chiffres évoluent avec l'Atlas ; citez la date indiquée ici.",
        "empty": "Le rapport apparaîtra lorsque l'Atlas contiendra des études.",
        "span2": "de {y0} à {y1}", "span1": "en {y0}",
        "intro": ("L'Atlas compte <strong>{n}</strong> études omiques impliquant <strong>{nc}</strong> des {nall} pays et territoires africains qu'il couvre. "
                  "La recherche porte sur toutes les années de publication ; les études trouvées à ce jour ont été publiées {span}. "
                  "{nv} sont vérifiées champ par champ sur les sections pertinentes de l'article ; les autres sont indexées à partir de métadonnées bibliographiques et de contrôles automatiques. Types omiques les plus fréquents : {top}."),
        "dims": {"leadership": ("Direction", "ont été dirigées par des institutions africaines (premier et dernier auteurs)"),
                 "measurement": ("Mesure", "ont été mesurées entièrement en Afrique"),
                 "data_custody": ("Garde des données", "ont leurs données conservées entièrement par des entrepôts gérés en Afrique"),
                 "funding": ("Financement", "ont été financées entièrement depuis l'Afrique")},
        "finding": "{pct} des études {phrase}{extra} ({counts} évaluées).{ver}", "extra": " ; {pct} en partie",
        "ver_only": " Parmi les seules fiches vérifiées : {pct} ({counts}).",
        "counts2": "{a} et {b} sur {n}", "counts1": "{a} sur {n}",
        "unfunded1": "Une étude déclare n'avoir reçu aucun financement externe ; elle n'est pas comptée dans la part du financement.", "unfunded": "{n} études déclarent n'avoir reçu aucun financement externe ; elles ne sont pas comptées dans la part du financement.", "abroad_h": "Échantillons envoyés à l'étranger.",
        "abroad": "Sur {n} études portant sur des échantillons prélevés en Afrique et dont le lieu de mesure est indiqué, {k} ({pct}) ont été mesurées entièrement ou en partie hors d'Afrique",
        "most_often": " (le plus souvent : {top})", "ethics_h": "Contrôle éthique.",
        "ethics": "Sur {n} études approuvées dont le pays de prélèvement est renseigné, {pct} ont été approuvées par un comité d'un pays où les échantillons ont été prélevés.",
        "change_h": "Évolution.", "change": "La part des études dirigées en Afrique était de {p1} en {s1} (n = {n1}) et de {p2} en {s2} (n = {n2}).",
        "h_findings": "Principaux résultats", "h_year": "Études par année", "early": "S'y ajoutent {n} études publiées avant {y}.",
        "recent": "Les années récentes sont incomplètes tant que l'indexation rattrape les publications.",
        "h_dims": "Qui dirige, mesure, conserve et finance", "h_time": "Évolution de la direction", "h_country": "Par pays",
        "country_note": ("Pays comptant le plus d'études (25 au maximum). Chaque part compte les études entièrement africaines sur cette dimension, "
                         "parmi celles évaluées. Une étude compte pour chaque pays africain concerné."),
        "cols": ["Pays", "Études", "Dirigées en Afrique", "Mesurées en Afrique", "Données conservées en Afrique", "Financées en Afrique"], "of": "sur",
        "orgs": {"leading": "Institutions des premiers et derniers auteurs", "facility": "Plateformes de mesure", "funder": "Bailleurs de fonds"},
        "org_note": "Les organisations sont comptées selon leur identifiant ROR, de sorte que les différentes graphies sont regroupées. Les noms non encore reliés à ROR ne sont pas comptés ici.",
        "h_method": "Méthode et limites",
        "method": ("Les études sont repérées par une recherche continue dans OpenAlex, Europe PMC, PubMed, DataCite et les entrepôts de données omiques, en anglais, français et portugais, "
                   "et par le dépôt des auteurs. Les indicateurs sont déduits de chaque fiche selon des règles fixes décrites dans le <a href=\"docs/curation-guide.fr.html\">guide de curation</a> ; "
                   "une étude n'entre dans une part que si le champ est connu : indiqué dans l'article pour les fiches vérifiées, ou tiré des métadonnées des éditeurs et des bases "
                   "d'indexation (affiliations des auteurs, listes de bailleurs) pour les fiches indexées. Ces valeurs n'ont pas encore été vérifiées sur l'article et peuvent changer "
                   "lors de la vérification ; chaque résultat donne donc aussi la part parmi les fiches vérifiées lorsqu'elles sont au moins 20.{acc} Le rapport décrit où se situait la maîtrise de la recherche ; il ne mesure pas la qualité scientifique, et la collaboration internationale n'est pas un défaut."),
        "acc": " Sur un échantillon aléatoire de {n} fiches indexées automatiquement et vérifiées manuellement, {rate} étaient bien dans le champ (IC à 95 % : {lo} à {hi}).",
        "h_cite": "Citer ce rapport", "cite_suffix": "Rapport produit le {gen}.",
        "buckets": {"pos": "Africain", "part": "En partie africain", "neg": "Hors d'Afrique", "na": "Non précisé ou pas encore examiné"},
        "bar_title": "{label} : {name} {v} sur {n} ({pct})", "col_title": "{y} : {v} études",
        "nav": [("index.html#catalog", "Catalogue"), ("index.html#explore", "Explorer"), ("facilities.html", "Plateformes"), ("report.fr.html", "Rapport"), ("about.html", "À propos"), ("get-involved.html?lang=fr", "Participer"), ("deposit.html", "Ajouter votre étude")],
        "switch": ("report.html", "English", "en"), "footer": "{name}. Fondé par Oluwaseun O. Ajayi.", "privacy": "Confidentialité",
        "aria_bars": "Parts par catégorie", "aria_cols": "Études par année",
    },
}


def num(n: int, lang: str) -> str:
    s = f"{n:,}"
    return s.replace(",", " ") if lang == "fr" else s


def pct(k: int, n: int, lang: str = "en") -> str:
    if not n:
        return "n/a" if lang == "en" else "n.d."
    v = f"{100 * k / n:.0f}"
    return f"{v} %" if lang == "fr" else f"{v}%"


def dec(x: float, lang: str) -> str:
    s = f"{100 * x:.1f}"
    return s.replace(".", ",") + " %" if lang == "fr" else s + "%"


def periods(years: list[int]) -> list[tuple[int, int]]:
    """Five-year periods ending with the latest year; earlier years pooled into one period."""
    if not years:
        return []
    hi, lo = max(years), min(years)
    out, end = [], hi
    while end - 4 > lo and len(out) < 6:
        out.append((end - 4, end))
        end -= 5
    out.append((lo, end))
    return list(reversed(out))


def span(p: tuple[int, int], sep: str = "&ndash;") -> str:
    return str(p[0]) if p[0] == p[1] else f"{p[0]}{sep}{p[1]}"


def share(records: list[dict], dim: str) -> tuple[int, int, int]:
    """(African, partly, assessed) for one dimension."""
    b = [BUCKET[dim].get(r["indicators"][dim], "na") for r in records]
    assessed = sum(x != "na" for x in b)
    return b.count("pos"), b.count("part"), assessed


def stacked_bars(rows: list[tuple[str, Counter]], L: dict, width: int = 640) -> str:
    """Horizontal 100% bars, one per row, with 2px surface gaps between segments."""
    label_w, bar_h, gap_y, x0 = 150, 22, 14, 160
    w = width - x0 - 60
    h = len(rows) * (bar_h + gap_y) + 4
    out = [f'<svg class="rchart" viewBox="0 0 {width} {h}" role="img" aria-label="{e(L["aria_bars"])}" preserveAspectRatio="xMinYMin meet">']
    for i, (label, c) in enumerate(rows):
        y = i * (bar_h + gap_y) + 2
        n = sum(c.values())
        out.append(f'<text x="{label_w}" y="{y + bar_h / 2 + 4}" text-anchor="end" class="rlab">{e(label)}</text>')
        x = x0
        segs = [(k, c.get(k, 0)) for k in BUCKET_KEYS if c.get(k, 0)]
        for j, (k, v) in enumerate(segs):
            sw = w * v / n if n else 0
            seg = max(0.0, sw - (2 if j < len(segs) - 1 else 0))
            tip = L["bar_title"].format(label=label, name=L["buckets"][k], v=num(v, L["lang"]), n=num(n, L["lang"]), pct=pct(v, n, L["lang"]))
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{seg:.1f}" height="{bar_h}" fill="var(--{k})"><title>{e(tip)}</title></rect>')
            x += sw
        out.append(f'<text x="{x0 + w + 8}" y="{y + bar_h / 2 + 4}" class="rnum">n = {num(n, L["lang"])}</text>')
    out.append("</svg>")
    return "".join(out)


def columns(pairs: list[tuple[int, int]], L: dict, width: int = 640) -> str:
    """Single-series columns: studies per year."""
    if not pairs:
        return ""
    h, top, bottom, left = 200, 16, 26, 40
    ph, pw = h - top - bottom, width - left - 10
    mx = max(v for _, v in pairs) or 1
    step = 10 ** max(0, len(str(mx)) - 1)
    ymax = ((mx + step - 1) // step) * step
    slot = pw / len(pairs)
    bw = min(24.0, slot * 0.7)
    out = [f'<svg class="rchart" viewBox="0 0 {width} {h}" role="img" aria-label="{e(L["aria_cols"])}">']
    for t in (0, ymax // 2, ymax):
        y = top + ph - ph * t / ymax
        out.append(f'<line x1="{left}" x2="{width - 10}" y1="{y:.1f}" y2="{y:.1f}" class="rgrid"/><text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end" class="rnum">{num(t, L["lang"])}</text>')
    every = max(1, round(len(pairs) / 8))
    for i, (yr, v) in enumerate(pairs):
        bh = ph * v / ymax
        x = left + i * slot + (slot - bw) / 2
        y = top + ph - bh
        r = min(4.0, bh / 2, bw / 2)
        if bh > 0:  # rounded data end, square at the baseline
            out.append(f'<path d="M{x:.1f},{top + ph:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} H{x + bw - r:.1f} '
                       f'Q{x + bw:.1f},{y:.1f} {x + bw:.1f},{y + r:.1f} V{top + ph:.1f} Z" fill="var(--accent)"><title>{e(L["col_title"].format(y=yr, v=num(v, L["lang"])))}</title></path>')
        if i % every == 0 or i == len(pairs) - 1:
            out.append(f'<text x="{x + bw / 2:.1f}" y="{h - 8}" text-anchor="middle" class="rnum">{yr}</text>')
    out.append("</svg>")
    return "".join(out)


def legend(L: dict) -> str:
    return '<p class="rlegend">' + "".join(f'<span><i style="background:var(--{k})"></i>{e(L["buckets"][k])}</span>' for k in BUCKET_KEYS) + "</p>"


def build_report(records: list[dict], summary: dict, config: dict, countries: dict, lang: str = "en") -> str:  # noqa: C901
    L = T[lang]
    name = config.get("name", "African Omics Atlas")
    recs = [r for r in records if r.get("indicators")]
    n = len(recs)
    gen = summary["generated"]
    cite = (config.get("cite") or {}).get("atlas", name)
    years = [r["year"] for r in recs if r.get("year")]
    acc = summary.get("accuracy") or {}
    N = lambda x: num(x, lang)  # noqa: E731
    P = lambda k, m: pct(k, m, lang)  # noqa: E731
    parts = []

    if not n:
        body = f"<p>{e(L['empty'])}</p>"
    else:
        africa = lib.african_iso3()
        n_ver = sum(r["status"] == "verified" for r in recs)
        n_countries = len({c for r in recs for c in r.get("atlas_countries") or []})
        by_omics = Counter(o for r in recs for o in r.get("omics_types") or [])
        top_omics = ", ".join(f"{k} ({N(v)})" for k, v in by_omics.most_common(4))
        parts.append("<p>" + L["intro"].format(n=N(n), nc=N(n_countries), nall=N(len(africa)), span=L["span1" if min(years) == max(years) else "span2"].format(y0=min(years), y1=max(years)), nv=N(n_ver), top=e(top_omics)) + "</p>")
        find = []
        for dim in DIM_KEYS:
            title, phrase = L["dims"][dim]
            pos, part, assessed = share(recs, dim)
            if assessed:
                extra = L["extra"].format(pct=P(part, assessed)) if part else ""
                counts = (L["counts2"].format(a=N(pos), b=N(part), n=N(assessed)) if part else L["counts1"].format(a=N(pos), n=N(assessed)))
                vpos, vpart, vass = share([r for r in recs if r["status"] == "verified"], dim)
                ver = ""
                if vass >= MIN_COMPARE and vass < assessed:
                    vcounts = (L["counts2"].format(a=N(vpos), b=N(vpart), n=N(vass)) if vpart else L["counts1"].format(a=N(vpos), n=N(vass)))
                    ver = L["ver_only"].format(pct=P(vpos, vass), counts=vcounts)
                find.append(f"<li><strong>{e(title)}.</strong> " + L["finding"].format(pct=P(pos, assessed), phrase=phrase, extra=extra, counts=counts, ver=ver) + "</li>")
        unfunded = sum(r["indicators"].get("funding") == "none" for r in recs)
        if unfunded:
            find.append("<li>" + (L["unfunded1"] if unfunded == 1 else L["unfunded"].format(n=N(unfunded))) + "</li>")
        abroad = [r for r in recs if any(c in africa for c in r["sample_origin"].get("countries", []))
                  and r["indicators"]["measurement"] in ("abroad", "partly")]
        sampled = [r for r in recs if any(c in africa for c in r["sample_origin"].get("countries", []))
                   and r["indicators"]["measurement"] in ("in_africa", "partly", "abroad")]
        if sampled:
            where = Counter(c for r in abroad for c in r["measurement"].get("countries", []) if c not in africa)
            top = ", ".join(f"{e(countries.get(c, c))} ({N(v)})" for c, v in where.most_common(3))
            find.append(f"<li><strong>{e(L['abroad_h'])}</strong> " + L["abroad"].format(n=N(len(sampled)), k=N(len(abroad)), pct=P(len(abroad), len(sampled)))
                        + (L["most_often"].format(top=top) if top else "") + ".</li>")
        eth = Counter(r["indicators"].get("ethics", "not_reviewed") for r in recs)
        eth_assessed = eth["in_sample_country"] + eth["outside_sample_country"]
        if eth_assessed:
            find.append(f"<li><strong>{e(L['ethics_h'])}</strong> " + L["ethics"].format(n=N(eth_assessed), pct=P(eth["in_sample_country"], eth_assessed)) + "</li>")
        per = periods(years)

        def in_period(p):
            return [r for r in recs if r.get("year") and p[0] <= r["year"] <= p[1]]
        if len(per) >= 2:
            ok = [(p, share(in_period(p), "leadership")) for p in per]
            ok = [(p, s) for p, s in ok if s[2] >= MIN_COMPARE]
            if len(ok) >= 2:
                (p1, s1), (p2, s2) = ok[0], ok[-1]
                find.append(f"<li><strong>{e(L['change_h'])}</strong> " + L["change"].format(
                    p1=P(s1[0], s1[2]), s1=span(p1), n1=N(s1[2]), p2=P(s2[0], s2[2]), s2=span(p2), n2=N(s2[2])) + "</li>")
        parts.append(f"<h2>{e(L['h_findings'])}</h2><ul class=\"findings\">" + "".join(find) + "</ul>")
        cnt = Counter(years)
        start = max(min(years), max(years) - 35)
        pairs = [(y, cnt.get(y, 0)) for y in range(start, max(years) + 1)]
        early = sum(v for y, v in cnt.items() if y < start)
        parts.append(f"<h2>{e(L['h_year'])}</h2>" + columns(pairs, L)
                     + (f'<p class="note">{e(L["early"].format(n=N(early), y=start))}</p>' if early else "")
                     + f'<p class="note">{e(L["recent"])}</p>')
        rows = [(L["dims"][d][0], Counter(BUCKET[d].get(r["indicators"][d], "na") for r in recs)) for d in DIM_KEYS]
        parts.append(f"<h2>{e(L['h_dims'])}</h2>" + legend(L) + stacked_bars(rows, L))
        if len(per) >= 2:
            rows = [(span(p, "–"), Counter(BUCKET["leadership"].get(r["indicators"]["leadership"], "na") for r in in_period(p))) for p in per]
            rows = [(lbl, c) for lbl, c in rows if sum(c.values())]
            parts.append(f"<h2>{e(L['h_time'])}</h2>" + legend(L) + stacked_bars(rows, L))
        by_c = defaultdict(list)
        for r in recs:
            for c in r.get("atlas_countries") or []:
                by_c[c].append(r)
        trs = []
        for c, rs in sorted(by_c.items(), key=lambda kv: (-len(kv[1]), countries.get(kv[0], kv[0])))[:25]:
            cells = []
            for dim in DIM_KEYS:
                pos, part, assessed = share(rs, dim)
                cells.append(f"<td>{P(pos, assessed)}<span class=\"den\"> {L['of']} {N(assessed)}</span></td>" if assessed else f"<td>{P(0, 0)}</td>")
            trs.append(f"<tr><th scope=\"row\">{e(countries.get(c, c))}</th><td>{N(len(rs))}</td>{''.join(cells)}</tr>")
        head = "".join(f"<th>{e(x)}</th>" for x in L["cols"])
        parts.append(f"<h2>{e(L['h_country'])}</h2><p class=\"note\">{e(L['country_note'])}</p>"
                     f"<div class=\"table-wrap\"><table class=\"defs\"><thead><tr>{head}</tr></thead><tbody>" + "".join(trs) + "</tbody></table></div>")
        orgs = summary.get("organisations") or {}
        for grp in ("leading", "facility", "funder"):
            lst = orgs.get(grp) or []
            if lst:
                items = "".join(f'<li><a href="{e(o["ror"])}">{e(o["name"])}</a> <b>{N(o["studies"])}</b></li>' for o in lst[:10])
                parts.append(f"<h3>{e(L['orgs'][grp])}</h3><ol class=\"rank\">{items}</ol>")
        if orgs:
            parts.append(f'<p class="note">{e(L["org_note"])}</p>')
        acc_txt = ""
        if acc.get("precision"):
            f = (acc["precision"].get("fields") or {}).get("in_scope") or {}
            if f.get("assessed"):
                acc_txt = L["acc"].format(n=N(f["assessed"]), rate=dec(f["rate"], lang), lo=dec(f["ci95"][0], lang), hi=dec(f["ci95"][1], lang))
        parts.append(f"<h2>{e(L['h_method'])}</h2><p>" + L["method"].format(acc=acc_txt) + "</p>")
        body = "".join(parts)

    stage = f" <span>{e(config['stage'])}</span>" if config.get("stage") else ""
    nav = "\n".join(f'        <li' + (' class="nav-cta"' if h == "deposit.html" else "") + f'><a href="{h}"' + (' aria-current="page"' if h.startswith("report") else "") + f">{e(t)}</a></li>" for h, t in L["nav"])
    sw_href, sw_text, sw_lang = L["switch"]
    redirect = ("<script>try{if((/[?&]lang=fr/.test(location.search)||localStorage.getItem('aoa-lang')==='fr')&&!/[?&]lang=en/.test(location.search))location.replace('report.fr.html')}catch(e){}</script>\n"
                if lang == "en" else "")
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(L['page_title'].format(name=name))}</title>
<meta name="description" content="{e(L['meta'].format(name=name, gen=gen))}">
<link rel="alternate" hreflang="en" href="report.html"><link rel="alternate" hreflang="fr" href="report.fr.html">
<link rel="icon" href="brand/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="styles.css">
{redirect}</head><body>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="index.html"><img src="brand/aoa-mark-small.svg" alt="" width="26" height="26"> {e(name)}{stage}</a>
    <nav aria-label="Main">
      <ul>
{nav}
        <li><a href="{sw_href}" lang="{sw_lang}" id="report-lang" onclick="try{{localStorage.setItem('aoa-lang','{sw_lang}')}}catch(e){{}}">{sw_text}</a></li>
      </ul>
    </nav>
  </div>
</header>
<main class="wrap prose report">
<h1>{e(L['title'])}</h1>
<p class="note">{e(L['generated'].format(gen=gen))}</p>
{body}
<h2>{e(L['h_cite'])}</h2><pre>{e(cite)}. {e(L["cite_suffix"].format(gen=gen))}</pre>
</main>
<footer class="site-footer">
  <div class="wrap">{e(L['footer'].format(name=name))} <a href="docs/privacy.html">{e(L['privacy'])}</a>.</div>
</footer>
</body></html>
"""


def country_names(lang: str, base: dict) -> dict:
    if lang == "en":
        return base
    import gettext
    import pycountry
    try:
        t = gettext.translation("iso3166-1", pycountry.LOCALES_DIR, languages=[lang])
    except OSError:
        return base
    out = dict(base)
    for c in pycountry.countries:
        out[c.alpha_3] = t.gettext(c.name)
    return out


def write_report(site_dir, records, summary, config, countries) -> None:
    (site_dir / "report.html").write_text(build_report(records, summary, config, countries, "en"), encoding="utf-8")
    (site_dir / "report.fr.html").write_text(build_report(records, summary, config, country_names("fr", countries), "fr"), encoding="utf-8")
