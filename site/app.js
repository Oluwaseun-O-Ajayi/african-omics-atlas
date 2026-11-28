/* African Omics Atlas: website logic. Plain JavaScript plus the vendored d3 build. */
(function () {
  "use strict";

  const DIMENSIONS = [
    { key: "leadership", name: "Leadership", pos: ["african_led"], part: ["co_led"], neg: ["external"] },
    { key: "measurement", name: "Measurement", pos: ["in_africa"], part: ["partly"], neg: ["abroad"] },
    { key: "data_custody", name: "Data custody", pos: ["in_africa"], part: ["partly"], neg: ["abroad", "not_deposited"] },
    { key: "funding", name: "Funding", pos: ["african"], part: ["mixed"], neg: ["external"] },
  ];
  const BUCKETS = [
    { key: "pos", label: "African", cssVar: "--pos", ink: "#ffffff" },
    { key: "part", label: "Partly African", cssVar: "--part", ink: null },
    { key: "neg", label: "Outside Africa", cssVar: "--neg", ink: "#0b0b0b" },
    { key: "na", label: "Not stated or not yet reviewed", cssVar: "--na", ink: null },
  ];
  const LABELS = {
    leadership: { african_led: "African-led", co_led: "Co-led", external: "Led from outside Africa", unknown: "Unknown" },
    measurement: { in_africa: "Measured in Africa", partly: "Partly measured in Africa", abroad: "Measured outside Africa", unknown: "Not stated in article", not_reviewed: "Not yet reviewed", not_applicable: "No new measurements (computational)" },
    data_custody: { in_africa: "Data held in Africa", partly: "Data partly held in Africa", abroad: "Data held outside Africa", not_deposited: "Not deposited in a repository", unknown: "Unknown", not_reviewed: "Not yet reviewed" },
    funding: { african: "African-funded", mixed: "Mixed African and external funding", external: "Funded from outside Africa", unknown: "Not stated in article", not_reviewed: "Not yet reviewed" },
  };
  const EVIDENCE = { stated: "stated in the article", inferred: "inferred by curator", structured_metadata: "from OpenAlex institution records", not_stated: "not stated in the article", not_reviewed: "not yet reviewed" };
  const OMICS = { proteomics: "Proteomics", metabolomics: "Metabolomics", lipidomics: "Lipidomics", glycomics: "Glycomics", glycoproteomics: "Glycoproteomics", peptidomics: "Peptidomics", metallomics: "Metallomics", genomics: "Genomics", transcriptomics: "Transcriptomics", epigenomics: "Epigenomics", metagenomics: "Metagenomics", other: "Other omics" };
  const ORGS = { human: "Human", animal: "Animal", plant: "Plant", microbe: "Microbe", environmental: "Environmental", food: "Food" };
  const DATA_STATUS = { public_repository: "Public repository", controlled_access: "Controlled access", supplement_only: "Supplementary files only", on_request: "On request from authors", not_available: "Not shared", not_stated: "Not stated", not_reviewed: "Not yet reviewed" };

  const state = { records: [], summary: null, countries: new Map(), config: {}, filters: { q: "", country: "", omics: "", org: "", lead: "", status: "", yearFrom: "", yearTo: "", complete: "" }, facets: {}, methods: null };
  /* Method and data facets. Values come from every record's assays (deposited, curated or text-mined). */
  const FACETS = [
    ["platform", "Platform"], ["instrument_vendor", "Instrument maker"], ["instrument_model", "Instrument model"],
    ["ionization", "Ion source"], ["polarity", "Polarity"], ["separation", "Separation"], ["mass_analyzer", "Mass analyzer"],
    ["acquisition", "Acquisition"], ["quantification", "Quantification"], ["nmr_experiments", "NMR experiments"],
    ["digestion_enzyme", "Digestion enzyme"], ["software", "Software"], ["sample_types", "Sample type"],
    ["data_status", "Data availability"], ["ethics", "Ethics approval"], ["benefit_sharing", "Benefit-sharing permits"],
    ["tags", "How it entered the Atlas"],
  ];
  const ETHICS = {
    in_sample_country: "Approved in a country where samples were collected", outside_sample_country: "Approved only outside the sampling countries",
    approved: "Approved (sampling country not recorded)", not_required: "Not required", not_stated: "Not stated in the article",
    not_reviewed: "Not yet reviewed",
  };
  const BENEFIT = {
    permits_held: "Permits obtained", no_permit_required: "No permit required", not_applicable: "No non-human material collected",
    not_stated: "Not stated in the article", not_reviewed: "Not yet reviewed",
  };
  function facetValues(r, key) {
    if (key === "platform") return [...new Set([...(r.platforms || []), ...((r.facets || {}).platform || [])])];
    if (key === "sample_types") return r.sample_types || [];
    if (key === "data_status") return [r.data.status];
    if (key === "ethics") return [r.indicators.ethics || "not_reviewed"];
    if (key === "benefit_sharing") return [r.indicators.benefit_sharing || "not_reviewed"];
    if (key === "tags") return r.tags && r.tags.length ? r.tags : ["curated"];
    return (r.facets || {})[key] || [];
  }
  function termLabel(field, v) {
    const spec = state.methods && state.methods.fields[field];
    const t = spec && (spec.terms || []).find((x) => x.value === v);
    if (t) return t.label;
    if (field === "data_status") return DATA_STATUS[v] || v;
    if (field === "ethics") return ETHICS[v] || v;
    if (field === "benefit_sharing") return BENEFIT[v] || v;
    if (field === "tags") return ({ "author-submitted": "Deposited by authors", "auto-indexed": "Indexed automatically", curated: "Added by a curator" })[v] || v;
    return String(v).replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
  }
  const $ = (sel) => document.querySelector(sel);
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const darkMode = () => window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const fmtPct = (x) => (x * 100).toFixed(0) + "%";
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const cname = (iso3) => (state.countries.get(iso3) || {}).name || iso3;

  /* Maintenance or news notice from atlas.config.json, shown until its date. */
  function showNotice(cfg) {
    const n = (cfg || {}).notice || {};
    if (!n.text || (n.until && n.until < new Date().toISOString().slice(0, 10))) return;
    const bar = document.createElement("div");
    bar.className = "notice";
    bar.setAttribute("role", "status");
    bar.textContent = n.text;
    document.body.insertBefore(bar, document.body.firstChild);
  }

  /* ------------------------------------------------------------ tooltip */
  const tip = $("#tooltip");
  function showTip(html, event) {
    tip.innerHTML = html;
    tip.classList.add("show");
    moveTip(event);
  }
  function moveTip(event) {
    const pad = 14, w = tip.offsetWidth, h = tip.offsetHeight;
    let x = event.clientX + pad, y = event.clientY + pad;
    if (x + w > window.innerWidth - 8) x = event.clientX - w - pad;
    if (y + h > window.innerHeight - 8) y = event.clientY - h - pad;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }
  function hideTip() { tip.classList.remove("show"); }

  /* -------------------------------------------------------------- tables */
  function tableHTML(headers, rows, numericCols) {
    const num = new Set(numericCols || []);
    return `<table class="data-table"><thead><tr>${headers.map((h, i) => `<th${num.has(i) ? ' class="num"' : ""}>${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c, i) => `<td${num.has(i) ? ' class="num"' : ""}>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  }
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".table-toggle");
    if (!btn) return;
    const box = document.getElementById(btn.dataset.table);
    const open = box.hidden;
    box.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
    btn.textContent = open ? "Hide table" : "Show as table";
  });

  /* --------------------------------------------------------------- stats */
  function share(dim, keys, text) {
    const d = state.summary.groups.all.all.dimensions[dim];
    const n = keys.reduce((acc, k) => acc + (d.counts[k] || 0), 0);
    return { value: d.assessed ? fmtPct(n / d.assessed) : "n/a", label: `${text}, n = ${d.assessed}` };
  }
  function renderStats() {
    const t = state.summary.totals;
    const all = state.summary.groups.all.all;
    const lead = all.dimensions.leadership;
    const ledShare = lead.assessed ? (lead.counts.african_led || 0) / lead.assessed : null;
    const tiles = [
      { value: t.studies, label: "studies in the Atlas" },
      { value: t.countries, label: "African countries represented" },
      { value: t.verified, label: "records verified against full text" },
      { value: ledShare === null ? "n/a" : fmtPct(ledShare), label: `African-led (first and last author), n = ${lead.assessed}` },
      share("measurement", ["in_africa", "partly"], "measured fully or partly in Africa"),
      share("data_custody", ["in_africa", "partly", "abroad"], "with data in a public or controlled repository"),
    ];
    $("#stats").innerHTML = tiles.map((s) => `<div class="stat"><div class="value">${esc(s.value)}</div><div class="label">${esc(s.label)}</div></div>`).join("");
  }

  /* ----------------------------------------------------------------- map */
  function renderMap(geo) {
    const counts = new Map();
    const lead = new Map();
    state.records.forEach((r) => r.atlas_countries.forEach((c) => {
      counts.set(c, (counts.get(c) || 0) + 1);
      if (!lead.has(c)) lead.set(c, {});
      const l = lead.get(c);
      l[r.indicators.leadership] = (l[r.indicators.leadership] || 0) + 1;
    }));
    const ramp = darkMode() ? ["#1757ac", "#2370cd", "#519ced", "#84b9f3", "#cce3fd"] : ["#84b9f3", "#519ced", "#2370cd", "#1757ac", "#0e3d7e"];
    const thresholds = [2, 5, 10, 25];
    const bins = ["1", "2–4", "5–9", "10–24", "25 or more"];
    const color = d3.scaleThreshold().domain(thresholds).range(ramp);
    const W = 560, H = 520;
    const projection = d3.geoMercator().fitExtent([[6, 6], [W - 6, H - 6]], geo);
    const path = d3.geoPath(projection);
    const svg = d3.select("#map").html("").append("svg")
      .attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img")
      .attr("aria-label", `Map of Africa showing the number of Atlas studies per country. ${counts.size} countries have at least one study.`);
    svg.append("g").selectAll("path").data(geo.features).join("path")
      .attr("d", path)
      .attr("fill", (d) => counts.has(d.properties.iso3) ? color(counts.get(d.properties.iso3)) : css("--seq-0"))
      .attr("stroke", css("--surface")).attr("stroke-width", 0.8)
      .style("cursor", (d) => counts.has(d.properties.iso3) ? "pointer" : "default")
      .on("mouseenter", function (event, d) {
        d3.select(this).attr("stroke", css("--ink")).attr("stroke-width", 1.4).raise();
        const iso = d.properties.iso3, n = counts.get(iso) || 0;
        const l = lead.get(iso) || {};
        const rows = n ? Object.entries(LABELS.leadership).filter(([k]) => l[k]).map(([k, v]) => `<div class="row">${esc(v)}<b>${l[k]}</b></div>`).join("") : "";
        showTip(`<strong>${esc(cname(iso))}</strong><div class="row">Studies<b>${n}</b></div>${rows}`, event);
      })
      .on("mousemove", moveTip)
      .on("mouseleave", function () { d3.select(this).attr("stroke", css("--surface")).attr("stroke-width", 0.8); hideTip(); })
      .on("click", (event, d) => {
        if (!counts.has(d.properties.iso3)) return;
        state.filters.country = d.properties.iso3;
        $("#f-country").value = d.properties.iso3;
        renderCatalog();
        document.getElementById("catalog").scrollIntoView();
      });
    $("#map-legend").innerHTML = `<ul class="legend" aria-label="Map legend"><li><span class="swatch" style="background:${css("--seq-0")};border:1px solid var(--border)"></span>None yet</li>${bins.map((b, i) => `<li><span class="swatch" style="background:${ramp[i]}"></span>${b}</li>`).join("")}</ul>`;
    const rows = [...counts.entries()].sort((a, b) => b[1] - a[1] || cname(a[0]).localeCompare(cname(b[0])))
      .map(([iso, n]) => [cname(iso), (state.countries.get(iso) || {}).m49_subregion || "", n]);
    $("#map-table").innerHTML = tableHTML(["Country", "UN subregion", "Studies"], rows, [2]);
  }

  /* ---------------------------------------------------- vertical bar chart */
  function renderYears() {
    const byYear = d3.rollups(state.records, (v) => v.length, (r) => r.year).sort((a, b) => a[0] - b[0]);
    const years = byYear.length ? d3.range(d3.min(byYear, (d) => d[0]), d3.max(byYear, (d) => d[0]) + 1) : [];
    const map = new Map(byYear);
    const data = years.map((y) => ({ year: y, n: map.get(y) || 0 }));
    const W = 520, H = 200, m = { t: 14, r: 8, b: 26, l: 30 };
    const x = d3.scaleBand().domain(data.map((d) => d.year)).range([m.l, W - m.r]).padding(0.25);
    const y = d3.scaleLinear().domain([0, Math.max(1, d3.max(data, (d) => d.n))]).nice().range([H - m.b, m.t]);
    const svg = d3.select("#years").html("").append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img")
      .attr("aria-label", "Bar chart of studies by publication year");
    svg.append("g").selectAll("line").data(y.ticks(4)).join("line")
      .attr("x1", m.l).attr("x2", W - m.r).attr("y1", (d) => y(d)).attr("y2", (d) => y(d))
      .attr("stroke", (d) => d === 0 ? css("--axis") : css("--grid"));
    svg.append("g").selectAll("text").data(y.ticks(4).filter(Number.isInteger)).join("text")
      .attr("x", m.l - 6).attr("y", (d) => y(d)).attr("dy", "0.32em").attr("text-anchor", "end").text((d) => d);
    const step = Math.ceil(data.length / 10);
    svg.append("g").selectAll("text").data(data.filter((d, i) => i % step === 0)).join("text")
      .attr("x", (d) => x(d.year) + x.bandwidth() / 2).attr("y", H - 8).attr("text-anchor", "middle").text((d) => d.year);
    const bw = Math.min(x.bandwidth(), 36);
    svg.append("g").selectAll("path").data(data.filter((d) => d.n > 0)).join("path")
      .attr("d", (d) => roundedTop(x(d.year) + (x.bandwidth() - bw) / 2, y(d.n), bw, y(0) - y(d.n), 4))
      .attr("fill", css("--pos"));
    svg.append("g").selectAll("rect").data(data).join("rect")
      .attr("x", (d) => x(d.year)).attr("width", x.bandwidth()).attr("y", m.t).attr("height", H - m.b - m.t)
      .attr("fill", "transparent")
      .on("mouseenter", (event, d) => showTip(`<strong>${d.year}</strong><div class="row">Studies<b>${d.n}</b></div>`, event))
      .on("mousemove", moveTip).on("mouseleave", hideTip);
    $("#years-table").innerHTML = tableHTML(["Year", "Studies"], data.map((d) => [d.year, d.n]), [1]);
  }

  function roundedTop(x, y, w, h, r) {
    r = Math.min(r, w / 2, h);
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  }
  function roundedRight(x, y, w, h, r) {
    r = Math.min(r, h / 2, w);
    return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`;
  }


  /* -------------------------------------------------------------- explore */
  const PLATFORM_NAMES = { "LC-MS": "LC-MS", "GC-MS": "GC-MS", "CE-MS": "CE-MS", "MALDI-MS": "MALDI-MS", "DI-MS": "Direct infusion MS",
    "IM-MS": "Ion mobility MS", "ICP-MS": "ICP-MS", "ambient-MS": "Ambient MS", NMR: "NMR", "LC-optical": "LC, optical detection",
    "CE-LIF": "CE-LIF", vibrational_spectroscopy: "Infrared or Raman", microarray: "Microarray", mass_cytometry: "Mass cytometry",
    affinity_proteomics: "Affinity panel", gel_based: "Gel-based", sequencing: "Sequencing", computational: "Computational only", other: "Other platform" };
  const DESIGNS = { case_control: "Case-control", cohort: "Cohort", cross_sectional: "Cross-sectional", interventional: "Interventional",
    experimental: "Laboratory experiment", descriptive: "Descriptive profiling", method_development: "Method development", secondary_analysis: "Secondary analysis", other: "Other design" };
  const SOURCES = { "author-submitted": "Deposited by authors", "auto-indexed": "Indexed automatically", curated: "Added by curators" };
  const STATUS_NAMES = { registered: "Registered", indexed: "Indexed", verified: "Verified", withdrawn: "Withdrawn" };
  const MAX_ROWS = 12;
  function groupsOf(r, by) {
    switch (by) {
      case "omics": return r.omics_types.map((k) => OMICS[k] || k);
      case "platform": return (r.platforms || []).map((k) => PLATFORM_NAMES[k] || k);
      case "sample": return (r.sample_types || []).map((k) => termLabel("sample_types", k));
      case "organism": return [ORGS[r.organism_group] || r.organism_group];
      case "design": return [DESIGNS[r.study_design] || "Not stated"];
      case "region": return [...new Set(r.atlas_countries.map((c) => (state.countries.get(c) || {}).m49_subregion || "Unknown"))];
      case "country": return r.atlas_countries.map(cname);
      case "repository": return (r.data.deposits || []).length ? [...new Set(r.data.deposits.map((d) => d.repository === "other" ? (d.name || "Other repository") : d.repository))] : ["No repository"];
      case "funder_country": return (r.funding.countries || []).length ? r.funding.countries.map(cname) : ["Not stated"];
      case "vendor": return ((r.facets || {}).instrument_vendor || []).length ? r.facets.instrument_vendor : ["Not recorded"];
      case "decade": return [r.year ? `${Math.floor(r.year / 10) * 10}s` : "Year unknown"];
      case "source": { const t = r.tags || []; return [SOURCES[t.includes("author-submitted") ? "author-submitted" : t.includes("auto-indexed") ? "auto-indexed" : "curated"]]; }
      case "status": return [STATUS_NAMES[r.status] || r.status];
      default: return [];
    }
  }
  function exploreRows(by, dimKey) {
    const dim = DIMENSIONS.find((d) => d.key === dimKey);
    const m = new Map();
    state.records.forEach((r) => {
      const b = bucketOf(dim, r.indicators[dim.key]);
      groupsOf(r, by).forEach((g) => {
        if (!m.has(g)) m.set(g, { label: g, pos: 0, part: 0, neg: 0, na: 0, n: 0 });
        const row = m.get(g); row[b] += 1; row.n += 1;
      });
    });
    let rows = [...m.values()].sort((a, b) => b.n - a.n || a.label.localeCompare(b.label));
    if (by === "decade") rows.sort((a, b) => a.label.localeCompare(b.label));
    if (rows.length > MAX_ROWS) {
      const rest = rows.slice(MAX_ROWS - 1);
      const other = { label: `Other (${rest.length} groups)`, pos: 0, part: 0, neg: 0, na: 0, n: 0 };
      rest.forEach((r) => ["pos", "part", "neg", "na", "n"].forEach((k) => { other[k] += r[k]; }));
      rows = [...rows.slice(0, MAX_ROWS - 1), other];
    }
    return { dim, rows };
  }
  function renderExplore() {
    const by = $("#ex-by").value;
    const dimKey = (document.querySelector('input[name="ex-dim"]:checked') || {}).value || "leadership";
    const { dim, rows } = exploreRows(by, dimKey);
    const byLabel = $("#ex-by").selectedOptions[0].textContent;
    $("#ex-title").textContent = `${dim.name} by ${byLabel.toLowerCase()}`;
    const multi = ["omics", "platform", "sample", "country", "repository", "funder_country", "vendor", "region"].includes(by);
    $("#ex-sub").textContent = `${state.records.length} studies.${multi ? " A study in several groups is counted in each." : ""} Bar length is the number of studies; colour shows ${dim.name.toLowerCase()}.`;
    const colors = Object.fromEntries(BUCKETS.map((b) => [b.key, css(b.cssVar)]));
    const names = { pos: LABELS[dim.key][dim.pos[0]], part: LABELS[dim.key][dim.part[0]], neg: dim.key === "data_custody" ? "Outside Africa or not deposited" : LABELS[dim.key][dim.neg[0]], na: "Not stated or not yet reviewed" };
    $("#ex-legend").innerHTML = BUCKETS.map((b) => `<li><span class="swatch" style="background:${colors[b.key]}"></span>${esc(names[b.key])}</li>`).join("");
    const W = Math.max(340, Math.round($("#ex-chart").clientWidth || 760)), rowH = 30, m = { t: 4, r: 44, b: 4, l: W < 520 ? 130 : 190 };
    const H = m.t + m.b + rowH * Math.max(rows.length, 1);
    const x = d3.scaleLinear().domain([0, Math.max(1, d3.max(rows, (d) => d.n) || 1)]).range([m.l, W - m.r]);
    const svg = d3.select("#ex-chart").html("").append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img")
      .attr("aria-label", `Stacked bar chart of ${dim.name.toLowerCase()} by ${byLabel.toLowerCase()}`);
    if (!rows.length) { svg.append("text").attr("x", m.l).attr("y", 20).text("No studies yet."); return; }
    rows.forEach((row, i) => {
      const g = svg.append("g").attr("transform", `translate(0,${m.t + i * rowH})`);
      g.append("text").attr("x", m.l - 10).attr("y", rowH / 2).attr("dy", "0.32em").attr("text-anchor", "end")
        .style("fill", "var(--ink)").style("font-size", "13px").text(row.label.length > (W < 520 ? 18 : 28) ? row.label.slice(0, W < 520 ? 17 : 27) + "…" : row.label)
        .append("title").text(row.label);
      let acc = 0;
      const segs = BUCKETS.map((b) => { const s = { b, v: row[b.key], x0: acc }; acc += row[b.key]; return s; }).filter((s) => s.v > 0);
      segs.forEach((s, j) => {
        const gap = j < segs.length - 1 ? 2 : 0;
        const x0 = x(s.x0), w = Math.max(1, x(s.x0 + s.v) - x(s.x0) - gap);
        g.append("path").attr("d", segPath(x0, 6, w, rowH - 12, 4, j === 0, j === segs.length - 1)).attr("fill", colors[s.b.key])
          .attr("opacity", 0).transition().duration(350).delay(i * 25).attr("opacity", 1);
        g.append("rect").attr("x", x0).attr("y", 0).attr("width", w + gap).attr("height", rowH).attr("fill", "transparent")
          .on("mouseenter", (event) => showTip(`<strong>${esc(row.label)}</strong><div class="row">${esc(names[s.b.key])}<b>${s.v}</b></div><div class="row">Share of this group<b>${fmtPct(s.v / row.n)}</b></div><div class="row">Studies in group<b>${row.n}</b></div>`, event))
          .on("mousemove", moveTip).on("mouseleave", hideTip);
      });
      g.append("text").attr("class", "value-label").attr("x", x(row.n) + 6).attr("y", rowH / 2).attr("dy", "0.32em").text(row.n);
    });
    $("#ex-table").innerHTML = tableHTML([byLabel, ...BUCKETS.map((b) => names[b.key]), "Studies"],
      rows.map((r) => [r.label, ...BUCKETS.map((b) => r[b.key]), r.n]), [1, 2, 3, 4, 5]);
    renderTrend(dim, names, colors);
  }
  function renderTrend(dim, names, colors) {
    const recs = state.records.filter((r) => r.year);
    $("#trend-title").textContent = `${dim.name} over time`;
    if (!recs.length) { d3.select("#trend").html(""); $("#trend-sub").textContent = "No dated studies yet."; return; }
    const lo = d3.min(recs, (r) => r.year), hi = d3.max(recs, (r) => r.year);
    const step = hi - lo > 60 ? 10 : hi - lo > 25 ? 5 : 1;
    const start = Math.floor(lo / step) * step;
    const bins = d3.range(start, hi + 1, step).map((y) => ({ y, label: step === 1 ? String(y) : `${y}–${y + step - 1}`, pos: 0, part: 0, neg: 0, na: 0, n: 0 }));
    recs.forEach((r) => { const b = bins[Math.floor((r.year - start) / step)]; b[bucketOf(dim, r.indicators[dim.key])] += 1; b.n += 1; });
    $("#trend-sub").textContent = `Studies per ${step === 1 ? "year" : step + "-year period"} by publication year, coloured by ${dim.name.toLowerCase()}. Hover a bar for counts.`;
    const W = Math.max(340, Math.round($("#trend").clientWidth || 760)), H = 220, m = { t: 12, r: 8, b: 28, l: 34 };
    const x = d3.scaleBand().domain(bins.map((b) => b.label)).range([m.l, W - m.r]).padding(0.2);
    const y = d3.scaleLinear().domain([0, Math.max(1, d3.max(bins, (b) => b.n))]).nice().range([H - m.b, m.t]);
    const svg = d3.select("#trend").html("").append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img")
      .attr("aria-label", `Stacked columns of studies over time by ${dim.name.toLowerCase()}`);
    svg.append("g").selectAll("line").data(y.ticks(4)).join("line").attr("x1", m.l).attr("x2", W - m.r)
      .attr("y1", (d) => y(d)).attr("y2", (d) => y(d)).attr("stroke", (d) => d === 0 ? css("--axis") : css("--grid"));
    svg.append("g").selectAll("text").data(y.ticks(4).filter(Number.isInteger)).join("text")
      .attr("x", m.l - 6).attr("y", (d) => y(d)).attr("dy", "0.32em").attr("text-anchor", "end").text((d) => d);
    const every = Math.ceil(bins.length / 12);
    svg.append("g").selectAll("text").data(bins.filter((b, i) => i % every === 0)).join("text")
      .attr("x", (b) => x(b.label) + x.bandwidth() / 2).attr("y", H - 8).attr("text-anchor", "middle").text((b) => step === 1 ? b.label : b.y);
    const bw = Math.min(x.bandwidth(), 40);
    bins.forEach((b) => {
      let acc = 0;
      const segs = ["pos", "part", "neg", "na"].map((k) => { const s = { k, v: b[k], y0: acc }; acc += b[k]; return s; }).filter((s) => s.v > 0);
      segs.forEach((s, j) => {
        const top = j === segs.length - 1;
        const y1 = y(s.y0 + s.v), y0 = y(s.y0) - (j > 0 ? 2 : 0);
        const x0 = x(b.label) + (x.bandwidth() - bw) / 2;
        svg.append("path").attr("d", top ? roundedTop(x0, y1, bw, Math.max(1, y0 - y1), 4) : `M${x0},${y1}H${x0 + bw}V${y0}H${x0}Z`).attr("fill", colors[s.k]);
      });
      svg.append("rect").attr("x", x(b.label)).attr("width", x.bandwidth()).attr("y", m.t).attr("height", H - m.b - m.t).attr("fill", "transparent")
        .on("mouseenter", (event) => showTip(`<strong>${esc(b.label)}</strong>${["pos", "part", "neg", "na"].filter((k) => b[k]).map((k) => `<div class="row">${esc(names[k])}<b>${b[k]}</b></div>`).join("")}<div class="row">All studies<b>${b.n}</b></div>`, event))
        .on("mousemove", moveTip).on("mouseleave", hideTip);
    });
    $("#trend-table").innerHTML = tableHTML(["Period", ...BUCKETS.map((bk) => names[bk.key]), "Studies"],
      bins.filter((b) => b.n).map((b) => [b.label, b.pos, b.part, b.neg, b.na, b.n]), [1, 2, 3, 4, 5]);
  }

  /* --------------------------------------------------------- contribution */
  function renderReach() {
    const R = (state.summary || {}).reach || {};
    const t = state.summary.totals;
    const items = [
      [t.studies, "studies indexed"], [t.author_deposits, "studies deposited by authors"], [t.distinct_depositors, "distinct depositors"],
      [R.literature_mentions, "articles that mention the Atlas"], [R.repo_visitors_14d, "repository visitors, last 14 days"],
      [R.zenodo_downloads, "downloads of archived releases"], [R.release_downloads, "release file downloads"],
    ].map(([v, l]) => [v && typeof v === "object" ? v.value : v, l]).filter(([v]) => v !== undefined && v !== null);
    $("#reach").innerHTML = items.map(([v, l]) => `<div class="stat"><div class="value">${esc(Number(v).toLocaleString())}</div><div class="label">${esc(l)}</div></div>`).join("");
  }
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  function renderContribution() {
    const R = state.records;
    const africa = new Set(state.countries.keys());
    const isAfr = (cs) => (cs || []).length && cs.every((c) => africa.has(c));
    const count = (arr) => [...arr.reduce((m, k) => m.set(k, (m.get(k) || 0) + 1), new Map())].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const institutions = new Set(), orgs = new Set(), samples = new Set(), plats = new Set();
    R.forEach((r) => {
      const a = r.authorship || {};
      [a.first_author, a.senior_author, ...(a.corresponding_authors || [])].forEach((p) => { if (p && p.institution && isAfr(p.countries)) institutions.add(p.institution); });
      (r.organisms || []).forEach((o) => orgs.add(o.name)); (r.sample_types || []).forEach((s) => samples.add(s)); (r.platforms || []).forEach((p) => plats.add(p));
    });
    const tiles = [
      [institutions.size, "African institutions leading or corresponding"], [orgs.size, "species and materials studied"],
      [samples.size, "sample types"], [plats.size, "analytical platforms"],
      [(state.facilities || []).length, "facilities in the directory"],
    ];
    $("#breadth").innerHTML = tiles.map(([v, l]) => `<div class="stat"><div class="value">${v}</div><div class="label">${esc(l)}${l.startsWith("facilities") ? ' · <a href="facilities.html">view</a>' : ""}</div></div>`).join("");
    // One name per organisation: the ROR name when the printed name has been matched, so spellings are counted together.
    const orgName = (r, role, name) => { const o = (r.organisations || []).find((x) => x.role === role && x.name === name && x.ror); return o ? (o.ror_name || name) : name; };
    const facilities = count(R.filter((r) => isAfr(r.measurement && r.measurement.countries)).flatMap((r) => [...new Set((r.measurement.facilities || []).map((f) => orgName(r, "facility", f)))]));
    const leadInst = count(R.flatMap((r) => { const a = r.authorship || {}; return [...new Set([["first_author", a.first_author], ["senior_author", a.senior_author]].filter(([, p]) => p && p.institution && isAfr(p.countries)).map(([role, p]) => orgName(r, role, p.institution)))]; }));
    const methods = R.filter((r) => r.study_design === "method_development" && ["african_led", "co_led"].includes(r.indicators.leadership));
    const repos = count(R.flatMap((r) => (r.data.deposits || []).filter((d) => africa.has(d.operator_country || (state.repoCountry || {})[d.repository])).map((d) => d.name || d.repository)));
    const funders = count(R.flatMap((r) => (r.funding.countries || []).filter((c) => africa.has(c)).map(cname)));
    const list = (rows, unit) => rows.length ? `<ol class="rank">${rows.slice(0, 8).map(([k, n]) => `<li><span>${esc(k)}</span><b>${n}</b></li>`).join("")}</ol>${rows.length > 8 ? `<p class="note">and ${rows.length - 8} more</p>` : ""}` : `<p class="note">None recorded yet. ${unit}</p>`;
    const cards = [
      ["Measured on African instruments", `${plural(R.filter((r) => ["in_africa", "partly"].includes(r.indicators.measurement)).length, "study", "studies")} measured fully or partly in Africa.`, list(facilities, "Deposits that name the facility add it here.")],
      ["Led from African institutions", `${R.filter((r) => r.indicators.leadership === "african_led").length} African-led and ${plural(R.filter((r) => r.indicators.leadership === "co_led").length, "co-led study", "co-led studies")}.`, list(leadInst, "")],
      ["Methods developed in Africa", `${plural(methods.length, "method-development study", "method-development studies")} with African leadership.`, methods.length ? `<ul class="rank plain">${methods.slice(0, 8).map((r) => `<li><a href="s/${esc(r.id)}.html">${esc(r.title)}</a></li>`).join("")}</ul>` : `<p class="note">None recorded yet. New methods, protocols and validated workflows from African laboratories appear here.</p>`],
      ["Data kept in Africa", `${plural(R.filter((r) => ["in_africa", "partly"].includes(r.indicators.data_custody)).length, "study", "studies")} with data in an African-operated repository.`, list(repos, "African repositories used by deposits appear here.")],
      ["African funding", `${plural(R.filter((r) => ["african", "mixed"].includes(r.indicators.funding)).length, "study", "studies")} funded fully or partly from Africa.`, list(funders, "")],
    ];
    $("#contrib-cards").innerHTML = cards.map(([h, sub, body]) => `<div class="card"><h3>${esc(h)}</h3><p class="sub">${esc(sub)}</p>${body}</div>`).join("");
  }

  /* -------------------------------------------------- horizontal bar chart */
  function renderOmics() {
    const counts = Object.keys(OMICS).map((k) => ({ key: k, label: OMICS[k], n: state.records.filter((r) => r.omics_types.includes(k)).length }))
      .filter((d) => d.n > 0).sort((a, b) => b.n - a.n);
    const W = 520, rowH = 30, m = { t: 4, r: 40, b: 4, l: 120 };
    const H = m.t + m.b + rowH * counts.length;
    const x = d3.scaleLinear().domain([0, Math.max(1, d3.max(counts, (d) => d.n))]).range([m.l, W - m.r]);
    const svg = d3.select("#omics").html("").append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img")
      .attr("aria-label", "Bar chart of studies by omics type");
    const g = svg.append("g").selectAll("g").data(counts).join("g").attr("transform", (d, i) => `translate(0,${m.t + i * rowH})`);
    g.append("text").attr("x", m.l - 8).attr("y", rowH / 2).attr("dy", "0.32em").attr("text-anchor", "end").text((d) => d.label);
    g.append("line").attr("x1", m.l).attr("x2", m.l).attr("y1", 4).attr("y2", rowH - 4).attr("stroke", css("--axis"));
    g.append("path").attr("d", (d) => roundedRight(m.l, 7, x(d.n) - m.l, rowH - 14, 4)).attr("fill", css("--pos"));
    g.append("text").attr("class", "value-label").attr("x", (d) => x(d.n) + 6).attr("y", rowH / 2).attr("dy", "0.32em").text((d) => d.n);
    g.append("rect").attr("x", 0).attr("width", W).attr("height", rowH).attr("fill", "transparent")
      .on("mouseenter", (event, d) => showTip(`<strong>${esc(d.label)}</strong><div class="row">Studies<b>${d.n}</b></div><div class="row">Share of all studies<b>${fmtPct(d.n / state.records.length)}</b></div>`, event))
      .on("mousemove", moveTip).on("mouseleave", hideTip);
    $("#omics-table").innerHTML = tableHTML(["Omics type", "Studies"], counts.map((d) => [d.label, d.n]), [1]);
  }

  /* ----------------------------------------------------- ownership chart */
  function bucketOf(dim, value) {
    if (dim.pos.includes(value)) return "pos";
    if (dim.part.includes(value)) return "part";
    if (dim.neg.includes(value)) return "neg";
    return "na";
  }
  function renderOwnership() {
    const n = state.records.length;
    const rows = DIMENSIONS.map((dim) => {
      const c = { pos: 0, part: 0, neg: 0, na: 0 };
      state.records.forEach((r) => { c[bucketOf(dim, r.indicators[dim.key])] += 1; });
      return { dim, c };
    });
    const colors = Object.fromEntries(BUCKETS.map((b) => [b.key, css(b.cssVar)]));
    $("#own-legend").innerHTML = BUCKETS.map((b) => `<li><span class="swatch" style="background:${colors[b.key]}"></span>${b.label}</li>`).join("");
    const W = 760, rowH = 46, m = { t: 6, r: 8, b: 6, l: 112 };
    const H = m.t + m.b + rowH * rows.length;
    const x = d3.scaleLinear().domain([0, n || 1]).range([m.l, W - m.r]);
    const svg = d3.select("#own").html("").append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img")
      .attr("aria-label", "Stacked bars showing, for each ownership dimension, the share of studies that are African, partly African, outside Africa, or not assessed");
    rows.forEach((row, i) => {
      const g = svg.append("g").attr("transform", `translate(0,${m.t + i * rowH})`);
      g.append("text").attr("x", m.l - 10).attr("y", rowH / 2).attr("dy", "0.32em").attr("text-anchor", "end")
        .style("fill", "var(--ink)").style("font-size", "13px").text(row.dim.name);
      let acc = 0;
      const segs = BUCKETS.map((b) => { const s = { b, v: row.c[b.key], x0: acc }; acc += row.c[b.key]; return s; }).filter((s) => s.v > 0);
      segs.forEach((s, j) => {
        const gap = j < segs.length - 1 ? 2 : 0;
        const x0 = x(s.x0), w = Math.max(0, x(s.x0 + s.v) - x(s.x0) - gap);
        const first = j === 0, last = j === segs.length - 1;
        g.append("path").attr("d", segPath(x0, 8, w, rowH - 16, 4, first, last)).attr("fill", colors[s.b.key])
          .on("mouseenter", (event) => showTip(`<strong>${esc(row.dim.name)}: ${esc(s.b.label)}</strong><div class="row">Studies<b>${s.v}</b></div><div class="row">Share<b>${fmtPct(s.v / n)}</b></div>`, event))
          .on("mousemove", moveTip).on("mouseleave", hideTip);
        if (w >= 44) {
          const ink = s.b.ink || (darkMode() ? "#ffffff" : "#0b0b0b");
          g.append("text").attr("x", x0 + w / 2).attr("y", rowH / 2).attr("dy", "0.32em").attr("text-anchor", "middle")
            .style("fill", ink).style("font-size", "12px").style("font-weight", "600").style("pointer-events", "none")
            .text(fmtPct(s.v / n));
        }
      });
    });
    $("#own-sub").textContent = `All ${n} studies. Percentages are of all studies, including those not yet assessed.`;
    $("#own-table").innerHTML = tableHTML(["Dimension", ...BUCKETS.map((b) => b.label)],
      rows.map((r) => [r.dim.name, ...BUCKETS.map((b) => `${r.c[b.key]} (${fmtPct(r.c[b.key] / (n || 1))})`)]), [1, 2, 3, 4]);
    const all = state.summary.groups.all.all;
    const minA = state.summary.osi_min_assessed;
    const parts = DIMENSIONS.map((d) => `${d.name.toLowerCase()} ${all.dimensions[d.key].assessed}`).join(", ");
    const ver = (state.summary.groups.status || {}).verified;
    const verText = ver ? ` Verified records only: leadership ${ver.dimensions.leadership.score ?? "n/a"}, measurement ${ver.dimensions.measurement.score ?? "n/a"}, data custody ${ver.dimensions.data_custody.score ?? "n/a"}, funding ${ver.dimensions.funding.score ?? "n/a"} (scores out of 100; n = ${ver.n_studies}).` : "";
    $("#osi-note").textContent = (all.osi_publishable
      ? `Omics Sovereignty Index for all studies: ${all.osi} out of 100 (assessed studies: ${parts}).`
      : `The Omics Sovereignty Index is published once every dimension has at least ${minA} assessed studies. Assessed so far: ${parts}.`) + verText;
  }
  function segPath(x, y, w, h, r, roundLeft, roundRight) {
    const rl = roundLeft ? Math.min(r, w / 2, h / 2) : 0, rr = roundRight ? Math.min(r, w / 2, h / 2) : 0;
    return `M${x + rl},${y}H${x + w - rr}${rr ? `Q${x + w},${y} ${x + w},${y + rr}` : ""}V${y + h - rr}${rr ? `Q${x + w},${y + h} ${x + w - rr},${y + h}` : ""}H${x + rl}${rl ? `Q${x},${y + h} ${x},${y + h - rl}` : ""}V${y + rl}${rl ? `Q${x},${y} ${x + rl},${y}` : ""}Z`;
  }

  /* ------------------------------------------------------------- catalog */
  function setupFilters() {
    const used = [...new Set(state.records.flatMap((r) => r.atlas_countries))].sort((a, b) => cname(a).localeCompare(cname(b)));
    $("#f-country").insertAdjacentHTML("beforeend", used.map((c) => `<option value="${c}">${esc(cname(c))}</option>`).join(""));
    $("#f-omics").insertAdjacentHTML("beforeend", Object.entries(OMICS).map(([k, v]) => `<option value="${k}">${v}</option>`).join(""));
    $("#f-org").insertAdjacentHTML("beforeend", Object.entries(ORGS).map(([k, v]) => `<option value="${k}">${v}</option>`).join(""));
    $("#f-lead").insertAdjacentHTML("beforeend", Object.entries(LABELS.leadership).map(([k, v]) => `<option value="${k}">${v}</option>`).join(""));
    const bind = (id, key, ev) => $(id).addEventListener(ev || "change", (e) => { state.filters[key] = e.target.value; renderCatalog(); });
    bind("#q", "q", "input"); bind("#f-country", "country"); bind("#f-omics", "omics"); bind("#f-org", "org"); bind("#f-lead", "lead"); bind("#f-status", "status");
    bind("#f-year-from", "yearFrom", "input"); bind("#f-year-to", "yearTo", "input"); bind("#f-complete", "complete");
    const box = $("#facet-filters");
    for (const [key, name] of FACETS) {
      const counts = new Map();
      state.records.forEach((r) => facetValues(r, key).forEach((v) => counts.set(v, (counts.get(v) || 0) + 1)));
      if (!counts.size) continue;
      const opts = [...counts].sort((a, b) => termLabel(key, a[0]).localeCompare(termLabel(key, b[0])))
        .map(([v, n]) => `<option value="${esc(v)}">${esc(termLabel(key, v))} (${n})</option>`).join("");
      box.insertAdjacentHTML("beforeend", `<label class="facet"><span>${name}</span><select data-facet="${key}"><option value="">Any</option>${opts}</select></label>`);
    }
    box.addEventListener("change", (e) => {
      const k = e.target.dataset.facet;
      if (!k) return;
      if (e.target.value) state.facets[k] = e.target.value; else delete state.facets[k];
      renderCatalog();
    });
    $("#f-reset").addEventListener("click", () => {
      Object.keys(state.filters).forEach((k) => { state.filters[k] = ""; });
      state.facets = {};
      document.querySelectorAll(".filters select, .filters input, #facet-filters select").forEach((n) => { n.value = ""; });
      renderCatalog();
    });
  }
  function matches(r) {
    const f = state.filters;
    if (f.country && !r.atlas_countries.includes(f.country)) return false;
    if (f.omics && !r.omics_types.includes(f.omics)) return false;
    if (f.org && r.organism_group !== f.org) return false;
    if (f.lead && r.indicators.leadership !== f.lead) return false;
    if (f.status && r.status !== f.status) return false;
    if (f.yearFrom && !(r.year >= Number(f.yearFrom))) return false;
    if (f.yearTo && !(r.year <= Number(f.yearTo))) return false;
    if (f.complete && !((r.completeness || {}).percent >= Number(f.complete))) return false;
    for (const [k, v] of Object.entries(state.facets)) if (!facetValues(r, k).includes(v)) return false;
    if (f.q) {
      const a = r.authorship;
      const hay = r._hay || (r._hay = searchText(r));
      if (!f.q.toLowerCase().split(/\s+/).filter(Boolean).every((t) => hay.includes(t))) return false;
    }
    return true;
  }
  function dotChip(dimKey, value) {
    const dim = DIMENSIONS.find((d) => d.key === dimKey);
    const b = BUCKETS.find((x) => x.key === bucketOf(dim, value));
    return `<span class="chip" title="${esc(dim.name)}"><span class="dot" style="background:${css(b.cssVar)}"></span>${esc(LABELS[dimKey][value] || value)}</span>`;
  }
  /* The feed link follows the country and omics filters (feeds are built for every combination that has studies). */
  function updateFollow() {
    const a = $("#f-follow");
    if (!a) return;
    const idx = state.feeds || {};
    const c = state.filters.country, o = state.filters.omics;
    let key = "all", label = "all studies";
    if (c && o && idx[`c/${c}-${o}`]) { key = `c/${c}-${o}`; label = `${OMICS[o]}, ${cname(c)}`; }
    else if (c && idx[`c/${c}`]) { key = `c/${c}`; label = cname(c); }
    else if (o && idx[`o/${o}`]) { key = `o/${o}`; label = OMICS[o]; }
    a.href = `feeds/${key}.xml`;
    $("#follow-scope").textContent = label;
  }

  function renderCatalog() {
    updateFollow();
    const list = state.records.filter(matches).sort((a, b) => b.year - a.year || a.title.localeCompare(b.title));
    $("#count").textContent = `${list.length} of ${state.records.length} studies`;
    $("#records").innerHTML = list.length ? list.map((r) => `
      <button class="record" data-id="${r.id}" aria-haspopup="dialog">
        <span class="title">${esc(r.title)}</span>
        <span class="meta">${esc(r.journal || "")} ${r.year} · ${esc(r.atlas_countries.map(cname).join(", "))} · ${esc(r.omics_types.map((o) => OMICS[o]).join(", "))} · <span class="badge ${r.status}">${r.status}</span></span>
        <span class="chips">${DIMENSIONS.map((d) => dotChip(d.key, r.indicators[d.key])).join("")}</span>
      </button>`).join("") : `<p class="empty">No studies match these filters.</p>`;
  }
  $("#records").addEventListener("click", (e) => {
    const card = e.target.closest(".record");
    if (card) openDetail(card.dataset.id);
  });

  /* -------------------------------------------------------------- detail */
  function people(list) { return (list || []).map((p) => `${esc(p.name)}${p.institution ? `, ${esc(p.institution)}` : ""} (${(p.countries || []).map(cname).map(esc).join(" / ") || "country unknown"})`).join("<br>"); }
  function ev(block) { return `<div class="evidence">Evidence: ${esc(EVIDENCE[block.evidence] || block.evidence)}${block.note ? `. ${esc(block.note)}` : ""}</div>`; }
  /* Every value in the record is searchable: IDs, DOI, accessions, people, institutions, funders,
     organisms, sites, methods and notes, plus the readable labels of coded values and country names. */
  function searchText(r) {
    const out = [];
    const walk = (v, key) => {
      if (v === null || v === undefined || key === "_hay") return;
      if (Array.isArray(v)) { v.forEach((x) => walk(x, key)); return; }
      if (typeof v === "object") { Object.entries(v).forEach(([k, x]) => walk(x, k)); return; }
      const str = String(v);
      out.push(str);
      if (/^[A-Z]{3}$/.test(str)) out.push(cname(str));
      if (key && state.methods && state.methods.fields[key]) out.push(termLabel(key, str));
      if (key === "omics_type" || key === "omics_types") out.push(OMICS[str] || "");
    };
    walk(r, "");
    return out.join(" ").toLowerCase();
  }
  function assaysHtml(r) {
    const skip = new Set(["omics_type", "platform", "evidence", "label"]);
    if (!(r.assays || []).length) return "Not yet recorded";
    return r.assays.map((x, i) => {
      const head = `<strong>${esc(x.label || `Assay ${i + 1}`)}</strong>: ${esc(OMICS[x.omics_type] || x.omics_type_other || x.omics_type)}, ${esc(x.platform === "other" ? x.platform_other || "other" : x.platform)}`;
      const rows = Object.entries(x).filter(([k]) => !skip.has(k) && !k.endsWith("_other")).map(([k, v]) => {
        const spec = state.methods && state.methods.fields[k];
        const show = (Array.isArray(v) ? v : [v]).map((y) => (y === "other" && x[`${k}_other`]) ? x[`${k}_other`] : termLabel(k, y)).join(", ");
        return `${esc(spec ? spec.question : k)}: ${esc(show)}`;
      });
      const evd = x.evidence === "inferred" ? " (extracted automatically from the article; not yet checked)" : "";
      return `<div class="assay-detail">${head}${evd}<br>${rows.join("<br>")}</div>`;
    }).join("");
  }
  /* Ways to improve a record (same wording as the permanent page). contact.js fills in the addresses. */
  function improveHtml(r) {
    const base = (state.config.site_url || "").replace(/\/$/, "");
    const url = base ? `${base}/s/${r.id}.html` : `s/${r.id}.html`;
    const name = state.config.name || "African Omics Atlas";
    const nl = "\\n";
    const corr = [`Record: ${r.id} (${url})`, "Field to change (for example omics type, platform, sample origin, an author's country, a dataset):",
      "Current value:", "Suggested value:", "Evidence (section, table or figure of the article, or a data accession):", "Your name and affiliation (optional):", ""].join(nl);
    const auth = [`Record: ${r.id} (${url})`, "Your name, ORCID and role in the study (first, last or corresponding author):",
      "What to confirm, correct or add (for example data accession, facility, funder, sample origin, ethics approval):", ""].join(nl);
    const invite = ["Hello,", "", `Your study "${(r.title || "").slice(0, 150)}" is listed in the ${name}, an open catalog of omics research involving Africa:`, url, "",
      "Authors can confirm or complete the record from that page.", "", "Best regards,", ""].join(nl);
    return `<h3>Improve this record</h3><ul class="improve">
      <li data-needs-contact hidden><a href="#" data-mail-subject="Correction: ${esc(r.id)}" data-mail-body="${esc(corr)}">Suggest a correction or a better category</a>. Say what should change and where the article shows it. A curator checks every suggestion against the article before the record changes.</li>
      <li data-needs-contact hidden><a href="#" data-mail-subject="Author update: ${esc(r.id)}" data-mail-body="${esc(auth)}">Are you an author? Confirm or complete this record</a>. Write from your institutional address or include your ORCID. A curator checks the details before they are added, and the change appears in the record history.</li>
      <li><a href="#" data-invite-subject="Your study is in the ${esc(name)} (${esc(r.id)})" data-invite-body="${esc(invite)}">Know the authors? Tell them about this record</a>. This opens an email that you address yourself.</li>
    </ul>`;
  }

  function openDetail(id) {
    const r = (state.all || state.records).find((x) => x.id === id);
    if (!r) return;
    if (!r.indicators) { window.location.href = `s/${encodeURIComponent(id)}.html`; return; }
    const ids = r.identifiers, a = r.authorship;
    const links = [ids.doi && `<a href="https://doi.org/${esc(ids.doi)}" target="_blank" rel="noopener">DOI ${esc(ids.doi)}</a>`,
      ids.pmid && `<a href="https://pubmed.ncbi.nlm.nih.gov/${esc(ids.pmid)}/" target="_blank" rel="noopener">PubMed ${esc(ids.pmid)}</a>`].filter(Boolean).join(" · ");
    const deposits = (r.data.deposits || []).map((d) => `${esc(d.repository)}: ${esc(d.accession)}`).join("<br>") || "None";
    $("#detail-body").innerHTML = `
      <button class="dialog-close" id="detail-close">Close</button>
      <p class="meta" style="color:var(--ink-2);margin:0 0 6px">${esc(r.id)} · <span class="badge ${r.status}">${r.status}</span></p>
      <h3 id="detail-title">${esc(r.title)}</h3>
      <p style="margin:0;color:var(--ink-2)">${esc(r.journal || "")} ${r.year}. ${links}</p>
      <div class="ownership">${DIMENSIONS.map((d) => {
        const b = BUCKETS.find((x) => x.key === bucketOf(d, r.indicators[d.key]));
        return `<div class="own"><span class="k">${d.name}</span><span class="v"><span class="swatch" style="background:${css(b.cssVar)}"></span>${esc(LABELS[d.key][r.indicators[d.key]])}</span></div>`;
      }).join("")}</div>
      <dl class="dl">
        <dt>Omics</dt><dd>${esc(r.omics_types.map((o) => OMICS[o]).join(", "))}; ${esc(r.platforms.join(", "))}</dd>
        <dt>Topic</dt><dd>${esc(r.topic || "")}</dd>
        ${(r.sample_origin || {}).material_origin ? `<dt>Material of African origin</dt><dd>${esc(r.sample_origin.material_origin.description)} (from ${r.sample_origin.material_origin.countries.map(cname).map(esc).join(", ")})</dd>` : ""}
        ${(r.keywords || []).length ? `<dt>Keywords</dt><dd>${esc(r.keywords.join(", "))}</dd>` : ""}
        ${r.additional_information ? `<dt>About the study</dt><dd>${r.additional_information.split("\n").filter((x) => x.trim()).map((x) => `<p>${esc(x)}</p>`).join("")}</dd>` : ""}
        ${(r.related || []).length ? `<dt>Related outputs</dt><dd>${r.related.map((x) => `${esc(x.relation.replace(/_/g, " "))}: ${esc(x.identifier)}`).join("<br>")}</dd>` : ""}
        <dt>Organisms</dt><dd>${esc((r.organisms || []).map((o) => o.name).join(", ") || ORGS[r.organism_group])}</dd>
        <dt>Samples</dt><dd>${esc((r.sample_types || []).map((t) => t.replace(/_/g, " ")).join(", ").replace(/^./, (c) => c.toUpperCase()))}${r.sample_size && r.sample_size.detail ? `. ${esc(r.sample_size.detail)}` : ""}</dd>
        <dt>Sample origin</dt><dd>${esc(r.sample_origin.countries.map(cname).join(", ") || "Not stated")}${(r.sample_origin.sites || []).length ? `<br>${esc(r.sample_origin.sites.join("; "))}` : ""}${ev(r.sample_origin)}</dd>
        <dt>First author</dt><dd>${people([a.first_author])}</dd>
        <dt>Last author</dt><dd>${people([a.senior_author])}</dd>
        <dt>Corresponding</dt><dd>${people(a.corresponding_authors) || "Not recorded"}${ev(a)}</dd>
        <dt>Measured in</dt><dd>${esc(r.measurement.countries.map(cname).join(", ") || "Not stated")}${(r.measurement.facilities || []).length ? `<br>${esc(r.measurement.facilities.join("; "))}` : ""}${ev(r.measurement)}</dd>
        <dt>Data</dt><dd>${esc(DATA_STATUS[r.data.status] || r.data.status)}<br>${deposits}${ev(r.data)}</dd>
        <dt>Funding</dt><dd>${esc(r.funding.countries.map(cname).join(", ") || "Not stated")}${(r.funding.funders || []).length ? `<br>${esc(r.funding.funders.join("; "))}` : ""}${ev(r.funding)}</dd>
        <dt>Methods</dt><dd>${assaysHtml(r)}</dd>
        <dt>Completeness</dt><dd>${(r.completeness || {}).percent ?? "?"}% of the reporting checklist filled</dd>
        <dt>Curation</dt><dd>Created ${esc(r.provenance.created)}${r.provenance.last_reviewed ? `, last reviewed ${esc(r.provenance.last_reviewed)}` : ""}. Source: ${esc(r.provenance.source.replace(/_/g, " "))}.</dd>
      </dl>
      <p class="note"><a href="s/${esc(r.id)}.html">Permanent page for ${esc(r.id)}</a> (cite this, and use it in data availability statements).</p>
      ${improveHtml(r)}`;
    if (window.aoaContact) window.aoaContact($("#detail-body") || document);
    const dlg = $("#detail");
    dlg.showModal();
    $("#detail-close").addEventListener("click", () => dlg.close());
  }
  $("#detail").addEventListener("click", (e) => { if (e.target.id === "detail") e.target.close(); });

  /* ---------------------------------------------------------------- boot */
  async function boot() {
    try {
      const [atlas, summary, countries, geo, config, methodsVocab, reposVocab, facilitiesData, feeds] = await Promise.all([
        fetch("data/atlas.json").then((r) => r.json()),
        fetch("data/summary.json").then((r) => r.json()),
        fetch("data/countries.json").then((r) => r.json()),
        fetch("vendor/africa.geo.json").then((r) => r.json()),
        fetch("data/config.json").then((r) => r.ok ? r.json() : {}).catch(() => ({})),
        fetch("data/vocab-methods.json").then((r) => r.ok ? r.json() : null).catch(() => null),
        fetch("data/vocab-repositories.json").then((r) => r.ok ? r.json() : null).catch(() => null),
        fetch("data/facilities.json").then((r) => r.ok ? r.json() : null).catch(() => null),
        fetch("feeds/index.json").then((r) => r.ok ? r.json() : {}).catch(() => ({})),
      ]);
      state.feeds = feeds || {};
      state.facilities = ((facilitiesData || {}).facilities || []);
      state.methods = methodsVocab;
      showNotice(config);
      state.repoCountry = Object.fromEntries(((reposVocab || {}).repositories || []).map((x) => [x.key, x.operator_country]));
      state.all = atlas.records;
      state.records = atlas.records.filter((r) => r.indicators);
      state.summary = summary;
      state.config = config || {};
      if (state.config.cite && state.config.cite.atlas) $("#cite-atlas").textContent = state.config.cite.atlas;
      countries.forEach((c) => state.countries.set(c.iso3, c));
      if (state.config.repository_url) {
        document.querySelectorAll(".repo-link").forEach((a) => { a.href = state.config.repository_url; });
        document.querySelectorAll(".repo-deposit").forEach((a) => { a.href = state.config.repository_url.replace(/\/$/, "") + "/issues/new?template=deposit.yml"; });
      }
      renderStats();
      renderMap(geo);
      renderYears();
      renderOmics();
      renderOwnership();
      renderExplore();
      renderContribution();
      renderReach();
      $("#ex-by").addEventListener("change", renderExplore);
      let rz; window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(renderExplore, 200); });
      document.querySelectorAll('input[name="ex-dim"]').forEach((n) => n.addEventListener("change", renderExplore));
      setupFilters();
      renderCatalog();
      const acc = summary.accuracy || {};
      const pct = (x) => (100 * x).toFixed(1) + "%";
      const accParts = [];
      if (acc.precision) {
        const f = acc.precision.fields || {};
        const shown = Object.values(f).filter((v) => v.assessed).map((v) => `${v.short || v.label}: ${pct(v.rate)} (95% CI ${pct(v.ci95[0])} to ${pct(v.ci95[1])}; ${v.correct} of ${v.assessed})`);
        if (shown.length) accParts.push(`Automatic indexing, checked by hand on ${acc.precision.sample_size} randomly chosen records (${acc.precision.date}): ${shown.join("; ")}.`);
      }
      (acc.recall || []).forEach((r) => accParts.push(`Against ${r.name} (${r.reference_size} studies, ${r.date}): ${pct(r.recall_harvest)} found by the harvest (95% CI ${pct(r.ci95_harvest[0])} to ${pct(r.ci95_harvest[1])}), ${pct(r.recall_atlas)} already in the Atlas.`));
      if (accParts.length) $("#accuracy").textContent = accParts.join(" ");
      $("#build-info").textContent = `Data built ${summary.generated} from revision ${summary.revision}: ${summary.totals.studies} studies (${summary.totals.verified} verified, ${summary.totals.indexed} indexed).`;
      const openFromHash = () => { const m = /^#(AOA\d{6})$/.exec(location.hash); if (m) openDetail(m[1]); };
      window.addEventListener("hashchange", openFromHash);
      openFromHash();
      let lastDark = darkMode();
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
        if (darkMode() === lastDark) return;
        lastDark = darkMode();
        renderMap(geo); renderYears(); renderOmics(); renderOwnership(); renderExplore(); renderCatalog();
      });
    } catch (err) {
      $("#stats").innerHTML = `<p class="note">The Atlas data could not be loaded (${esc(err.message)}). If you opened this file directly from disk, serve the site folder with a local web server instead, for example <code>python -m http.server</code> inside <code>site/</code>.</p>`;
    }
  }
  boot();
})();
