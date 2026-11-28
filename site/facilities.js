/* African Omics Atlas facility directory and registration form ("aoa-facility/1"). */
(() => {
  "use strict";
  const FORMAT = "aoa-facility/1";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const V = { terms: null, africa: [], services: {}, groups: {}, fees: {}, instruments: [], config: {}, facilities: [] };
  let uid = 0;
  const nid = (p) => `${p}-${++uid}`;
  let shown = false;

  function el(tag, attrs = {}, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") n.className = v; else if (k === "text") n.textContent = v; else if (k === "value") n.value = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v === true ? "" : v);
    }
    kids.flat().forEach((c) => c !== null && c !== undefined && c !== false && n.append(c.nodeType ? c : document.createTextNode(c)));
    return n;
  }
  const field = (label, control, help, req) => el("div", { class: "field" },
    el("label", { for: control.id || (control.id = nid("f")) }, label, req ? el("span", { class: "req", text: " *" }) : null),
    help ? el("p", { class: "help", text: help }) : null, control);
  const input = (name, attrs = {}) => el("input", { name, id: nid(name), type: "text", ...attrs });
  const select = (name, opts, ph = "Choose…") => { const s = el("select", { name, id: nid(name) }, el("option", { value: "", text: ph })); opts.forEach(([v, l]) => s.append(el("option", { value: v, text: l }))); return s; };
  const checks = (name, opts) => el("div", { class: "choices cols" }, opts.map(([v, l]) => { const id = nid(name); return el("label", { class: "choice", for: id }, el("input", { type: "checkbox", name, id, value: v }), " ", l); }));
  const val = (scope, n) => { const x = $(`[name="${n}"]`, scope); return x ? x.value.trim() : ""; };
  const checked = (scope, n) => $$(`input[name="${n}"]:checked`, scope).map((x) => x.value);
  const SAMPLE = { whole_blood: "Whole blood", dried_blood_spot: "Dried blood spot", cerebrospinal_fluid: "Cerebrospinal fluid", breast_milk: "Breast milk",
    cell_line: "Cell line or primary cells", exosomes_vesicles: "Exosomes or vesicles", plant_tissue: "Plant tissue", seed_grain: "Seed or grain",
    microbial_culture: "Microbial culture", environmental_sample: "Environmental sample", food_product: "Food product", venom_secretion: "Venom or secretion",
    hair_nails: "Hair or nails", bone_teeth: "Bone or teeth", amniotic_fluid: "Amniotic fluid", bronchoalveolar_lavage: "Bronchoalveolar lavage" };
  const label = (k) => SAMPLE[k] || k.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
  const PLATFORM = { "LC-MS": "LC-MS", "GC-MS": "GC-MS", "CE-MS": "CE-MS", "MALDI-MS": "MALDI-MS", "DI-MS": "Direct infusion MS", "IM-MS": "Ion mobility MS", "ICP-MS": "ICP-MS", "ambient-MS": "Ambient MS", NMR: "NMR", "LC-optical": "LC with optical detection", "CE-LIF": "CE-LIF", vibrational_spectroscopy: "Infrared or Raman", microarray: "Microarray", mass_cytometry: "Mass cytometry", affinity_proteomics: "Affinity panels", gel_based: "Gel-based proteomics", sequencing: "Sequencing", computational: "Computational", other: "Other (please specify)" };
  const pname = (k) => PLATFORM[k] || k;

  // ------------------------------------------------------------ directory
  function renderDirectory() {
    const q = $("#fq").value.trim().toLowerCase();
    const c = $("#fcountry").value, p = $("#fplatform").value, s = $("#fservice").value, a = $("#faccess").value;
    const [ag, at] = a ? a.split(":") : [];
    const rows = V.facilities.filter((f) => (!c || f.country === c) && (!p || f.platforms.includes(p)) && (!s || f.services.includes(s)) && (!a || ((f.access_terms || {})[ag] === at))
      && (!q || JSON.stringify(f).toLowerCase().includes(q.toLowerCase())));
    $("#fcount").textContent = `${rows.length} of ${V.facilities.length} facilities`;
    $("#flist").innerHTML = rows.length ? rows.map((f, i) => f.status === "from_studies" ? `<article class="card fac unconfirmed">
      <h3>${esc(f.name)}</h3>
      <p class="sub">${esc(f.institution)}${f.institution ? " · " : ""}${esc(cname(f.country))}</p>
      ${f.platforms.length ? `<p><strong>Platforms used in Atlas studies:</strong> ${esc(f.platforms.map(pname).join(", "))}</p>` : ""}
      <p><strong>Atlas studies measured here:</strong> ${f.studies.map((id) => `<a href="s/${esc(id)}.html">${esc(id)}</a>`).join(", ")}</p>
      <p class="note">Listed from published studies; not yet confirmed by the facility. Instruments, services, access terms and contacts appear once the facility registers.</p>
      <p><button type="button" class="btn secondary" data-claim="${i}">Claim and complete this entry</button></p></article>` : `<article class="card fac">
      <h3>${esc(f.name)}</h3>
      <p class="sub">${esc(f.institution)} · ${esc(f.city)}, ${esc(cname(f.country))} · ${esc(f.id)}</p>
      <p><strong>Platforms:</strong> ${esc(f.platforms.map((x) => x === "other" ? f.platform_other || "Other" : pname(x)).join(", "))}</p>
      ${(f.instruments || []).length ? `<p><strong>Instruments:</strong> ${esc(f.instruments.map((i) => `${i.vendor ? i.vendor + " " : ""}${i.model}${i.count > 1 ? ` (×${i.count})` : ""}`).join("; "))}</p>` : ""}
      <p><strong>Services:</strong> ${esc(f.services.map((x) => x === "other" ? f.services_other || "Other" : (V.services[x] || label(x))).join(", "))}</p>
      ${termsTable(f)}
      ${f.description ? `<p>${esc(f.description)}</p>` : ""}
      <p class="note"><strong>To acknowledge:</strong> Measurements were performed at ${esc(f.name)}, ${esc(f.institution)}, ${esc(f.city)}, ${esc(cname(f.country))} (African Omics Atlas facility ${esc(f.id)}).</p>
      ${(f.studies || []).length ? `<p><strong>Atlas studies measured here:</strong> ${f.studies.map((id) => `<a href="s/${esc(id)}.html">${esc(id)}</a>`).join(", ")}</p>` : ""}
      <p class="note">${f.website ? `<a href="${esc(f.website)}" rel="noopener">Website</a>` : ""}${f.website && f.contact_email ? " · " : ""}${f.contact_email ? `<a href="mailto:${esc(f.contact_email)}">${esc(f.contact_email)}</a>` : ""}
      ${f.status === "verified" ? " · Verified" : " · As declared by the facility"}</p></article>`).join("")
      : `<p class="note">${V.facilities.length ? "No registered facility matches these filters yet. If you run one, register it below." : "No facilities registered yet. Register yours below; it will appear here within minutes of approval by the automatic checks."}</p>`;
    $("#flist").querySelectorAll("[data-claim]").forEach((b) => b.addEventListener("click", () => {
      const f = rows[+b.dataset.claim], form = $("#fform");
      if (!form) return;
      [["name", f.name], ["institution", f.institution], ["country", f.country]].forEach(([k, v]) => {
        const x = form.querySelector(`[name="${k}"]`);
        if (x && !x.value) { x.value = v; x.dispatchEvent(new Event("input", { bubbles: true })); }
      });
      $("#register").scrollIntoView({ behavior: "smooth" });
      const first = form.querySelector('[name="city"]');
      if (first) first.focus({ preventScroll: true });
    }));
  }
  function termsTable(f) {
    const t = f.access_terms || {};
    const rows = Object.keys(V.groups).filter((g) => t[g]);
    if (!rows.length) return "";
    return `<table class="terms"><caption>Access and fees</caption>${rows.map((g) => `<tr><th scope="row">${esc(V.groups[g])}</th><td class="t-${esc(t[g])}">${esc(V.fees[t[g]] || t[g])}</td></tr>`).join("")}</table>
      ${f.fee_notes ? `<p class="note">${esc(f.fee_notes)}</p>` : ""}${f.pricing_url ? `<p class="note"><a href="${esc(f.pricing_url)}" rel="noopener">Price list</a></p>` : ""}`;
  }
  const cname = (iso) => (V.world.find((c) => c.iso3 === iso) || {}).name || iso;

  // ------------------------------------------------------------ form
  function buildForm() {
    const afr = V.world.filter((c) => V.africa.includes(c.iso3)).map((c) => [c.iso3, c.name]);
    const plats = Object.keys(V.terms.platforms).filter((k) => k !== "computational").map((k) => [k, pname(k)]);
    const fs1 = $("#fs-facility");
    fs1.append(
      field("Facility or laboratory name", input("name", { placeholder: "For example: Centre for Proteomic and Genomic Research" }), "", true),
      field("Institution", input("institution"), "", true),
      el("div", { class: "inline" }, field("Country", select("country", afr), "", true), field("City", input("city"), "", true)),
      el("div", { class: "inline" }, field("Website", input("website", { placeholder: "https://…" })),
        field("Public contact email", input("contact_email", { type: "email" }), "Shown publicly. Use a facility or institutional address.")),
      field("Description", el("textarea", { name: "description", id: nid("d"), rows: 4, maxlength: 1500 }), "Capabilities, specialisations, turnaround, and anything a prospective user should know."),
    );
    const fs2 = $("#fs-capability");
    const dl = el("datalist", { id: "inst-list" }, V.instruments.map((i) => el("option", { value: i.model })));
    const vendors = [...new Set(V.instruments.map((i) => i.vendor))].sort();
    const instRows = el("div", { class: "repeater", id: "inst-rows" });
    const addInst = () => {
      const row = el("div", { class: "rep-row inline" },
        field("Maker", select("inst_vendor", vendors.map((v) => [v, v]).concat([["other", "Other"]]))),
        field("Model", input("inst_model", { list: "inst-list", placeholder: "Start typing" })),
        field("Number", input("inst_count", { type: "number", min: 1, max: 100 })),
        field("Year installed", input("inst_year", { type: "number", min: 1950, max: 2100 })));
      row.append(el("button", { type: "button", class: "linklike remove", text: "Remove", onclick: () => { row.remove(); check(); } }));
      instRows.insertBefore(row, addBtn);
    };
    const addBtn = el("button", { type: "button", class: "btn secondary small", text: "Add an instrument", onclick: addInst });
    instRows.append(addBtn); addInst();
    fs2.append(
      field("Platforms", el("div", {}, checks("platforms", plats), el("div", { class: "other-box", hidden: true, id: "plat-other" }, input("platform_other", { placeholder: "Name the platform" }))), "", true),
      el("h4", { text: "Instruments" }), dl, instRows,
      field("Services offered", el("div", {}, checks("services", Object.entries(V.services)), el("div", { class: "other-box", hidden: true, id: "serv-other" }, input("services_other", { placeholder: "Name the service" }))), "", true),
      el("h4", { text: "Access and fees *" }),
      el("p", { class: "help", text: "For each group of users, state whether the service is free, charged, or available through collaboration. Leave a group blank if it does not apply." }),
      el("div", { class: "terms-grid" }, Object.entries(V.groups).map(([g, gl]) => field(gl, select(`term_${g}`, Object.entries(V.fees), "Not stated")))),
      el("div", { class: "inline" }, field("Price list (link)", input("pricing_url", { placeholder: "https://…" })),
        field("Notes on fees and waivers", input("fee_notes", { maxlength: 500, placeholder: "For example: waivers for African early-career researchers" }))),
      field("Sample types handled", checks("sample_types", (Array.isArray(V.terms.sample_types) ? V.terms.sample_types : Object.keys(V.terms.sample_types)).filter((k) => k !== "other").map((k) => [k, label(k)]))),
    );
    const fs3 = $("#fs-you");
    fs3.append(
      el("div", { class: "inline" }, field("Your name", input("reg_name"), "As on your ORCID record.", true), field("ORCID iD", input("reg_orcid", { placeholder: "0000-0000-0000-0000" }), "", true)),
      field("Your role at the facility", input("reg_role", { placeholder: "For example: facility manager" })),
      el("div", { class: "choices" },
        el("label", { class: "choice" }, el("input", { type: "checkbox", name: "d_authorised" }), " I manage this facility or am authorised to register it."),
        el("label", { class: "choice" }, el("input", { type: "checkbox", name: "d_accurate" }), " The information is accurate, and I will update it when it changes."),
        el("label", { class: "choice" }, el("input", { type: "checkbox", name: "d_public" }), " The entry, including the contact email if given, may be published under CC BY 4.0.")),
    );
  }
  function collect() {
    const f = $("#fform");
    const n = (s) => (s === "" ? undefined : Number(s));
    const d = {
      format: FORMAT, name: val(f, "name"), institution: val(f, "institution"), country: val(f, "country"), city: val(f, "city"),
      website: val(f, "website"), contact_email: val(f, "contact_email"), description: val(f, "description"),
      platforms: checked(f, "platforms"), platform_other: val(f, "platform_other"),
      instruments: $$("#inst-rows > .rep-row").map((r) => ({ vendor: val(r, "inst_vendor") === "other" ? "" : val(r, "inst_vendor"), model: val(r, "inst_model"), count: n(val(r, "inst_count")), year_installed: n(val(r, "inst_year")) })).filter((i) => i.model),
      services: checked(f, "services"), services_other: val(f, "services_other"), sample_types: checked(f, "sample_types"),
      access_terms: Object.fromEntries(Object.keys(V.groups).map((g) => [g, val(f, `term_${g}`)]).filter(([, v]) => v)),
      pricing_url: val(f, "pricing_url"), fee_notes: val(f, "fee_notes"),
      registrant: { name: val(f, "reg_name"), orcid: val(f, "reg_orcid").toUpperCase(), role: val(f, "reg_role") },
      declarations: { authorised: $('[name="d_authorised"]').checked, accurate: $('[name="d_accurate"]').checked, public: $('[name="d_public"]').checked },
    };
    return JSON.parse(JSON.stringify(d, (k, v) => (v === "" || (Array.isArray(v) && !v.length) ? undefined : v)));
  }
  function orcidOk(s) {
    if (!/^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/.test(s || "")) return false;
    const d = s.replace(/-/g, ""); let t = 0;
    for (let i = 0; i < 15; i++) t = (t + Number(d[i])) * 2;
    const r = (12 - (t % 11)) % 11; return d[15] === (r === 10 ? "X" : String(r));
  }
  function problems(d) {
    const e = [];
    const need = (ok, m) => { if (!ok) e.push(m); };
    need((d.name || "").length >= 3, "Facility name: required.");
    need((d.institution || "").length >= 2, "Institution: required.");
    need(V.africa.includes(d.country), "Country: choose the country.");
    need((d.city || "").length >= 2, "City: required.");
    if (d.website) need(/^https?:\/\/\S+$/.test(d.website), "Website: give a full address starting with https://");
    if (d.contact_email) need(/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(d.contact_email), "Contact email: check the address.");
    need((d.platforms || []).length > 0, "Platforms: choose at least one.");
    if ((d.platforms || []).includes("other")) need(!!d.platform_other, "Platforms: name the platform you chose as Other.");
    need((d.services || []).length > 0, "Services: choose at least one.");
    if ((d.services || []).includes("other")) need(!!d.services_other, "Services: name the service you chose as Other.");
    need(Object.values(d.access_terms || {}).some((v) => v !== "not_offered"), "Access and fees: state the terms for at least one group of users.");
    if (d.pricing_url) need(/^https?:\/\/\S+$/.test(d.pricing_url), "Price list: give a full address starting with https://");
    need((d.registrant.name || "").length >= 3, "Your name: required.");
    need(orcidOk(d.registrant.orcid), "ORCID iD: check the digits.");
    need(d.declarations.authorised && d.declarations.accurate && d.declarations.public, "Declarations: tick all three boxes.");
    return e;
  }
  function check() {
    const d = collect(); const e = problems(d);
    $("#plat-other").hidden = !(d.platforms || []).includes("other");
    $("#serv-other").hidden = !(d.services || []).includes("other");
    $("#fproblems").innerHTML = !e.length ? '<p class="ok">All checks passed. Submit when ready.</p>'
      : shown ? `<p>Please complete:</p><ul>${e.map((m) => `<li>${esc(m)}</li>`).join("")}</ul>` : `<p class="help">${e.length} item${e.length === 1 ? "" : "s"} still to complete.</p>`;
    return { d, e };
  }
  function download(d) {
    const a = el("a", { href: URL.createObjectURL(new Blob([JSON.stringify(d, null, 2)], { type: "application/json" })), download: "aoa-facility.json" });
    document.body.append(a); a.click(); a.remove();
  }
  function submit() {
    shown = true;
    const { d, e } = check();
    if (e.length) { $("#fproblems").scrollIntoView({ behavior: "smooth", block: "center" }); return; }
    const repo = (V.config.repository_url || "").replace(/\/$/, "");
    if (!repo) { download(d); $("#fnote").textContent = "Online submission is not set up yet. The file has been downloaded."; return; }
    const head = `${repo}/issues/new?template=facility.yml&title=${encodeURIComponent("Facility: " + d.name.slice(0, 120))}`;
    let url = `${head}&facility=${encodeURIComponent(JSON.stringify(d, null, 1))}`;
    if (url.length > 7000) { url = head; navigator.clipboard && navigator.clipboard.writeText(JSON.stringify(d, null, 1)); $("#fnote").textContent = "The registration has been copied. Paste it into the box on GitHub, then press Submit new issue."; }
    window.open(url, "_blank", "noopener");
  }

  async function init() {
    const get = (p) => fetch(p).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const [terms, world, africa, ins, cfg, facs] = await Promise.all([get("data/vocab-terms.json"), get("data/world.json"), get("data/countries.json"),
      get("data/vocab-instruments.json"), get("data/config.json"), get("data/facilities.json")]);
    Object.assign(V, { terms, world: world || [], africa: (Array.isArray(africa) ? africa : (africa || {}).countries || []).map((c) => c.iso3),
      instruments: (ins || {}).instruments || [], config: cfg || {}, facilities: (facs || {}).facilities || [],
      services: (facs || {}).services || {}, groups: (facs || {}).groups || {}, fees: (facs || {}).terms || {} });
    const opts = (sel, pairs) => pairs.forEach(([v, l]) => $(sel).append(el("option", { value: v, text: l })));
    // Every African country and every platform is listed, whether or not a facility is registered there yet,
    // so the filters look and behave the same as the catalog's and nobody has to guess what is covered.
    opts("#fcountry", V.africa.map((c) => [c, cname(c)]).sort((a, b) => a[1].localeCompare(b[1])));
    opts("#fplatform", Object.keys(PLATFORM).filter((k) => k !== "other").map((p) => [p, pname(p)]));
    opts("#fservice", Object.entries(V.services));
    opts("#faccess", Object.keys(V.groups).flatMap((g) => [[`${g}:free`, `Free for ${V.groups[g].toLowerCase()}`]]));
    ["#fq", "#fcountry", "#fplatform", "#fservice", "#faccess"].forEach((s) => $(s).addEventListener("input", renderDirectory));
    renderDirectory();
    if (!terms) return;
    buildForm();
    $("#fform").addEventListener("input", check);
    $("#fform").addEventListener("change", check);
    $("#fsubmit").addEventListener("click", submit);
    $("#fdownload").addEventListener("click", () => download(collect()));
    check();
  }
  init();
})();
