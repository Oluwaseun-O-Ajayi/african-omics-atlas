/* African Omics Atlas deposit form.
 * Builds every question from the published vocabularies (data/vocab-*.json), checks answers with
 * the same rules as scripts/intake.py, and produces an "aoa-deposit/1" file that is submitted as a
 * GitHub issue (public) or through the private intake route (embargo). No external dependencies. */
(() => {
  "use strict";
  const FORMAT = "aoa-deposit/1";
  const STORE = "aoa-deposit-draft";
  const MAX_EMBARGO_DAYS = 3 * 366;
  const URL_LIMIT = 7000;

  const LABELS = {
    approval: { approved: "Approved by one or more ethics or animal-care committees", not_required: "Not required (no human participants, no vertebrate animals, or only public data)" },
    consent: {
      individual: "Individual informed consent", community_and_individual: "Community or group consent in addition to individual consent",
      waived: "Consent waived by the committee", not_applicable: "No human participants",
    },
    benefit: {
      permits_held: "Yes, and permits were obtained", no_permit_required: "Yes, and no permit was required",
      not_applicable: "No, the study used no such material",
    },
    permit: {
      nagoya_ircc: "Internationally recognised certificate of compliance (Nagoya Protocol)", national_abs_permit: "National access and benefit-sharing permit",
      research_or_collection_permit: "Research or collection permit", export_or_import_permit: "Export or import permit",
      material_transfer_agreement: "Material transfer agreement", other: "Other",
    },
    stage: {
      published: "Published (it has a DOI)",
      accepted: "Accepted, not yet published",
      preparing: "In preparation or under review",
      dataset: "Dataset only, no article planned",
    },
    organism: { human: "Human", animal: "Animal", plant: "Plant", microbe: "Microbe", environmental: "Environmental", food: "Food" },
    design: {
      case_control: "Case-control", cohort: "Cohort (followed over time)", cross_sectional: "Cross-sectional",
      interventional: "Interventional or trial", experimental: "Laboratory experiment", descriptive: "Descriptive profiling",
      method_development: "Method development or validation", secondary_analysis: "Secondary analysis of existing data (computational)",
      other: "Other (please specify)",
    },
    sample: {
      plasma: "Plasma", serum: "Serum", whole_blood: "Whole blood", dried_blood_spot: "Dried blood spot", urine: "Urine",
      cerebrospinal_fluid: "Cerebrospinal fluid", saliva: "Saliva", breast_milk: "Breast milk", stool: "Stool",
      tissue: "Tissue or biopsy", cell_line: "Cell line or primary cells", exosomes_vesicles: "Exosomes or extracellular vesicles",
      plant_tissue: "Plant tissue", seed_grain: "Seed or grain", microbial_culture: "Microbial culture",
      environmental_sample: "Environmental sample", food_product: "Food product", venom_secretion: "Venom or secretion",
      breath: "Exhaled breath", sweat: "Sweat", tears: "Tears", semen: "Semen or seminal plasma", amniotic_fluid: "Amniotic fluid",
      hair_nails: "Hair or nails", bone_teeth: "Bone or teeth", bronchoalveolar_lavage: "Bronchoalveolar lavage",
      other: "Other (please specify)",
    },
    omics: {
      proteomics: "Proteomics", metabolomics: "Metabolomics", lipidomics: "Lipidomics", glycomics: "Glycomics",
      glycoproteomics: "Glycoproteomics", peptidomics: "Peptidomics", metallomics: "Metallomics / ionomics",
      genomics: "Genomics", transcriptomics: "Transcriptomics", epigenomics: "Epigenomics",
      metagenomics: "Metagenomics / microbiome", other: "Other (please specify)",
    },
    platform: {
      "LC-MS": "LC-MS", "GC-MS": "GC-MS", "CE-MS": "CE-MS", "MALDI-MS": "MALDI-MS (including imaging)",
      "DI-MS": "Direct infusion or flow-injection MS", "IM-MS": "Ion mobility MS", "ICP-MS": "ICP-MS",
      "ambient-MS": "Ambient MS (DESI, DART, REIMS, paper spray)", NMR: "NMR spectroscopy",
      "LC-optical": "LC with UV, fluorescence or other optical detection", "CE-LIF": "CE with laser-induced fluorescence (incl. xCGE)",
      vibrational_spectroscopy: "Infrared or Raman spectroscopy", microarray: "Microarray (lectin, glycan, protein, RPPA)",
      mass_cytometry: "Mass cytometry (CyTOF)", affinity_proteomics: "Affinity panel (Olink, SomaScan, NULISA)",
      gel_based: "Gel-based (2-DE, DIGE)", sequencing: "DNA or RNA sequencing",
      computational: "Computational only (no new measurements)",
      other: "Other (please specify)",
    },
    data: {
      public_repository: "Openly available in a repository",
      controlled_access: "In a repository with controlled access",
      pending: "Will be deposited at publication",
      supplement_only: "Only in supplementary files",
      on_request: "Available from the authors on request",
      not_available: "Will not be shared",
    },
  };

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  let uid = 0;
  const nid = (p) => `${p}-${++uid}`;
  const V = { terms: null, methods: null, instruments: [], software: [], repos: [], world: [], config: {} };
  let showProblems = false;

  function el(tag, attrs = {}, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") n.className = v;
      else if (k === "text") n.textContent = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else if (k === "value") n.value = v;
      else if (k === "checked") n.checked = !!v;
      else n.setAttribute(k, v === true ? "" : v);
    }
    for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) n.append(c.nodeType ? c : document.createTextNode(c));
    return n;
  }

  // ------------------------------------------------------------------ widgets
  function field(label, control, { req = false, help = "", forId } = {}) {
    const id = forId || control.id || (control.id = nid("f"));
    return el("div", { class: "field" },
      el("label", { for: control.matches && control.matches("input,select,textarea") ? id : null }, label, req ? el("span", { class: "req", text: " *" }) : null),
      help ? el("p", { class: "help", text: help }) : null,
      control);
  }
  function select(name, options, value, placeholder = "Choose…") {
    const s = el("select", { name, id: nid(name) }, el("option", { value: "", text: placeholder }));
    for (const [v, l] of options) s.append(el("option", { value: v, text: l, selected: v === value ? "selected" : null }));
    s.value = value || "";
    return s;
  }
  function input(name, value, attrs = {}) {
    return el("input", { name, id: nid(name), type: "text", value: value ?? "", ...attrs });
  }
  function textarea(name, value, attrs = {}) {
    return el("textarea", { name, id: nid(name), rows: 3, ...attrs, value: value ?? "" });
  }
  function radios(name, options, value) {
    const g = el("div", { class: "choices", role: "radiogroup" });
    for (const [v, l] of options) {
      const id = nid(name);
      g.append(el("label", { for: id, class: "choice" },
        el("input", { type: "radio", name, id, value: v, checked: v === value }), " ", l));
    }
    return g;
  }
  function checks(name, options, values = []) {
    const g = el("div", { class: "choices cols" });
    for (const [v, l] of options) {
      const id = nid(name);
      g.append(el("label", { for: id, class: "choice" },
        el("input", { type: "checkbox", name, id, value: v, checked: values.includes(v) }), " ", l));
    }
    return g;
  }
  const countryOptions = () => V.world.map((c) => [c.iso3, c.name]);
  const countrySelect = (name, value) => select(name, countryOptions(), value, "Choose country…");

  /* A list of repeated rows. render(values) returns a row element; read(row) returns values. */
  function repeater(name, items, render, { addLabel = "Add another", min = 0 } = {}) {
    const box = el("div", { class: "repeater", "data-rep": name });
    const add = (vals) => {
      const row = el("div", { class: "rep-row" }, render(vals || {}));
      row.append(el("button", { type: "button", class: "linklike remove", text: "Remove", onclick: () => { row.remove(); changed(); } }));
      box.insertBefore(row, addBtn);
    };
    const addBtn = el("button", { type: "button", class: "btn secondary small", text: addLabel, onclick: () => { add(); changed(); } });
    box.append(addBtn);
    const list = items && items.length ? items : Array.from({ length: Math.max(min, 1) }, () => ({}));
    list.forEach(add);
    return box;
  }
  const rows = (name, scope = document) => $$(`.repeater[data-rep="${name}"] > .rep-row`, scope);
  const val = (scope, name) => { const n = $(`[name="${name}"]`, scope); return n ? n.value.trim() : ""; };
  const radioVal = (scope, name) => { const n = $(`input[name="${name}"]:checked`, scope); return n ? n.value : ""; };
  const checkVals = (scope, name) => $$(`input[name="${name}"]:checked`, scope).map((n) => n.value);

  function otherBox(name, value, show) {
    const w = el("div", { class: "other-box", hidden: show ? null : true });
    w.append(input(name, value, { placeholder: "Name what you used" }));
    return w;
  }

  // -------------------------------------------------------------- vocabulary
  const termKeys = (obj) => (Array.isArray(obj) ? obj : Object.keys(obj));
  const label = (group, k) => (LABELS[group] && LABELS[group][k]) || k.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
  const vendors = () => [...new Set(V.instruments.map((i) => i.vendor))].sort((a, b) => a.localeCompare(b));

  function fieldOptions(key, spec) {
    if (spec.source === "terms.omics_types") return termKeys(V.terms.omics_types).map((k) => [k, label("omics", k)]);
    if (spec.source === "terms.platforms") return termKeys(V.terms.platforms).map((k) => [k, label("platform", k)]);
    if (spec.source === "instruments.vendors") return [...vendors().map((v) => [v, v]), ["other", "Other (please specify)"]];
    return (spec.terms || []).map((t) => [t.value, t.label]);
  }
  function applies(spec, assay) {
    if (spec.internal) return false;
    if (spec.applies && spec.applies !== "all" && !spec.applies.includes(assay.platform)) return false;
    if (spec.omics && !spec.omics.includes(assay.omics_type)) return false;
    return true;
  }

  // ------------------------------------------------------------------ assays
  function assayBlock(a = {}) {
    const box = el("div", { class: "assay card" });
    const draw = (vals) => {
      box.replaceChildren();
      box.append(el("h3", { class: "assay-title", text: "Assay" }));
      for (const [key, spec] of Object.entries(V.methods.fields)) {
        if (spec.internal) continue;
        const first = key === "omics_type" || key === "platform";
        if (!first && !(vals.omics_type && vals.platform)) continue;
        if (!first && !applies(spec, vals)) continue;
        box.append(assayField(key, spec, vals));
      }
      if (!(vals.omics_type && vals.platform)) box.append(el("p", { class: "help", text: "Choose the omics type and platform to see the method questions for them." }));
      box.append(el("button", { type: "button", class: "linklike remove", text: "Remove this assay", onclick: () => { box.remove(); numberAssays(); changed(); } }));
    };
    box._draw = draw;
    draw(a);
    return box;
  }
  function assayField(key, spec, vals) {
    const v = vals[key];
    const ov = vals[`${key}_other`];
    const req = !!spec.required;
    let control;
    if (spec.type === "choice") {
      control = el("div", {}, select(key, fieldOptions(key, spec), v));
      if (spec.other) control.append(otherBox(`${key}_other`, ov, v === "other"));
      if (key === "omics_type" || key === "platform") $("select", control).dataset.redraw = "1";
    } else if (spec.type === "multi") {
      control = el("div", {}, checks(key, fieldOptions(key, spec), Array.isArray(v) ? v : []));
      if (spec.other) control.append(otherBox(`${key}_other`, ov, Array.isArray(v) && v.includes("other")));
    } else if (spec.type === "integer" || spec.type === "number") {
      control = input(key, v ?? "", { type: "number", min: 0, step: spec.type === "integer" ? 1 : "any", inputmode: "decimal" });
    } else if (spec.type === "list") {
      const ta = textarea(key, Array.isArray(v) ? v.join("\n") : "", { placeholder: "One per line" });
      control = el("div", {}, ta);
      if (key === "software") {
        const dl = el("datalist", { id: nid("sw") }, V.software.map((s) => el("option", { value: s.name })));
        const finder = input("_sw_find", "", { list: dl.id, placeholder: "Search the software list, then press Enter" });
        finder.addEventListener("keydown", (e) => {
          if (e.key !== "Enter") return;
          e.preventDefault();
          const name = finder.value.trim();
          if (name) { ta.value = (ta.value.trim() ? ta.value.trim() + "\n" : "") + name; finder.value = ""; changed(); }
        });
        control.append(finder, dl);
      }
    } else if (key === "instrument_model") {
      const dl = el("datalist", { id: nid("im") }, V.instruments.filter((i) => !vals.instrument_vendor || vals.instrument_vendor === "other" || i.vendor === vals.instrument_vendor).map((i) => el("option", { value: i.model })));
      control = el("div", {}, input(key, v, { list: dl.id, placeholder: "Start typing; any model can be entered" }), dl);
    } else if (key === "sample_prep" || key === "additional_methods") {
      control = textarea(key, v);
    } else {
      control = input(key, v, key === "protocol_doi" ? { placeholder: "10.xxxx/…" } : {});
    }
    return field(spec.question, control, { req, help: spec.help });
  }
  function readAssay(box) {
    const a = {};
    for (const [key, spec] of Object.entries(V.methods.fields)) {
      if (spec.internal || !$(`[name="${key}"]`, box)) continue;
      let v;
      if (spec.type === "multi") v = checkVals(box, key);
      else if (spec.type === "list") v = val(box, key).split(/\n|;/).map((s) => s.trim()).filter(Boolean);
      else if (spec.type === "integer") { const s = val(box, key); v = s === "" ? "" : Number(s); }
      else if (spec.type === "number") { const s = val(box, key); v = s === "" ? "" : Number(s); }
      else v = val(box, key);
      if (v !== "" && !(Array.isArray(v) && !v.length)) a[key] = v;
      if (spec.other) {
        const o = val(box, `${key}_other`);
        const hasOther = Array.isArray(a[key]) ? a[key].includes("other") : a[key] === "other";
        if (hasOther && o) a[`${key}_other`] = o;
      }
    }
    return a;
  }
  function numberAssays() {
    $$("#assays > .assay").forEach((b, i) => { $(".assay-title", b).textContent = `Assay ${i + 1}`; });
  }

  // ------------------------------------------------------------------- build
  function build(d = {}) {
    uid = 0;
    const today = new Date();
    // 1. study
    const s1 = $("#sec-study");
    s1.replaceChildren(s1.firstElementChild);
    s1.append(
      field("At what stage is the study?", radios("stage", Object.entries(LABELS.stage), d.stage), { req: true }),
      field("DOI of the article or dataset", input("doi", d.doi, { placeholder: "10.1234/abcd.5678", spellcheck: "false" }), { help: "Required if published. Leave empty if there is no DOI yet." }),
      field("Title", textarea("title", d.title, { rows: 2 }), { req: true, help: "The full title, exactly as published or planned." }),
      field("Topic in a few words", input("topic", d.topic, { maxlength: 120, placeholder: "For example: sickle cell disease, cassava drought tolerance" })),
    );
    // 2. you
    const dep = d.depositor || {};
    const s2 = $("#sec-you");
    s2.replaceChildren(s2.firstElementChild);
    s2.append(
      field("Your name", input("dep_name", dep.name, { autocomplete: "name" }), { req: true, help: "As it appears on your ORCID record." }),
      field("Your ORCID iD", input("dep_orcid", dep.orcid, { placeholder: "0000-0000-0000-0000", spellcheck: "false" }), { req: true, help: "Free at orcid.org. It links the record to you." }),
    );
    // 3. design
    const s3 = $("#sec-design");
    s3.replaceChildren(s3.firstElementChild);
    const stypes = termKeys(V.terms.sample_types);
    s3.append(
      field("What was studied?", select("organism_group", termKeys(V.terms.organism_groups).map((k) => [k, label("organism", k)]), d.organism_group), { req: true }),
      field("Species or material (scientific names)", textarea("organisms", (d.organisms || []).join("\n"), { rows: 2, placeholder: "One per line, for example Homo sapiens" })),
      field("Study design", el("div", {}, select("study_design", termKeys(V.terms.study_designs).map((k) => [k, label("design", k)]), d.study_design),
        otherBox("study_design_other", d.study_design_other, d.study_design === "other")), { req: true }),
      field("Sample types", el("div", {}, checks("sample_types", stypes.map((k) => [k, label("sample", k)]), d.sample_types || []),
        otherBox("sample_types_other", d.sample_types_other, (d.sample_types || []).includes("other"))), { req: true, help: "Tick all that apply." }),
      field("Number of individuals, plants or samples", input("n_individuals", d.n_individuals ?? "", { type: "number", min: 0, step: 1 })),
      field("Countries where samples were collected", repeater("sample_countries", (d.sample_countries || []).map((c) => ({ c })),
        (v) => countrySelect("sample_country", v.c), { addLabel: "Add a country" }), { help: "Add each country. Leave empty only for laboratory material with no collection country." }),
      el("label", { class: "choice" }, el("input", { type: "checkbox", name: "has_material", checked: !!(d.material_origin && (d.material_origin.countries || []).length) }),
        " The samples are of African origin but were collected, grown or kept outside Africa (for example an African plant species, a strain, seed, cell line or biobank sample from Africa)."),
      el("div", { class: "other-box", id: "material-box", hidden: (d.material_origin && (d.material_origin.countries || []).length) ? null : true },
        field("What is the material?", input("material_desc", (d.material_origin || {}).description, { maxlength: 300, placeholder: "For example: Moringa oleifera seeds from Ghana grown in a UK greenhouse" })),
        field("Country or countries the material came from", repeater("material_countries", ((d.material_origin || {}).countries || []).map((c) => ({ c })),
          (v) => countrySelect("material_country", v.c), { addLabel: "Add a country" }))),
    );
    // 4. people
    const s4 = $("#sec-people");
    s4.replaceChildren(s4.firstElementChild);
    const person = (p, pre) => el("div", { class: "inline" },
      field("Name", input(`${pre}_name`, p.name)), field("Country of main affiliation", countrySelect(`${pre}_country`, p.country)));
    s4.append(
      el("h4", { text: "First author *" }), person(d.first_author || {}, "first"),
      el("h4", { text: "Last (senior) author *" }), person(d.last_author || {}, "last"),
      el("h4", { text: "Corresponding authors" }),
      repeater("corresponding", d.corresponding || [], (p) => person(p, "corr"), { addLabel: "Add a corresponding author" }),
      el("h4", { text: "Where the instruments were *" }),
      el("p", { class: "help", text: "The laboratory or core facility that ran the measurements, for example: Centre for Proteomic and Genomic Research, Cape Town." }),
      repeater("facilities", d.facilities || [], (f) => el("div", { class: "inline" },
        field("Facility or laboratory", input("fac_name", f.name)), field("Country", countrySelect("fac_country", f.country))), { addLabel: "Add a facility", min: 1 }),
    );
    // 5. assays
    const assays = $("#assays");
    assays.replaceChildren();
    (d.assays && d.assays.length ? d.assays : [{}]).forEach((a) => assays.append(assayBlock(a)));
    numberAssays();
    // 6. data
    const data = d.data || {};
    const s6 = $("#sec-data");
    s6.replaceChildren(s6.firstElementChild);
    const repoOpts = [...V.repos.map((r) => [r.key, `${r.key} (${r.operator})`]), ["other", "Other repository (please specify)"]];
    s6.append(
      field("Where are the data?", radios("data_status", Object.entries(LABELS.data), data.status), { req: true }),
      el("h4", { text: "Repository accessions" }),
      el("p", { class: "help", text: "Needed for open or controlled-access data. For an embargoed study, a reserved or private accession is fine. No suitable repository? Zenodo is free and accepts any file type, up to 50 GB per record: upload there, choose Zenodo below and give its DOI." }),
      repeater("deposits", data.deposits || [], (x) => {
        const isOther = x.repository === "other";
        return el("div", { class: "inline" },
          field("Repository", select("dep_repo", repoOpts, x.repository)),
          field("Accession", input("dep_acc", x.accession, { placeholder: "For example MTBLS1234 or PXD012345", spellcheck: "false" })),
          el("div", { class: "other-box inline", hidden: isOther ? null : true },
            field("Repository name", input("dep_other_name", x.name)), field("Country of the operating institution", countrySelect("dep_other_country", x.country))));
      }, { addLabel: "Add an accession" }),
    );
    // 7. funding
    const fund = d.funding || {};
    const s7 = $("#sec-funding");
    s7.replaceChildren(s7.firstElementChild);
    s7.append(
      el("label", { class: "choice" }, el("input", { type: "checkbox", name: "fund_none", checked: !!fund.none }), " No external funding"),
      repeater("funders", fund.funders || [], (f) => el("div", { class: "inline" },
        field("Funder", input("fund_name", f.name, { placeholder: "For example TETFund, Wellcome, NIH" })), field("Funder country", countrySelect("fund_country", f.country))), { addLabel: "Add a funder" }),
    );
    // 8. ethics and permits
    const eth = d.ethics || {};
    const s8e = $("#sec-ethics");
    s8e.replaceChildren(s8e.firstElementChild);
    s8e.append(
      el("p", { class: "help", text: "As stated in the article or protocol. These answers show whether approval was given in the country where samples were collected, and whether benefit-sharing rules were followed." }),
      field("Ethics approval", radios("eth_approval", Object.entries(LABELS.approval), eth.approval), { req: true }),
      el("div", { id: "approvals-box", hidden: eth.approval === "approved" ? null : true },
        repeater("approvals", eth.approvals || [], (a) => el("div", { class: "inline" },
          field("Committee or board", input("appr_body", a.body, { placeholder: "For example UI/UCH Ethics Committee" })),
          field("Country", countrySelect("appr_country", a.country)),
          field("Approval number (optional)", input("appr_ref", a.reference, { maxlength: 120 }))), { addLabel: "Add a committee" })),
      field("Consent of human participants", radios("eth_consent", Object.entries(LABELS.consent), eth.consent), { req: true }),
      field("Did the study use plants, animals, microbes or other non-human biological material collected in a country?",
        radios("eth_benefit", Object.entries(LABELS.benefit), eth.benefit_sharing), { req: true,
          help: "This covers access and benefit-sharing under the Nagoya Protocol and national law, and collection or export permits." }),
      el("div", { id: "permits-box", hidden: eth.benefit_sharing === "permits_held" ? null : true },
        repeater("permits", eth.permits || [], (x) => el("div", { class: "inline" },
          field("Kind of permit", select("permit_kind", Object.entries(LABELS.permit), x.kind)),
          field("Issuing country", countrySelect("permit_country", x.country)),
          field("Reference (optional)", input("permit_ref", x.reference, { maxlength: 120 }))), { addLabel: "Add a permit" })),
    );
    // 9. more
    const s8m = $("#sec-more");
    s8m.replaceChildren(s8m.firstElementChild);
    const REL = [["preprint", "Preprint"], ["protocol", "Protocol"], ["code", "Code or software"], ["dataset", "Another dataset"],
      ["related_article", "Related article"], ["thesis", "Thesis or dissertation"], ["website", "Project website"], ["other", "Other"]];
    const info = textarea("additional_information", d.additional_information, { rows: 6, maxlength: 3000 });
    const counter = el("p", { class: "help", id: "info-count" });
    s8m.append(
      el("p", { class: "help", text: "Optional. Use this section for anything the questions above did not ask: what is new about the work, community or patient involvement, training and capacity built, local partners, limitations, or follow-up studies. Everything here is shown on the record page and is searchable." }),
      field("Keywords", input("keywords", (d.keywords || []).join(", "), { placeholder: "For example: sickle cell disease, Yoruba cohort, HILIC, biomarker" }), { help: "Separate with commas. Up to 15." }),
      field("Additional information", el("div", {}, info, counter)),
      el("h4", { text: "Related outputs" }),
      repeater("related", d.related || [], (x) => el("div", { class: "inline" },
        field("Kind", select("rel_kind", REL, x.relation)),
        field("DOI or link", input("rel_id", x.identifier, { placeholder: "10.xxxx/… or https://…", spellcheck: "false" })),
        field("Note (optional)", input("rel_note", x.note, { maxlength: 200 }))), { addLabel: "Add a related output" }),
    );
    // 10. visibility
    const s8 = $("#sec-visibility");
    s8.replaceChildren(s8.firstElementChild);
    const min = new Date(today.getTime() + 86400000).toISOString().slice(0, 10);
    const max = new Date(today.getTime() + MAX_EMBARGO_DAYS * 86400000).toISOString().slice(0, 10);
    s8.append(
      field("Who can see the record?", radios("visibility", [["public", "Public now"], ["embargo", "Embargo: only the AOA ID and date are public until a date I choose"]], d.embargo_until ? "embargo" : "public"),
        { help: "Embargo is for unpublished studies. The full record is held privately and published automatically on the date, or earlier if you ask." }),
      el("div", { class: "other-box", hidden: d.embargo_until ? null : true, id: "embargo-box" },
        field("Embargo until", input("embargo_until", d.embargo_until, { type: "date", min, max }), { help: "At most three years from today." })),
    );
    // 11. declarations
    const decl = d.declarations || {};
    const s9 = $("#sec-decl");
    s9.replaceChildren(s9.firstElementChild);
    s9.append(el("div", { class: "choices" },
      el("label", { class: "choice" }, el("input", { type: "checkbox", name: "decl_author", checked: !!decl.author }), " I am an author of this study, or the authors have asked me to deposit it."),
      el("label", { class: "choice" }, el("input", { type: "checkbox", name: "decl_accurate", checked: !!decl.accurate }), " The answers are accurate to the best of my knowledge."),
      el("label", { class: "choice" }, el("input", { type: "checkbox", name: "decl_license", checked: !!decl.license }), " The record (not the data or article) is released under CC BY 4.0."),
    ));
    changed(true);
  }

  // --------------------------------------------------------------- collecting
  function collect() {
    const form = $("#deposit-form");
    const person = (scope, pre) => ({ name: val(scope, `${pre}_name`), country: val(scope, `${pre}_country`) });
    const n = val(form, "n_individuals");
    const d = {
      format: FORMAT,
      stage: radioVal(form, "stage"),
      doi: val(form, "doi").replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:)/i, ""),
      title: val(form, "title").replace(/\s+/g, " "),
      topic: val(form, "topic"),
      depositor: { name: val(form, "dep_name"), orcid: val(form, "dep_orcid").toUpperCase() },
      organism_group: val(form, "organism_group"),
      organisms: val(form, "organisms").split("\n").map((s) => s.trim()).filter(Boolean),
      study_design: val(form, "study_design"),
      sample_types: checkVals(form, "sample_types"),
      n_individuals: n === "" ? null : Number(n),
      sample_countries: [...new Set(rows("sample_countries").map((r) => val(r, "sample_country")).filter(Boolean))],
      material_origin: $('[name="has_material"]', form) && $('[name="has_material"]', form).checked
        ? { countries: [...new Set(rows("material_countries").map((r) => val(r, "material_country")).filter(Boolean))], description: val(form, "material_desc") } : {},
      first_author: person($("#sec-people"), "first"),
      last_author: person($("#sec-people"), "last"),
      corresponding: rows("corresponding").map((r) => person(r, "corr")).filter((p) => p.name),
      facilities: rows("facilities").map((r) => ({ name: val(r, "fac_name"), country: val(r, "fac_country") })).filter((f) => f.name || f.country),
      assays: $$("#assays > .assay").map(readAssay),
      data: {
        status: radioVal(form, "data_status"),
        deposits: rows("deposits").map((r) => {
          const repo = val(r, "dep_repo");
          const x = { repository: repo, accession: val(r, "dep_acc") };
          if (repo === "other") { x.name = val(r, "dep_other_name"); x.country = val(r, "dep_other_country"); }
          return x;
        }).filter((x) => x.accession || x.repository),
      },
      funding: {
        none: !!$('[name="fund_none"]', form).checked,
        funders: rows("funders").map((r) => ({ name: val(r, "fund_name"), country: val(r, "fund_country") })).filter((f) => f.name || f.country),
      },
      ethics: {
        approval: radioVal(form, "eth_approval"),
        approvals: rows("approvals").map((r) => ({ body: val(r, "appr_body"), country: val(r, "appr_country"), reference: val(r, "appr_ref") })).filter((a) => a.body || a.country),
        consent: radioVal(form, "eth_consent"),
        benefit_sharing: radioVal(form, "eth_benefit"),
        permits: rows("permits").map((r) => ({ kind: val(r, "permit_kind"), country: val(r, "permit_country"), reference: val(r, "permit_ref") })).filter((x) => x.kind || x.country),
      },
      keywords: [...new Set(val(form, "keywords").split(/[,;\n]/).map((k) => k.trim()).filter((k) => k.length >= 2))].slice(0, 15),
      additional_information: val(form, "additional_information"),
      related: rows("related").map((r) => ({ relation: val(r, "rel_kind"), identifier: val(r, "rel_id"), note: val(r, "rel_note") })).filter((x) => x.identifier),
      embargo_until: radioVal(form, "visibility") === "embargo" ? val(form, "embargo_until") : "",
      declarations: { author: $('[name="decl_author"]').checked, accurate: $('[name="decl_accurate"]').checked, license: $('[name="decl_license"]').checked },
    };
    if (d.study_design === "other") d.study_design_other = val(form, "study_design_other");
    if (d.sample_types.includes("other")) d.sample_types_other = val(form, "sample_types_other");
    return d;
  }

  // ---------------------------------------------------------------- checking
  function orcidOk(s) {
    if (!/^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/.test(s || "")) return false;
    const digits = s.replace(/-/g, "");
    let total = 0;
    for (let i = 0; i < 15; i++) total = (total + Number(digits[i])) * 2;
    const r = (12 - (total % 11)) % 11;
    return digits[15] === (r === 10 ? "X" : String(r));
  }
  function check(d) {
    const e = [];
    const need = (ok, sec, msg) => { if (!ok) e.push([sec, msg]); };
    const iso = new Set(V.world.map((c) => c.iso3));
    const africa = new Set(V.africa);
    need(!!LABELS.stage[d.stage], "sec-study", "Stage: choose one option.");
    if (d.stage === "published") need(!!d.doi, "sec-study", "DOI: required for a published study.");
    if (d.doi) need(/^10\.\d{4,9}\/\S+$/.test(d.doi), "sec-study", "DOI: it should start with 10. (for example 10.1234/abcd).");
    need(d.title.length >= 10, "sec-study", "Title: give the full title.");
    need(d.depositor.name.length >= 3, "sec-you", "Your name: required.");
    need(orcidOk(d.depositor.orcid), "sec-you", "ORCID iD: check the digits (format 0000-0000-0000-0000).");
    need(!!d.organism_group, "sec-design", "What was studied: choose one option.");
    need(!!d.study_design, "sec-design", "Study design: choose one option.");
    if (d.study_design === "other") need(!!d.study_design_other, "sec-design", "Study design: describe the design you chose as Other.");
    need(d.sample_types.length > 0, "sec-design", "Sample types: tick at least one.");
    if (d.sample_types.includes("other")) need(!!d.sample_types_other, "sec-design", "Sample types: name the sample type you chose as Other.");
    if (d.n_individuals !== null) need(Number.isInteger(d.n_individuals) && d.n_individuals >= 0, "sec-design", "Number of individuals: a whole number.");
    for (const [role, lab] of [["first_author", "First author"], ["last_author", "Last author"]]) {
      need(d[role].name.length >= 3, "sec-people", `${lab}: name required.`);
      need(iso.has(d[role].country), "sec-people", `${lab}: choose the country of the main affiliation.`);
    }
    d.corresponding.forEach((p) => need(iso.has(p.country), "sec-people", `Corresponding author ${p.name}: choose a country.`));
    const compOnly = d.assays.length > 0 && d.assays.every((a) => a.platform === "computational");
    need(d.facilities.some((f) => f.name) || compOnly, "sec-people", "Where the instruments were: name at least one facility (not needed for computational-only studies).");
    if ((d.material_origin || {}).countries) {
      need(d.material_origin.countries.length > 0, "sec-design", "African material: choose the country the material came from.");
      need((d.material_origin.description || "").length >= 3, "sec-design", "African material: say what the material is.");
    }
    d.facilities.forEach((f) => { need(!!f.name, "sec-people", "Facility: give its name."); need(iso.has(f.country), "sec-people", `Facility '${f.name || "unnamed"}': choose its country.`); });

    need(d.assays.length > 0, "sec-assays", "Methods: describe at least one assay.");
    d.assays.forEach((a, i) => assayProblems(a, i).forEach((m) => e.push(["sec-assays", m])));

    need(!!LABELS.data[d.data.status], "sec-data", "Where are the data: choose one option.");
    const accs = d.data.deposits.filter((x) => x.accession);
    d.data.deposits.forEach((x) => {
      need(!!x.accession, "sec-data", "Repository accession: fill it in or remove the row.");
      need(!!x.repository, "sec-data", `Accession ${x.accession}: choose the repository.`);
      if (x.repository === "other") need(!!x.name && iso.has(x.country), "sec-data", `Accession ${x.accession}: name the repository and its country.`);
    });
    if (["public_repository", "controlled_access"].includes(d.data.status)) need(accs.length > 0, "sec-data", "Data: give at least one repository accession.");
    if (d.stage === "dataset") need(["public_repository", "controlled_access"].includes(d.data.status) && accs.length > 0, "sec-data", "Dataset-only deposit: give the repository accession.");

    if (!d.funding.none) need(d.funding.funders.some((f) => f.name), "sec-funding", "Funding: list each funder and its country, or tick 'No external funding'.");
    d.funding.funders.forEach((f) => need(iso.has(f.country), "sec-funding", `Funder '${f.name || "unnamed"}': choose its country.`));

    if (radioVal(document, "visibility") === "embargo") {
      need(["accepted", "preparing"].includes(d.stage), "sec-visibility", "Embargo: only unpublished studies (accepted or in preparation) can be embargoed.");
      const t = Date.parse(d.embargo_until);
      need(!Number.isNaN(t), "sec-visibility", "Embargo: choose the date.");
      if (!Number.isNaN(t)) {
        const days = (t - Date.now()) / 86400000;
        need(days > 0, "sec-visibility", "Embargo: the date must be in the future.");
        need(days <= MAX_EMBARGO_DAYS, "sec-visibility", "Embargo: at most three years from today.");
      }
    }
    need(!!d.ethics.approval, "sec-ethics", "Ethics: say whether a committee approved the study.");
    if (d.ethics.approval === "approved") {
      need(d.ethics.approvals.some((a) => a.body && iso.has(a.country)), "sec-ethics", "Ethics: name at least one committee and its country.");
      d.ethics.approvals.forEach((a) => need(!!a.body && iso.has(a.country), "sec-ethics", `Ethics committee '${a.body || "unnamed"}': give its name and country.`));
    }
    need(!!d.ethics.consent, "sec-ethics", "Ethics: choose the kind of consent, or 'No human participants'.");
    need(!!d.ethics.benefit_sharing, "sec-ethics", "Permits: say whether non-human biological material was collected.");
    if (d.ethics.benefit_sharing === "permits_held") {
      need(d.ethics.permits.some((x) => x.kind && iso.has(x.country)), "sec-ethics", "Permits: list at least one permit and the country that issued it.");
    }
    need(d.additional_information.length <= 3000, "sec-more", "Additional information: keep it under 3,000 characters.");
    d.related.forEach((x) => need(!!x.relation, "sec-more", `Related output ${x.identifier}: choose what kind of output it is.`));
    need(d.declarations.author && d.declarations.accurate && d.declarations.license, "sec-decl", "Declarations: tick all three boxes.");
    if (!e.length) {
      const linked = d.sample_countries.some((c) => africa.has(c)) || ((d.material_origin || {}).countries || []).some((c) => africa.has(c)) || [d.first_author, d.last_author, ...d.corresponding].some((p) => africa.has(p.country));
      need(linked, "sec-design", "Scope: the Atlas covers studies with samples or material from Africa, or a first, last or corresponding author whose main affiliation is in Africa.");
    }
    return e;
  }
  function assayProblems(a, i) {
    const out = [];
    const w = `Assay ${i + 1}`;
    if (!a.omics_type) out.push(`${w}: choose the omics type.`);
    if (!a.platform) out.push(`${w}: choose the platform.`);
    for (const [key, spec] of Object.entries(V.methods.fields)) {
      const v = a[key];
      if (v === undefined) continue;
      const vals = Array.isArray(v) ? v : [v];
      if (spec.other && vals.includes("other") && !a[`${key}_other`]) out.push(`${w}: '${spec.question}' is Other; name what you used.`);
      if (spec.type === "multi" && vals.includes("none") && vals.length > 1) out.push(`${w}: '${spec.question}' cannot combine None with other choices.`);
      if (spec.type === "integer" && !(Number.isInteger(v) && v >= 0)) out.push(`${w}: '${spec.question}' must be a whole number.`);
      if (spec.type === "number" && !(typeof v === "number" && Number.isFinite(v) && v >= 0)) out.push(`${w}: '${spec.question}' must be a number.`);
    }
    if (a.protocol_doi && !String(a.protocol_doi).startsWith("10.")) out.push(`${w}: protocol DOI should start with 10.`);
    if (a.nmr_field_mhz && !(a.nmr_field_mhz >= 40 && a.nmr_field_mhz <= 1300)) out.push(`${w}: NMR field strength should be between 40 and 1300 MHz.`);
    if (typeof a.fdr_percent === "number" && a.fdr_percent > 20) out.push(`${w}: give FDR as a percentage (1 for 1%).`);
    return out;
  }

  // ------------------------------------------------------------------ output
  function clean(o) {
    if (Array.isArray(o)) return o.map(clean);
    if (o && typeof o === "object") {
      const r = {};
      for (const [k, v] of Object.entries(o)) {
        if (v === "" || v === null || (Array.isArray(v) && !v.length)) continue;
        r[k] = clean(v);
      }
      return r;
    }
    return o;
  }
  /* Every control needs an accessible name: controls inside a repeated row or a wrapper take the
     text of their question as their label for screen readers. */
  function nameControls() {
    $$("#deposit-form input:not([type=hidden]), #deposit-form select, #deposit-form textarea").forEach((n) => {
      if ((n.labels && n.labels.length) || n.getAttribute("aria-label")) return;
      const f = n.closest(".field");
      const lab = f && $(":scope > label", f);
      const t = lab ? lab.textContent.replace(/\s*\*\s*$/, "").trim() : (n.placeholder || "");
      if (t) n.setAttribute("aria-label", t);
    });
  }

  function changed(initial = false) {
    nameControls();
    const d = collect();
    const errs = check(d);
    const out = clean(d);
    out.format = FORMAT;
    $("#json-preview").textContent = JSON.stringify(out, null, 2);
    const ic = $("#info-count");
    if (ic) ic.textContent = `${(d.additional_information || "").length} of 3,000 characters`;
    const box = $("#problems");
    box.replaceChildren();
    if (!errs.length) box.append(el("p", { class: "ok", text: "All checks passed. Submit when ready." }));
    else if (!showProblems) box.append(el("p", { class: "help", text: `${errs.length} item${errs.length === 1 ? "" : "s"} still to complete. Press a submit button to see the list.` }));
    else box.append(el("p", { text: "Please fix:" }), el("ul", {}, errs.map(([sec, m]) => el("li", {}, el("a", { href: `#${sec}`, text: m })))));
    const emb = radioVal(document, "visibility") === "embargo";
    const pub = $("#submit-public"), priv = $("#submit-private");
    pub.hidden = emb;
    priv.hidden = !emb;
    $("#submit-note").textContent = emb
      ? "Embargoed deposits are sealed (encrypted) in your browser before submission. Only the AOA ID and the embargo date are public until the date."
      : "Submitting opens GitHub with your deposit filled in (a free GitHub account is needed). No account? Download the file and email it to the Atlas address shown at the foot of every page.";
    if (!initial) { try { localStorage.setItem(STORE, JSON.stringify(out)); } catch (_) { /* storage unavailable */ } }
    return { d: out, errs };
  }
  const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)));
  const unb64 = (str) => Uint8Array.from(atob(str), (c) => c.charCodeAt(0));
  /* Seal an embargoed deposit in the browser: a one-time AES-256-GCM key encrypts the file and the
     Atlas public key (RSA-OAEP-256) wraps that key. Only the intake workflow holds the private key. */
  async function seal(text, spki) {
    const pub = await crypto.subtle.importKey("spki", unb64(spki), { name: "RSA-OAEP", hash: "SHA-256" }, false, ["encrypt"]);
    const raw = crypto.getRandomValues(new Uint8Array(32));
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const aes = await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["encrypt"]);
    const data = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, aes, new TextEncoder().encode(text));
    const key = await crypto.subtle.encrypt({ name: "RSA-OAEP" }, pub, raw);
    return JSON.stringify({ format: "aoa-deposit-encrypted/1", alg: "RSA-OAEP-256+A256GCM", key: b64(key), iv: b64(iv), data: b64(data) });
  }
  async function trySubmit(kind) {
    showProblems = true;
    const { d, errs } = changed();
    if (errs.length) { $("#problems").scrollIntoView({ behavior: "smooth", block: "center" }); return; }
    // Open the tab now, while the click still counts as the user's action; fill in its address after sealing.
    const win = window.open("", "_blank");
    if (win) win.opener = null;
    const cfg = V.config || {};
    const repo = cfg.repository_url ? cfg.repository_url.replace(/\/$/, "") + "/issues/new" : "";
    let text = JSON.stringify(d, null, 1);
    let base = repo;
    let title = "Deposit: " + d.title.slice(0, 150);
    if (kind === "private") {
      if (cfg.deposit_public_key && repo && window.crypto && crypto.subtle) {
        try { text = await seal(JSON.stringify(d), cfg.deposit_public_key); } catch (_) { text = ""; }
        title = "Embargoed deposit";
        if (!text) { base = ""; }
      } else {
        base = cfg.private_intake_url || "";
      }
    }
    if (!base) {
      if (win) win.close();
      const mail = cfg.contact_email;
      download(d);
      $("#submit-note").textContent = mail
        ? `Online submission is not available for this deposit. The deposit file has been downloaded: email it to ${mail}.`
        : "Online submission is not set up yet. The deposit file has been downloaded; keep it for when the Atlas opens.";
      return;
    }
    const sep = base.includes("?") ? "&" : "?";
    const head = `${base}${sep}template=deposit.yml&title=${encodeURIComponent(title)}`;
    let url = `${head}&deposit=${encodeURIComponent(text)}`;
    if (url.length > URL_LIMIT) {
      url = head;
      copy(text);
      $("#submit-note").textContent = kind === "private"
        ? "Your sealed deposit has been copied. On GitHub, paste it into the Deposit file box, then press Submit new issue. Only the Atlas can read it."
        : "Your deposit is long, so it has been copied. On GitHub, paste it into the Deposit file box, then press Submit new issue.";
    } else if (kind === "private") {
      $("#submit-note").textContent = "Your deposit was sealed in this browser before leaving it. The GitHub issue shows only unreadable text; only the Atlas intake can open it.";
    }
    if (win) win.location.href = url; else window.location.href = url;
  }
  function copy(text) {
    if (navigator.clipboard) navigator.clipboard.writeText(text).catch(() => {});
  }
  function download(d) {
    const blob = new Blob([JSON.stringify(d, null, 2)], { type: "application/json" });
    const a = el("a", { href: URL.createObjectURL(blob), download: `aoa-deposit-${new Date().toISOString().slice(0, 10)}.json` });
    document.body.append(a); a.click(); a.remove();
  }

  // ------------------------------------------------------------------ events
  function wire() {
    const form = $("#deposit-form");
    form.addEventListener("change", (ev) => {
      const t = ev.target;
      const assay = t.closest(".assay");
      if (assay && (t.dataset.redraw || t.name === "instrument_vendor")) {
        assay._draw(readAssay(assay));
        numberAssays();
      }
      // show or hide "Other" boxes next to their control
      const ctl = t.closest(".field");
      if (ctl) {
        const ob = $(":scope > div > .other-box, :scope > .other-box", ctl) || $(".other-box", ctl);
        if (ob && t.name && !t.name.endsWith("_other") && !t.name.startsWith("dep_")) {
          const on = t.type === "checkbox" ? $$(`input[name="${t.name}"]:checked`, ctl).some((n) => n.value === "other") : t.value === "other";
          ob.hidden = !on;
        }
      }
      if (t.name === "dep_repo") $(".other-box", t.closest(".rep-row")).hidden = t.value !== "other";
      if (t.name === "visibility") $("#embargo-box").hidden = t.value !== "embargo";
      if (t.name === "eth_approval") $("#approvals-box").hidden = t.value !== "approved";
      if (t.name === "eth_benefit") $("#permits-box").hidden = t.value !== "permits_held";
      if (t.name === "has_material") $("#material-box").hidden = !t.checked;
      if (t.name === "fund_none" && t.checked) rows("funders").forEach((r) => { $$("input,select", r).forEach((n) => { n.value = ""; }); });
      changed();
    });
    form.addEventListener("input", (ev) => { if (ev.target.matches("input[type=text],textarea,input[type=number],input[type=date]")) changed(); });
    form.addEventListener("submit", (ev) => ev.preventDefault());
    $("#add-assay").addEventListener("click", () => {
      const prev = $$("#assays > .assay").pop();
      const seed = prev ? (({ omics_type, platform, instrument_vendor, instrument_model }) => ({ omics_type, platform, instrument_vendor, instrument_model }))(readAssay(prev)) : {};
      $("#assays").append(assayBlock(seed));
      numberAssays();
      changed();
    });
    $("#submit-public").addEventListener("click", () => trySubmit("public"));
    $("#submit-private").addEventListener("click", () => trySubmit("private"));
    $("#copy-json").addEventListener("click", () => { copy($("#json-preview").textContent); $("#submit-note").textContent = "Deposit file copied."; });
    $("#download-json").addEventListener("click", () => download(JSON.parse($("#json-preview").textContent)));
    $("#clear-form").addEventListener("click", () => {
      if (!confirm("Clear every answer on this form?")) return;
      try { localStorage.removeItem(STORE); } catch (_) { /* ignore */ }
      showProblems = false;
      build({});
    });
    $("#load-file").addEventListener("change", async (ev) => {
      const f = ev.target.files[0];
      if (!f) return;
      try {
        const d = JSON.parse(await f.text());
        if (d.format !== FORMAT) throw new Error("not a deposit file");
        showProblems = true;
        build(d);
      } catch (_) {
        alert("That file is not an Atlas deposit file.");
      }
    });
  }

  async function init() {
    const get = (p) => fetch(p).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const [terms, methods, ins, sw, repos, world, africa, config] = await Promise.all([
      get("data/vocab-terms.json"), get("data/vocab-methods.json"), get("data/vocab-instruments.json"),
      get("data/vocab-software.json"), get("data/vocab-repositories.json"), get("data/world.json"),
      get("data/countries.json"), get("data/config.json"),
    ]);
    if (!terms || !methods || !world) {
      $("#deposit-form").replaceChildren(el("p", { class: "note", text: "The form could not load its vocabularies. Reload the page; if this persists, open it from the Atlas website rather than from a file." }));
      return;
    }
    Object.assign(V, {
      terms, methods, instruments: (ins || {}).instruments || [], software: (sw || {}).software || [],
      repos: (repos || {}).repositories || [], world, config: config || {},
      africa: (Array.isArray(africa) ? africa : (africa && africa.countries) || []).map((c) => c.iso3),
    });
    const n = (V.config || {}).notice || {};
    if (n.text && !(n.until && n.until < new Date().toISOString().slice(0, 10))) {
      document.body.insertBefore(el("div", { class: "notice", role: "status", text: n.text }), document.body.firstChild);
    }
    let draft = {};
    try { draft = JSON.parse(localStorage.getItem(STORE) || "{}"); } catch (_) { draft = {}; }
    build(draft);
    wire();
  }
  init();
})();
