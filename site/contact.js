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


  // Follow links in every page footer (one place to change them).
  const FOLLOW = [["Bluesky", "https://bsky.app/profile/africanomicsatlas.org"], ["LinkedIn", "https://www.linkedin.com/company/african-omics-atlas/"]];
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
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", addFollow); else addFollow();

  window.aoaContact = apply;
  fetch(cfgUrl).then((r) => (r.ok ? r.json() : {})).catch(() => ({})).then((cfg) => {
    email = (cfg && cfg.contact_email) || null;
    apply(document);
  });
})();
