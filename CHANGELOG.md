# Changelog

Changes to definitions in `docs/curation-guide.md` change published indicators and are always listed here.

## Unreleased

## 1.1.1 (2026-12-20)

- Zenodo archives the Atlas as a dataset (.zenodo.json), in the African Omics Atlas community.
- AOA000483 records its sampling site, Victoria, Seychelles, as the article states.
- Tests skip the local working folders candidates/verify and candidates/curation.

## 1.1.0 (2026-12-20)

- Launch release: 553 studies from 37 African countries, 548 verified field by field against the relevant article sections.
- Verification batches 10 to 22 completed; AOA000483 records its sampling site (Victoria, Seychelles).
- Withdrawn after re-reading the articles: AOA000476 (retracted by the journal), and AOA000073, AOA000094, AOA000179, AOA000185, AOA000192, AOA000226, AOA000305, AOA000485, AOA000491 and AOA000524 as out of scope under the curation guide.
- Catalog filter "How it entered the Atlas" lists only routes of entry; record pages say "Not yet reviewed" or "Not stated in the article" consistently.
- Critique, translation and governance guides updated in English and French.

- Home page: "and N more" under each contribution card now opens the rest of the list. About page: wording on curators and second checks; the harvest's completeness measure is described as in preparation.
- Release 1.0.0 archived on Zenodo (concept DOI 10.5281/zenodo.25362048, community african-omics-atlas); the citation, About page and site data carry the DOI.
- Home page: a section saying what the Atlas is and what it holds.
- Headline figures, latest studies, chart titles and the contact address are now in the pages themselves, so search engines and readers without JavaScript see them.
- Citation: no version number is cited until a release is archived with a DOI; the About page and the report say to cite the date of access until then.
- Curation sheet: now lists every live record, indexed first and verified after, so verified records can be rechecked. A recheck rewrites only the fields the curator changed, keeps method details, permits and notes, and records the curator and date. A Checked by column names the curator of each row.
- Report: each finding also gives the share among verified records alone, so values taken from publisher metadata can be compared with checked ones; the method section says where indexed values come from.
- About page: states that the completeness of the harvest has not yet been measured against an independent reference list.
- Records: 125 verified records now carry their verification date as last modified; three titles and two author names published in capitals are written in normal case; AOA000241 records its last named author (Thomas J. Scriba) instead of a cohort study group. Group authors named in the plural are now recognised by the pipeline.
- Withdrawn records are no longer listed in the sitemap and ask search engines not to index them; record pages describe the study (title, journal, year) to search engines.
- Internal setup notes removed from the public repository.
- Wording of verification corrected (definition change): batch verification checks each field against the relevant article sections (author list and affiliations, methods, data availability, funding, ethics and acknowledgements), not every page of the article. The site, guides, vocabulary and the notes of 137 verified records now say so. No field values changed.
- All twelve guides (accuracy, translation, governance, contributor terms, privacy, curation guide, deposit guide, ownership and continuity, critique, sustainability, security, research use) are now also in French (docs/fr/), published as <guide>.fr.html. The language switch moves between the two versions; each French page states that the English original prevails.
- Guide pages: the language switch now appears on them, and text no longer touches the screen edge on phones.
- Deposit guide: button and menu names match the form.

- AOA000182 withdrawn as a duplicate of AOA000175: the publisher registered the same article under two DOIs.
- A branded "Page not found" page replaces GitHub's default.
- Guide pages carry a description for search engines; every page's link preview uses the Atlas domain.
- Journal names: lower-case words are capitalised even when the name has a brand prefix (PLoS Neglected Tropical Diseases; npj and eLife kept).
- Phones: the menu fits on two lines; the theme switch shows its icon only.

- Curation sheet: run/make_curation_sheet.py writes every indexed record to a spreadsheet with its current values; run/apply_curation_sheet.py turns rows marked Verify into verified records after checking each value.
- Stored titles no longer carry publisher markup, and repeated spaces in names were removed (14 records).

- Footer follow links now include X and Instagram.
- Light and dark theme switch in the menu on every page; the choice is kept on the reader's device, and the site follows the device setting until then.
- Menu items in bold; on phones the menu wraps onto extra lines instead of hiding items off screen.
- Home page: the four facts every record shows are set out beside the search; the hero buttons no longer repeat "Add your study".
- Titles no longer show publisher markup such as <i>; journal names are shown as published (Scientific Reports, not "Scientific reports").
- Unchecked records say "Not yet recorded" instead of "Not stated in article", which is a finding only a full-text check can make.
- The embargo-release workflow skips quietly until the private intake repository is set up, instead of failing every day.

- Every page footer links to the Atlas on Bluesky (@africanomicsatlas.org) and LinkedIn.

- Verification batches 8 and 9 (12 December 2026): thirty-four more records checked field by field against the relevant sections of the open-access article.

- Verification batch 7 (12 December 2026): fourteen more records checked field by field against the relevant sections of the open-access article.
- Website address moved to https://africanomicsatlas.org.

- Verification batch 5 (11 December 2026): twenty more records checked field by field against the relevant sections of the open-access article. The export now includes every back-matter statement (funding, ethics, data), so records held for missing statements are re-exported in full.

- Verification batch 4 (11 December 2026): thirty-six more records checked field by field against the relevant sections of the open-access article; four held for statements not in the exported text.

- Citations rewritten in the standard data-citation form: "Ajayi, O. O. (year). African Omics Atlas (Version x.y.z) [Data set]. DOI", with each record cited as part of the release. CITATION.cff updated for release 1.0.0 (15 December 2026) at africanomicsatlas.org.
- Pre-launch review of the website and public documents: "beta" label removed; home-page summary no longer claims to hold every study; ownership statement clarifies that code and data are openly licensed; contributor terms finalised; governance, limitations and continuity pages brought in line with the one-curator verification rule and the services actually configured; accuracy figures and remaining record-page labels translated into French.

- Verification batch 3 (11 December 2026): thirteen more records checked field by field against the relevant sections of the open-access article.

- Verification batch 2 (11 December 2026): fourteen more records checked field by field against the relevant sections of the open-access article, including AOA000489 carried over from batch 1.

- Funding rule: support named only for open-access publication is noted but not counted as research funding (curation guide, Funding). Applied first in verification batch 1.
- Verification batch 1 (10 December 2026): twenty records checked field by field against the relevant sections of the open-access article. Each is set to verified once its authorship is confirmed from the article's author list; organism group corrected for eight.

- Sample origin filled for 113 records from the Methods of each article (10 December 2026): 107 with the country where samples were collected, grown or recruited, and 6 laboratory strains or cell cultures marked as having no sampling country. Ten records that name only a shop or an imported product are left for a decision from the article.
- Home-page heading now reads "The open, global reference for omics research involving Africa". A "Contribute" line in every footer linking to the deposit form, facility registration and curator roles. The home page no longer overflows on narrow phones in French.

- Verification rule (7 December 2026, before public launch): a record is verified when one curator has checked every field against the relevant article sections. A second curator's confirmation is recorded as a second check (new optional field provenance.second_check) and shown on the record page. This replaces the requirement of two curators for every verification until the curator team is formed.

- Removed time estimates for depositing a study or registering a facility; the deposit form keeps a draft so it can be finished later. Email and web-address fields in forms now match the others. Reach figures on the Method page appear once they are above zero.

- Home page redesigned: a search box and the country map beside the heading; four headline figures instead of six; a "Recently added" list; the catalog directly after them, before the charts. The duplicate omics-type chart and the second row of figures are removed.
- Outside-Africa values use an earth ochre instead of orange, so international work does not read as a warning (the palette was checked for colour-vision deficiency).
- Catalog entries show the four facts on one short line.
- Shorter menu on every page (Catalog, Explore, Facilities, Report, About, Get involved) with "Add your study" as a button; on phones the menu scrolls in one row.
- Plain wording for the overall ownership score on the home page.

- Record pages show how many authors have their main affiliation in Africa, and name a first or last author whose African affiliation is a secondary one. The leadership rule is unchanged (main affiliation of the first and last authors).

- First measured accuracy: 200 randomly chosen auto-indexed records were checked twice against the articles, with every disagreement settled by the curator. Results are published on the Method page with 95% confidence intervals; a field the record leaves empty although the article gives it is counted as missing, apart from errors.
- Corrections from the check: 20 out-of-scope records withdrawn; sample country added to 58 records; author affiliation order corrected on 13 records (the first affiliation decides leadership); omics types corrected on 4 records.
- Automatic indexing no longer accepts conference abstracts (recognised by DOI), protocols, case reports, ZooMS or MALDI-TOF identification studies.
- Record pages say "Not yet recorded" instead of "Not stated" for a field that automatic indexing did not find; "Not stated in article" is kept for checked records.
- run/scope_scan.py lists indexed records for a person to check (possible scope problems, author order, missing sample country) without changing any record.

- The home page is shorter: Method, Data and reuse, and Sustainability move to a new page, about.html, linked from the menu; the Deposit and Contribute sections become one "Take part" section. All menu and citation links point to the new page.
- Home-page heading: "The open, citable record of omics research involving Africa".
- Record pages say "Method details recorded: 23 of 31 checklist items" instead of a percentage score, and explain that a missing item may not yet be extracted; the catalog filter is renamed to match.
- Record pages offer a badge ("Listed in the African Omics Atlas") with code to copy into a website or CV.
- The build writes llms.txt, a plain guide to the Atlas and its data for AI assistants and search tools.
- run/author_outreach.py lists corresponding authors of verified (and optionally recent African-led) studies for personal launch emails.

- Record pages list up to five related studies, chosen from shared topic, organism, sample country, keywords, lead institution and omics type (no reading history is used), and offer plain share links (copy, LinkedIn, Bluesky, X, WhatsApp) with no third-party scripts.
- Every page footer has a Suggestions and feedback link.

- Three extract-profiling records withdrawn on 3 December (AOA000590, AOA000599, AOA000607) are reinstated: they meet the published rule (untargeted, or at least 20 compounds).

- Automatic indexing now needs an omics-scale word in the title (proteomics, metabolomics, metabolite profiling and similar). Titles that only say metabolic or metabolism, natural-product isolation titles and in-silico titles go to a curator instead.

- **Funding definitions:** an article stating that the work received no external funding is shown as "No external funding (stated in article)", counted in the report and left out of the funding share. Funders of auto-indexed records are filled from publisher funding metadata (evidence `structured_metadata`), with funder countries only when every funder's country is known. Exports gain `funders` and `funding_evidence` columns.
- **Retractions:** indexed and verified records are checked weekly against the OpenAlex retraction flag; retracted articles keep their identifier, are tagged and leave all counts; records by the same authors with overlapping titles are listed for a curator.
- **Automatic indexing:** studies whose only platform is infrared or Raman spectroscopy go to a curator, because spectra do not name analytes and omics scale has to be judged from the methods.
- **Scope shown:** the homepage and report give the number of African countries and territories represented out of the 55 searched, and say that every publication year is searched.
- **Facilities directory:** the country and platform filters list every African country and every platform, as the catalog filters do, whether or not a facility is registered yet.
- **Facilities from studies:** measurement facility names are read from the Methods of open full-text articles; the facilities directory lists African facilities named in studies before they register, marked as not yet confirmed, with a button that starts their registration.
- **Easier to use:** buttons at the top of the homepage to search, add a study or find a facility; the menu wraps on phones so every page and the language switch stay visible, and is the same on every page; the catalog shows 50 studies at a time; larger tap targets on forms.
- **Faster homepage:** the homepage loads a slim copy of each record; the remaining words for search load on first search. Full records are unchanged in study pages, the API and downloads.
- **Feeds** are titled "newly added studies", since they list studies by the date they entered the Atlas.

## 0.3.0 (2026-11-25)

- **Ethics and benefit-sharing (schema 1.3):** each record can state ethics approval (committees and their countries), consent (including community consent), and access and benefit-sharing or collection permits for non-human material; a derived indicator shows whether approval came from a country where samples were collected; deposit form section 8; explore filters; record pages; curation guide rules.
- **ROR links:** institution, facility and funder names are linked to the Research Organization Registry (`data/ror.json`, curator overrides in `data/ror_overrides.csv`); counts by organisation use the ROR name; ROR links on record pages and in exports.
- **Accuracy study:** `scripts/evaluate.py` draws a reproducible random sample of auto-indexed records, scores hand checks with 95% Wilson intervals and Cohen's kappa, and measures recall against reference lists; results appear on the website and in the report (`docs/accuracy.md`).
- **Report:** `report.html` and `report.fr.html`, written from the data at each build, with denominators on every figure.
- **French:** language switch on every public page (`site/i18n/fr.json`, `docs/translation.md`); awaiting native review.
- **Discoverability:** schema.org DataCatalog and Dataset markup for the Atlas as a whole; main pages and guides in the sitemap; re3data, FAIRsharing and Search Console in the launch steps.
- **Governance:** scientific advisory board terms of reference and invitation template; draft contributor terms for counsel; data-protection basis (Nigeria Data Protection Act 2023) in the privacy notice.
- **Scope:** established laboratory strains, colonies and cell lines kept outside Africa are out of scope unless another African condition holds (exclusion code R7). Auto-indexing now also considers candidates already written to triage sheets.
- **Dataset linking:** `run_pipeline.py link` ties repository datasets to the articles that cite them (Europe PMC); auto-indexed records then carry the data deposit and, for ENA/SRA, the sequencing location, marked as inferred.
- **Linking speed:** a short search first and the full article record only when one article matches; 30-second timeout with three tries, so a slow answer is skipped and retried next run; progress every 50 datasets.
- **New sources:** ProteomeXchange (all member repositories) and ENA (with NCBI SRA and DDBJ), both in the harvest check; a search that fails is not marked done, so the next run repeats it. Empty responses from a service no longer stop the harvest.
- **Accuracy scoring** refuses an unfilled sheet instead of saving an empty result.
- **Tests:** run on a fixed copy of the six seed records, so they pass however large the catalog grows, and skip the candidate database, so they take seconds.
- **Triage by priority:** `export --undecided --min-score 50 --max-score 70` re-sheets every undecided candidate across all harvests in one score-ordered set (earlier sheets move to `candidates/sheets/old/`).
- **Country matching:** "guinea pig", "guinea fowl", "Guinea worm" and the Sudan lipid stains no longer count as mentions of Guinea or Sudan; before auto-indexing, Guinea, Sudan and Niger matches stored by earlier harvests are re-checked against the title, so such studies go to a person instead.
- **Windows:** every file is read as UTF-8, so the tests and tools run on Windows as on Linux; a `windows` workflow runs the tests on Windows at every push.
- **Accessibility:** every deposit form control has an accessible name; automated WCAG 2.1 AA checks pass on all public pages in both languages and colour schemes.

- **Methods (schema 1.2, curation guide 1.2):** per-assay method blocks with 40 questions from `schema/vocab/methods.json`, PSI-MS 4.2.18 instruments (503 models) and software; Other with text on every list; free-text method field; completeness score.
- **Platforms:** ICP-MS, ambient MS, LC with optical detection, CE-LIF, infrared and Raman, microarrays, mass cytometry added; omics types metallomics and other; more sample types.
- **Deposit page:** website form built from the vocabularies with live checks, drafts, load-and-edit, and pre-filled GitHub submission; issue form reduced to one deposit-file field; embargo through a private intake with automatic release.
- **Harvest:** no start year (default 1900), decade windows, pre-omics wording for early years, PubMed windows split above the result cap; method details text-mined into `inferred` assays and a `suggested_methods` sheet column.
- **Website:** method, year, data and completeness filters; methods on every record; restyled as a reference work.
- **Ownership and continuity:** `NOTICE`, ownership guide, mirror and snapshot workflows, backup script, contribution terms; no institutional infrastructure.
- **Rules:** verified records cannot keep inferred method values.
- **Embargo without invitations:** deposits are encrypted in the browser and submitted publicly; the intake opens them with a key held as a secret; release runs from the public repository (`release-embargo` workflow).
- **Safeguards:** 10 deposits a day per ORCID iD or GitHub account; statistics by source; privacy notice; succession plan; guides published as site pages.
- **Identity:** repository `oluwaseun-o-ajayi/african-omics-atlas`; GitHub Pages address until a personal domain is set.
- Limitations, critiques and responses: `docs/critique.md`.
- **All omics types:** genomics, transcriptomics, epigenomics and metagenomics with a sequencing platform and questions; genomic repositories; Zenodo guidance for depositors without a repository.
- **Free information:** keywords, additional information and related outputs on every deposit; every field searchable.
- **Website:** Explore (group by 13 dimensions, coloured by any ownership fact), trend over time, contribution section, sustainability section, more headline figures, maintenance banner, mobile navigation.
- **Scope:** African species and material studied outside Africa (`sample_origin.material_origin`); computational studies of existing omics data (platform `computational`, left out of the measurement indicator).
- **Licence:** code moved from MIT to Apache 2.0 so redistributions must keep the founder `NOTICE`; data attribution wording specified.
- **Logo:** mark built from the map data (the continent as spectrum bars), Charter wordmark, light and dark versions, favicon, social card; on every page.
- **Sources:** DataCite (datasets, theses, reports from Zenodo, Figshare, Dryad, Mendeley Data and university repositories), Metabolomics Workbench and BioStudies added; the harvest stops cleanly and resumes when a service's daily allowance is spent (OpenAlex now meters requests).
- **Reach:** monthly aggregate usage measures (`data/metrics.csv`, `metrics` workflow) shown on the site; no visitor tracking.
- **Facilities directory:** self-registration form, `AOAF` identifiers, searchable directory, automatic linking to studies; `facility-intake` workflow; access and fees stated for each of seven user groups (free, cost-recovery, commercial rate, collaboration, on request, not offered), with price list and fee notes, and a "Free for" filter.
- **Citation:** "How to cite" on the home page (the Atlas as a whole, a single study, a facility), filled from `CITATION.cff` so the release number and DOI update themselves; record citations now name the founder, the release and the original article; each facility card gives an acknowledgement sentence with its AOAF identifier.
- **Reliability:** hourly `requeue` workflow answers any deposit or facility registration whose run was dropped while queued; the harvest is split so only its short indexing step waits behind deposits; a push that fails after five attempts now stops the run instead of reporting success; the harvest on GitHub starts when the variable `AOA_GITHUB_HARVEST` is on; Pages deploys only from the public repository; least-privilege permissions on every workflow; one study schema version for all record writers; phone layouts no longer scroll sideways; depositors' confirmation gives the permanent page and asks that the Atlas name stay in the published sentence.
- **Scope wording:** a complete profile of one molecular class counts at omics scale even below 20 analytes.
- **Harvest resilience and discovery:** daily continuation of any unfinished full harvest on GitHub Actions (no personal computer required); weekly report and issue for data repositories named in articles but not yet searched.
- **Plans:** launch plan to go live in December 2026; credit and priority guide.
- **Operations:** weekly health check with email alerts, Dependabot, code owners, security and sustainability statements, Zenodo community guide.

## 0.2.0 (2026-11-25)

- **Identifiers:** append-only ID ledger (`data/ids.csv`) checked on every change; record states `registered`, `indexed`, `verified`, `withdrawn` (tombstones); dataset-only records; schema 1.1; curation guide 1.1.
- **Self-service deposit:** generated GitHub issue form with plain questions; automatic checking (ORCID checksum, DOI lookup and title match, country names, repositories, funders), ID minting, commit, site deploy and reply. Pre-publication registration and dataset-only deposits.
- **Harvesting pipeline:** OpenAlex, Europe PMC (including Methods-section search), PubMed and EBI Search (MetaboLights, PRIDE); English, French and Portuguese terms; 1996 to present in year slices; HTTP cache and resumable runs; cross-source de-duplication; group-author handling; open-access full-text suggestions for data deposits, funders and measurement location; scoring; automatic exclusion of source-flagged reviews; spreadsheet triage with ID minting on import.
- **Less curator time:** automatic indexing of high-confidence candidates (tag `auto-indexed`) and automatic DOI linking for registered studies; weekly workflow commits and deploys.
- **Website:** a permanent page for every AOA ID with schema.org Dataset markup and citation text; sitemap and robots; deposit section; verified-only scores.
- **Fixes:** spreadsheet formula injection in CSV exports; group authors as first or last author; country names inside other names.

## 0.1.0 (2026-11-25)

- Schema 1.0, controlled vocabularies and curation guide 1.0.
- Four ownership indicators and the Omics Sovereignty Index.
- OpenAlex harvester, triage tool, validator and build pipeline.
- Website with map, ownership chart, catalog and record pages.
- Six seed records verified against full text (Nigeria, Burkina Faso, Niger, Senegal).
