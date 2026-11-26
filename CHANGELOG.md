# Changelog

Changes to definitions in `docs/curation-guide.md` change published indicators and are always listed here.

## 0.3.0 (2026-11-25)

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
