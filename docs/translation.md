# Translation

The website is in English and French. A visitor switches with the **Français / English** link at the end of the menu; the choice is remembered in their browser. A link can also open a page in French directly by adding `?lang=fr` to the address.

## How it works

- `site/i18n/fr.json` holds every French text, keyed by the English text it replaces. Pages and scripts stay in English and need no change: `site/i18n.js` replaces each matching text on the page, including text the page scripts add later (filters, charts, form messages).
- Sentences that contain numbers are matched by the patterns at the end of the file (`_patterns`): a regular expression for the English sentence and its French form, with `$1`, `$2` for the numbers.
- The report page is written in both languages at each build (`report.html`, `report.fr.html`) by `scripts/report.py`; its French text is in the `T["fr"]` block of that file.
- Study data are never translated: titles, names, institutions, and the methods vocabulary of the deposit form (instrument, ionisation and acquisition terms), which follows the international PSI-MS terms used in English by francophone laboratories as well.
- The guides under `docs/` are in English and French (`docs/fr/`). Each French guide links to the English original, which prevails if the two differ.

## Review

The French text was written for the Atlas and has not yet been reviewed by a native French-speaking scientist. Ask a francophone colleague (ideally from West or Central Africa) to read the home page, the deposit form, the report and the guides in French and send corrections.

## Correcting or adding a translation

Program: a text editor (VS Code).

1. Open `site/i18n/fr.json`. Find the English text (Ctrl+F) and change the French text after the colon. Keep the quotation marks and the comma at the end of the line.
2. If an English text still shows on a French page, add a line: `"English text exactly as shown": "texte français",`.
3. Check: open the page with `?lang=fr` after the site rebuilds. The automatic tests (the `validate` workflow) check that the file is still valid.

## Adding a language

Copy `fr.json` to, for example, `pt.json` or `ar.json`, translate the values, then add the language code to the list in `site/i18n.js` (`["en", "fr"]`) and to the switch link. Arabic is written right to left and also needs `dir="rtl"` set on the page when it is chosen.
