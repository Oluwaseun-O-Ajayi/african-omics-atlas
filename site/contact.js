/* Fills in the Atlas contact address from data/config.json (set contact_email in atlas.config.json).
   <a data-contact>                      becomes a mailto link showing the address.
   <a data-mail-subject="..." data-mail-body="...">  becomes a mailto link with that subject and body.
   <a data-invite-subject="..." data-invite-body="...">  becomes a mailto link with no recipient (the user adds one).
   Elements with data-needs-contact are hidden while no address is configured; elements with
   data-no-contact are shown only then. */
(function () {
  "use strict";
  const here = document.currentScript ? document.currentScript.src : location.href;
  const cfgUrl = new URL("data/config.json", here).href;
  let email = null;

  function mailto(to, subject, body) {
    const q = [];
    if (subject) q.push("subject=" + encodeURIComponent(subject));
    if (body) q.push("body=" + encodeURIComponent(body));
    return "mailto:" + (to || "") + (q.length ? "?" + q.join("&") : "");
  }

  function apply(root) {
    const scope = root || document;
    scope.querySelectorAll("[data-needs-contact]").forEach((el) => { el.hidden = !email; });
    scope.querySelectorAll("[data-no-contact]").forEach((el) => { el.hidden = !!email; });
    if (email) {
      scope.querySelectorAll("a[data-contact]").forEach((a) => { a.href = mailto(email); a.textContent = email; });
      scope.querySelectorAll("a[data-mail-subject]").forEach((a) => {
        a.href = mailto(email, a.getAttribute("data-mail-subject"), (a.getAttribute("data-mail-body") || "").replace(/\\n/g, "\n"));
      });
    }
    scope.querySelectorAll("a[data-invite-subject]").forEach((a) => {
      a.href = mailto("", a.getAttribute("data-invite-subject"), (a.getAttribute("data-invite-body") || "").replace(/\\n/g, "\n"));
    });
  }

  // "Copy link" buttons: copy the address and confirm in the button itself.
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest && ev.target.closest("[data-copy]");
    if (!b) return;
    const url = b.getAttribute("data-copy");
    const done = () => { const t = b.textContent; b.textContent = "Copied"; setTimeout(() => { b.textContent = t; }, 2000); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(done, () => window.prompt("Copy this link:", url));
    } else {
      window.prompt("Copy this link:", url);
    }
  });



  // Light or dark theme: follows the device until the reader chooses; the choice is kept on this device.
  const THEME_KEY = "aoa-theme";
  const rootEl = document.documentElement;
  const media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  function savedTheme() { try { return localStorage.getItem(THEME_KEY); } catch (e) { return null; } }
  function setTheme(t) {
    if (t === "light" || t === "dark") rootEl.setAttribute("data-theme", t); else rootEl.removeAttribute("data-theme");
  }
  function effectiveTheme() { return rootEl.getAttribute("data-theme") || (media && media.matches ? "dark" : "light"); }
  setTheme(savedTheme());
  const SUN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>';
  const MOON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>';
  function themeLabel(fr) {
    const next = effectiveTheme() === "dark" ? "light" : "dark";
    if (fr) return next === "dark" ? "Thème sombre" : "Thème clair";
    return next === "dark" ? "Dark" : "Light";
  }
  function addThemeSwitch() {
    const ul = document.querySelector(".site-header nav ul");
    if (!ul || document.getElementById("theme-switch")) return;
    const fr = (window.AOA_LANG || rootEl.lang || "").slice(0, 2) === "fr";
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button"; b.id = "theme-switch";
    const paint = () => {
      const toDark = effectiveTheme() !== "dark";
      b.innerHTML = (toDark ? MOON : SUN) + "<span>" + themeLabel(fr) + "</span>";
      b.setAttribute("aria-label", fr ? (toDark ? "Passer au thème sombre" : "Passer au thème clair") : (toDark ? "Switch to dark theme" : "Switch to light theme"));
    };
    b.addEventListener("click", () => {
      const t = effectiveTheme() === "dark" ? "light" : "dark";
      setTheme(t);
      try { localStorage.setItem(THEME_KEY, t); } catch (e) { /* private mode: applies to this page only */ }
      paint();
      document.dispatchEvent(new CustomEvent("aoa-theme"));
    });
    if (media && media.addEventListener) media.addEventListener("change", paint);
    paint();
    li.appendChild(b);
    ul.appendChild(li);
  }

  // Follow links in every page footer (one place to change them).
  const FOLLOW = [["LinkedIn", "https://www.linkedin.com/company/african-omics-atlas/"], ["Bluesky", "https://bsky.app/profile/africanomicsatlas.org"], ["X", "https://x.com/africanomicsatl"], ["Instagram", "https://www.instagram.com/africanomicsatlas/"]];
  function addFollow() {
    document.querySelectorAll("footer").forEach((f) => {
      if (f.querySelector(".footer-follow")) return;
      const p = document.createElement("p");
      p.className = "footer-follow";
      const fr = (window.AOA_LANG || document.documentElement.lang || "").slice(0, 2) === "fr";
      p.appendChild(document.createTextNode(fr ? "Suivre l\u2019Atlas : " : "Follow the Atlas: "));
      FOLLOW.forEach(([name, url], i) => {
        if (i) { const s = document.createElement("span"); s.setAttribute("aria-hidden", "true"); s.textContent = " \u00b7 "; p.appendChild(s); }
        const a = document.createElement("a"); a.href = url; a.rel = "me noopener"; a.textContent = name; p.appendChild(a);
      });
      (f.firstElementChild || f).appendChild(p);
    });
  }
  const onReady = () => { addFollow(); addThemeSwitch(); };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", onReady); else onReady();

  window.aoaContact = apply;
  fetch(cfgUrl).then((r) => (r.ok ? r.json() : {})).catch(() => ({})).then((cfg) => {
    email = (cfg && cfg.contact_email) || null;
    apply(document);
  });
})();
