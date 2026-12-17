/* Language switch: English (default) and French.
   Translations live in i18n/fr.json, keyed by the English text, so pages and scripts stay in English
   and need no changes: every text node and label that matches a key is shown in French, including
   content the page scripts add later. Study data (titles, names, methods vocabulary) are not translated. */
(function () {
  "use strict";
  const KEY = "aoa-lang";
  /* Resolve the dictionary next to this script, so pages in sub-folders (s/, docs/) find it too. */
  const BASE = document.currentScript ? new URL(".", document.currentScript.src).href : "";
  const params = new URLSearchParams(window.location.search);
  let saved = null;
  try { saved = localStorage.getItem(KEY); } catch (_) { /* storage unavailable */ }
  let lang = params.get("lang") || saved || "en";
  if (!["en", "fr"].includes(lang)) lang = "en";
  if (params.get("lang")) { try { localStorage.setItem(KEY, lang); } catch (_) { /* ignore */ } }
  /* Guides exist as separate English and French pages. A reader who has chosen a language is taken to that
     page; a reader with no choice yet who lands on a French page (from a search, say) stays in French. */
  const pageLang = (document.documentElement.lang || "en").slice(0, 2);
  if (!saved && !params.get("lang") && pageLang === "fr") lang = "fr";
  window.AOA_LANG = lang;
  const other = document.documentElement.getAttribute(lang === "fr" ? "data-fr-version" : "data-en-version");
  if (other && pageLang !== lang) { window.location.replace(other + window.location.hash); return; }

  function addSwitch() {
    const ul = document.querySelector(".site-header nav ul");
    if (!ul || document.getElementById("lang-switch")) return;
    const li = document.createElement("li");
    const a = document.createElement("a");
    a.id = "lang-switch";
    a.href = "#";
    a.lang = lang === "fr" ? "en" : "fr";
    a.textContent = lang === "fr" ? "English" : "Français";
    a.setAttribute("translate", "no");
    a.addEventListener("click", (ev) => {
      ev.preventDefault();
      try { localStorage.setItem(KEY, lang === "fr" ? "en" : "fr"); } catch (_) { /* ignore */ }
      const u = new URL(window.location.href);
      u.searchParams.delete("lang");
      window.location.href = u.toString();
    });
    li.append(a);
    ul.append(li);
  }

  function start() {
    addSwitch();
    if (lang === "en") return;
    document.documentElement.lang = "fr";
    document.querySelectorAll('a[href$="report.html"]').forEach((a) => { a.href = a.getAttribute("href").replace(/report\.html$/, "report.fr.html"); });
    fetch(BASE + "i18n/fr.json").then((r) => r.json()).then((dict) => {
      const patterns = (dict._patterns || []).map(([re, rep]) => [new RegExp(re), rep]);
      const done = new Set(Object.values(dict).filter((v) => typeof v === "string"));
      const SKIP = new Set(["SCRIPT", "STYLE", "PRE", "CODE", "TEXTAREA"]);
      const tr = (s) => {
        const core = s.replace(/\s+/g, " ").trim();
        if (!core || done.has(core)) return null;
        if (Object.prototype.hasOwnProperty.call(dict, core) && typeof dict[core] === "string") return s.replace(s.trim(), dict[core]);
        let out = core;
        for (const [re, rep] of patterns) if (re.test(out)) out = out.replace(re, rep);
        return out === core ? null : s.replace(s.trim(), out);
      };
      const blocked = (el) => !el || (el.closest && el.closest('[translate="no"]')) || SKIP.has(el.nodeName);
      const node = (n) => {
        if (n.nodeType === 3) {
          if (blocked(n.parentElement)) return;
          const t = tr(n.nodeValue);
          if (t !== null && t !== n.nodeValue) n.nodeValue = t;
          return;
        }
        if (n.nodeType !== 1 || blocked(n)) return;
        for (const at of ["placeholder", "aria-label", "title", "alt"]) {
          const v = n.getAttribute(at);
          if (v) { const t = tr(v); if (t !== null) n.setAttribute(at, t); }
        }
        n.childNodes.forEach(node);
      };
      const t = tr(document.title);
      if (t) document.title = t;
      node(document.body);
      new MutationObserver((muts) => muts.forEach((m) => {
        if (m.type === "characterData") node(m.target);
        else if (m.type === "attributes") node(m.target);
        else m.addedNodes.forEach(node);
      })).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true,
        attributeFilter: ["placeholder", "aria-label", "title"] });
    }).catch(() => { /* translation unavailable: the page stays in English */ });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
