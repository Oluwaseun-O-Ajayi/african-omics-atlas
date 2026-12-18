/* Fills the live parts of about.html: the accuracy figures, the data build line, the citation and the
   reach totals. Reads data/summary.json and data/config.json, the same files the home page uses. */
(function () {
  "use strict";
  const $ = (q) => document.querySelector(q);
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  Promise.all([
    fetch("data/summary.json").then((r) => r.json()),
    fetch("data/config.json").then((r) => (r.ok ? r.json() : {})).catch(() => ({})),
  ]).then(([summary, config]) => {
    if (config.cite && config.cite.atlas) $("#cite-atlas").textContent = config.cite.atlas;
    if (config.repository_url) document.querySelectorAll(".repo-link").forEach((a) => { a.href = config.repository_url; });
    const acc = summary.accuracy || {};
    const FR = window.AOA_LANG === "fr";
    const SHORT_FR = { "in scope": "dans le champ", "omics types": "types omiques", "sample origin": "origine des échantillons",
      "first author's country": "pays du premier auteur", "last author's country": "pays du dernier auteur" };
    const pct = (x) => (100 * x).toFixed(1).replace(".", FR ? "," : ".") + (FR ? " %" : "%");
    const accParts = [];
    if (acc.precision) {
      const f = acc.precision.fields || {};
      const shown = Object.values(f).filter((v) => v.assessed).map((v) => FR
        ? `${SHORT_FR[v.short] || v.short || v.label} : ${pct(v.rate)} (IC à 95 % : ${pct(v.ci95[0])} à ${pct(v.ci95[1])} ; ${v.correct} sur ${v.assessed})`
          + (v.missing ? `, et ${v.missing} fiches laissaient le champ vide alors que l'article le renseigne` : "")
        : `${v.short || v.label}: ${pct(v.rate)} (95% CI ${pct(v.ci95[0])} to ${pct(v.ci95[1])}; ${v.correct} of ${v.assessed})`
          + (v.missing ? `, and ${v.missing} records left it empty although the article gives it` : ""));
      if (shown.length) accParts.push(FR
        ? `Indexation automatique, vérifiée à la main sur ${acc.precision.sample_size} fiches tirées au hasard (${acc.precision.date}) : ${shown.join(" ; ")}.`
        : `Automatic indexing, checked by hand on ${acc.precision.sample_size} randomly chosen records (${acc.precision.date}): ${shown.join("; ")}.`);
    }
    (acc.recall || []).forEach((r) => accParts.push(FR
      ? `Par rapport à ${r.name} (${r.reference_size} études, ${r.date}) : ${pct(r.recall_harvest)} trouvées par la collecte (IC à 95 % : ${pct(r.ci95_harvest[0])} à ${pct(r.ci95_harvest[1])}), ${pct(r.recall_atlas)} déjà dans l'Atlas.`
      : `Against ${r.name} (${r.reference_size} studies, ${r.date}): ${pct(r.recall_harvest)} found by the harvest (95% CI ${pct(r.ci95_harvest[0])} to ${pct(r.ci95_harvest[1])}), ${pct(r.recall_atlas)} already in the Atlas.`));
    if (accParts.length && !(acc.recall || []).length) accParts.push(FR
      ? "Une mesure de la couverture de la collecte par rapport à des listes de référence indépendantes est en préparation."
      : "A measure of how completely the harvest covers the published literature, against independent reference lists, is in preparation.");
    if (accParts.length) $("#accuracy").textContent = accParts.join(" ");
    $("#build-info").textContent = `Data built ${summary.generated} from revision ${summary.revision}: ${summary.totals.studies} studies (${summary.totals.verified} verified, ${summary.totals.indexed} indexed).`;
    const state = { summary };
    function renderReach() {
      const R = (state.summary || {}).reach || {};
      const t = state.summary.totals;
      const items = [
        [t.studies, "studies in the Atlas"], [t.author_deposits, "studies deposited by authors"], [t.distinct_depositors, "distinct depositors"],
        [R.literature_mentions, "articles that mention the Atlas"], [R.repo_visitors_14d, "repository visitors, last 14 days"],
        [R.zenodo_downloads, "downloads of archived releases"], [R.release_downloads, "release file downloads"],
      ].map(([v, l]) => [v && typeof v === "object" ? v.value : v, l]).filter(([v], i) => v !== undefined && v !== null && (i === 0 || Number(v) > 0));  // a count appears once it is above zero
      $("#reach").innerHTML = items.map(([v, l]) => `<div class="stat"><div class="value">${esc(Number(v).toLocaleString())}</div><div class="label">${esc(l)}</div></div>`).join("");
    }
    renderReach();
  }).catch(() => {});
})();
