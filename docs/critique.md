# Limitations, critiques and responses

Version 1.0.0, 15 December 2026. This document lists the objections a reviewer, editor, funder or sceptical colleague is likely to raise, the answer to each, and the limits that remain. Nothing here is hidden: every rule it refers to is in the public curation guide, schema and code, and every count can be recomputed from the open data.

## 1. Purpose and overlap

**"This duplicates MetaboLights, PRIDE, GlycoPOST or MassIVE."**
Those are data repositories: they hold spectra and result files for studies anywhere in the world. The Atlas holds no data files. It is an index of studies involving Africa that links to the repository accessions, adds structured method details, and records who led, measured, holds and funded each study. A study deposited in MetaboLights is listed here with its MTBLS accession; the two complement each other.

**"Africa already has H3ABioNet, the African Genomic Medicine Portal and CSIR's Clinical Multiome Atlas Platform (Clin-MAP)."**
H3ABioNet and the African Genomic Medicine Portal centre on genomics. Clin-MAP (CSIR, South Africa) is building a clinical multiome data repository (genome, transcriptome, microbiome and proteome). The Atlas accepts every omics type on every analytical platform, for all organisms (human, animal, plant, microbe, food, environment), from the earliest published work, and, unlike these resources, records who led, measured, holds and funded each study. Its automatic search concentrates on molecular omics, which these resources do not index; sequencing studies enter by deposit, by curator addition, or automatically when the article is confirmed to cite a deposited dataset. Data held in any of these resources can be cited from an Atlas record.

**"Who decided this was needed?"**
The gap is documented in the literature on African omics capacity, and the Atlas makes it measurable. Usage, deposits from groups unknown to the founder, and journal adoption of AOA identifiers are the test, and they are counted automatically at every build (`site/data/summary.json`).

## 2. The ownership indicators

**"Affiliation is not leadership."**
Agreed, and the Atlas does not claim it is. "Leadership" is defined narrowly and openly: the first-listed affiliation of the first and last author. All author countries are stored, so anyone can apply a different rule to the same open data. Known exceptions (alphabetical author order, consortium authorship, dual appointments) are recorded in notes and listed in the curation guide.

**"'Sovereignty' is a political word."**
The four dimensions are reported separately and stand on their own: where the first and last authors are based, where the instruments were, which repository holds the data, and who paid. The Omics Sovereignty Index is an optional summary of those four, defined in the curation guide, never published without its denominators, and withheld until each dimension has at least 10 assessed studies.

**"Most articles do not say where samples were measured, so the measurement indicator is guesswork."**
Nothing is guessed. When the article does not say, the record says "not stated" and the study is excluded from that dimension's denominator. Inferred locations require a written reason and are labelled as inferred. The proportion of studies that do not report where they were measured is itself a finding, shown on the site.

**"Diaspora researchers and dual appointments are penalised."**
The primary-affiliation rule is applied the same way to everyone and is documented. All affiliations are kept, and a study with an African co-affiliation still appears in the Atlas and in that country's view.

**"Your definition of Africa is arbitrary."**
The Atlas uses the 54 UN member states of Africa plus Western Sahara (for mapping), with UN M49 subregions. French overseas departments (Réunion, Mayotte), Saint Helena and the Spanish Canary Islands, Ceuta and Melilla are not counted as African countries in version 1. This choice is stated in `schema/vocab/countries.json` and can be revisited through the governance process.

**"A few groups can distort the numbers by depositing their own work."**
- Registered (unpublished) studies never count in any indicator.
- A published deposit must carry a DOI whose registered title matches the deposit.
- The depositor's ORCID checksum is verified and the name is checked against the public ORCID record.
- Each ORCID iD or GitHub account is limited to 10 deposits a day.
- The statistics are broken down by how records arrived (author-deposited, automatically indexed, curated) and by status, so author-declared values can be compared with curated ones. Headline figures in reports use verified records.
- False records are withdrawn as tombstones, and the withdrawal is public.

## 3. Coverage

**"You will miss studies."**
Yes, some, and the Atlas says so. The harvest searches OpenAlex, Europe PMC (including Methods sections), PubMed, MetaboLights and PRIDE in English, French and Portuguese, from 1900 to today, with wording used before the "-omics" names existed. These are the gaps that remain, with what covers each:

| Gap | Cover |
|---|---|
| Journals not indexed by OpenAlex, PubMed or Europe PMC (some regional journals) | Author deposits, curator additions, the correction form |
| Theses and dissertations in university repositories | Deposits by the authors (stage "Dataset only" or "Published" with the repository DOI) |
| Articles in Arabic, Amharic, Swahili and other languages | Deposits and curators; most such articles also carry English titles in the indexes |
| Very old literature (before about 1990) with no online abstract | Curators and deposits; the schema accepts any year from 1900 |

**"Automatic indexing will let wrong studies in."**
Automatic indexing applies only to high-confidence candidates: a score of at least 70, an omics term in the title, a DOI and year, a suggested platform and organism, an African link (the first or last author's primary affiliation, or an African country named in the title or abstract), and no review, preprint or dataset flag. Every automatically indexed record is tagged, can be filtered out, and is not counted in verified-only figures.

**"Text-mined method details will be wrong."**
Some will be. They are filled only when the wording is specific, left empty when two values compete, marked "extracted automatically, not yet checked" on every page, and must be confirmed before a record can be verified (the validator enforces this).

## 4. Trust, permanence and independence

**"A database run by one person will disappear."**
The design assumes it could, and protects against it:
- Every copy of the repository holds the complete Atlas and its history.
- A mirror workflow pushes a second copy to another host once a mirror address is configured.
- Software Heritage and Zenodo keep archives.
- Quarterly releases each receive a DOI.
- The website is plain files that any server can host.
- The domain is personally owned, so identifiers survive a change of host.
- A written succession plan is described in `docs/ownership-and-continuity.md`.

**"The founder could bend the rules."**
Rules are public, versioned and listed in `CHANGELOG.md`. Changes to definitions are open for comment for at least 14 days. A curator never verifies a study they co-authored, and a verified record shows a second check when another curator confirms it. Because the data are CC BY, anyone can recompute every figure.

**"Why CC BY and not CC0?"**
CC BY keeps attribution to the Atlas when its data are reused, which protects the credit for the work. Some aggregators prefer CC0; if that becomes a barrier to inclusion, the records (not the name or prefix) can be relicensed in a future release.

**"Is the name or the AOA prefix already taken?"**
On 25 November 2026 a web search found no other resource called "African Omics Atlas", and the Bioregistry had no prefix `aoa` registered. The domain africanomicsatlas.org was registered on 3 December 2026. Registering the prefix with Bioregistry and identifiers.org follows launch (`docs/adoption.md`). Trademark registration of the name is a separate legal step for which a lawyer should be consulted.

## 5. Ethics, privacy and security

**"Does this expose patients or communities?"**
No participant data are collected or published: records describe studies, not people. Sample origin is recorded at country level, with named hospitals or sites only when the article itself names them.

**"What about the researchers' personal data?"**
Only scholarly information already printed in articles (names, affiliations, ORCID iDs) and the depositor's name, ORCID and GitHub username. The site has no accounts, cookies, analytics or tracking. Corrections and removal of a depositor name are handled as set out in `docs/privacy.md`.

**"Unpublished work deposited here could be scooped."**
Embargoed deposits are encrypted in the depositor's browser with the Atlas public key before they leave it. The public issue shows only unreadable text. The full record is stored in a private repository and published only on the embargo date or when the depositor asks. Until then only the AOA ID and the dates are public. A non-embargoed registration is public by choice and gives the depositor a dated, citable record of priority.

**"Is the system secure?"**
- There is no server or database to break into: the site is static files.
- Deposit text is escaped wherever it is displayed, and spreadsheet exports are protected against formula injection.
- Workflow tokens are limited to one repository with the least permission needed.
- The embargo key is held only as a GitHub secret.
- IDs are minted one at a time through an append-only ledger that the build checks for gaps, duplicates and orphan records.

## 6. Usability

**"Researchers will not fill a long form."**
The form shows only the questions that apply to the platform chosen, keeps a draft, and checks answers as they are typed. The required core takes a few minutes; method details improve the record's completeness score but are not all required. Re-deposit is never needed: a deposit file can be loaded, edited and resubmitted.

**"Not everyone has a GitHub account."**
Online submission uses a free GitHub account because that gives an automatic, public, timestamped reply. Without one, the depositor downloads the deposit file and emails it. An account-free submission service with ORCID sign-in is on the roadmap.

## 7. Limits that remain

- **ORCID ownership** is checked by name, not by ORCID sign-in, which requires a server. Misuse is deterred by the public issue history and reversed by withdrawal.
- **Live services** (OpenAlex, Europe PMC, PubMed, EBI Search, ORCID, Crossref) are tested with recorded responses. Run `python scripts/run_pipeline.py check` before the first full harvest.
- **Verification** needs people. Until country curators join, most harvested records will be "indexed", and the site says so on every record and in every statistic.
- **Scale.** One file per study works comfortably into the tens of thousands of records. The website loads the whole catalog in one file, which stays quick for several thousand studies; well before it slows, the build will split it by country and load parts on demand, with the same identifiers and pages.
- **Embargo tokens** expire. The private-repository token must be renewed before its expiry date (`private-intake/README.md`).

## Changes made in response to this review

| Finding | Change |
|---|---|
| No method details | Per-assay method questions aligned with MSI, MIAPE, MIRAGE and the Lipidomics Standards Initiative, with PSI-MS terms |
| Unlisted methods could not be recorded | Other with a text box on every list, Other platform and omics type, and a free-text method field |
| MS and NMR only | ICP-MS, ambient MS, optical LC and CE, infrared and Raman, microarrays, mass cytometry and sequencing added; genomics, transcriptomics, epigenomics and metagenomics accepted |
| Filters only worked for deposits | Method details text-mined for every harvested record; filters for method, year, data and completeness |
| Search began in 1996 | No start year; legacy wording; PubMed result-cap splitting |
| Long, unchecked issue form | Website deposit form with live checks, drafts and load-to-edit |
| Embargo required being invited to a private repository | Browser encryption: anyone can submit an embargoed deposit publicly without exposing it |
| No defence against bulk spam deposits | Daily limit per ORCID iD and per GitHub account |
| Author-declared values mixed into headline numbers | Statistics broken down by source and status, with each field showing its evidence level |
| No privacy notice | `docs/privacy.md`, linked from every page and the deposit form |
| No place for information the questions do not cover | Keywords, free "additional information" and related outputs (preprint, protocol, code, thesis, website) on every deposit, shown and searchable |
| Local analytical capacity invisible to researchers | Facilities directory with self-registration, AOAF identifiers and automatic links to studies |
| A harvest could stall if a computer or connection failed, and new repositories could go unnoticed | Resumable harvest that also continues daily on GitHub Actions; weekly report of repositories named in articles but not yet searched |
| Failures could go unnoticed | Weekly health check that emails the maintainer through an issue; maintenance notice banner; Dependabot updates |
| Contribution of African science not visible | Explore charts by any grouping, trends over time, and a contribution section (facilities, lead institutions, methods, data, funders), all rebuilt automatically |
| Single host, no succession | Mirror, archives, quarterly DOIs, local backups, written succession plan |
| Verified records could keep text-mined values | The validator rejects them |
