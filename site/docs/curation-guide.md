# Curation guide

Version 1.2. This guide decides what goes into the African Omics Atlas and how every field is filled. Any change to a definition here changes the published indicators, so changes are versioned and listed in `CHANGELOG.md`.

## 1. Scope

A study is **in scope** when all three conditions hold.

1. **New measurements.** It reports omics measurements generated for that article: proteomics, metabolomics, lipidomics, glycomics, glycoproteomics, peptidomics, metallomics, genomics, transcriptomics, epigenomics or metagenomics (including microbiome), or another omics layer the authors name (definitions in `schema/vocab/terms.json`). Any analytical platform qualifies, including mass spectrometry, NMR, LC or CE with optical detection, infrared or Raman profiling, microarrays, mass cytometry, affinity panels, gel-based proteomics and DNA or RNA sequencing. In version 1 the automatic search covers the molecular omics (proteomics to metallomics); sequencing-based studies enter by deposit and curator addition, or automatically when the article is confirmed to cite a deposited dataset (dataset linking).
2. **Omics scale.** The measurement is untargeted profiling, spectroscopic profiling, a targeted panel covering at least 20 analytes (proteins, metabolites, lipids, glycans or elements), or a complete profile of one molecular class whatever its size (for example all N-glycans released from a glycoprotein, or every detected species of one lipid class). No published standard sets a minimum panel size; 20 is the Atlas's working line, set low enough to admit focused panels and high enough to exclude single-assay chemistry. The class-profile clause exists because some complete profiles contain fewer than 20 species and are still omics in method and intent. The threshold keeps the Atlas a record of omics research: studies of one or a few analytes (for example a single biomarker, a vitamin or a drug level) are routine analytical chemistry, number in the hundreds of thousands, and would bury the omics work the indicators describe. The laboratories that perform them are listed in the facilities directory, where their capability is visible. A study that quantifies three metabolites by HPLC is out of scope.
3. **African connection.** At least one of these is true:
   - samples were collected in an African country, or
   - the material is of African origin but was studied outside Africa (a species native to Africa, or strains, isolates, cultivars, seeds, cell lines or biobank samples that came from Africa), recorded in `sample_origin.material_origin`, or
   - the first, last or corresponding author lists an African institution as their primary (first-listed) affiliation.

**Out of scope in version 1:** reviews, meta-analyses, editorials, conference abstracts, study protocols that report no results yet, preprints with no peer-reviewed version, and computational work that uses no omics data. Genomic studies listed in other African resources (for example through H3ABioNet) are welcome here too; the Atlas links to them rather than competing, and adds method details and the four ownership facts.

When a preprint is later published, index the peer-reviewed version only.

**Laboratory strains and colonies.** The African-origin clause covers material that came from Africa for the study or a closely related programme: field-collected samples, recent isolates, collected seed or germplasm, and biobank samples with recorded African provenance. It does not cover established laboratory strains, colonies or cell lines that have been kept outside Africa for many generations, even when the species or the founding stock is African (for example inbred killifish or *Drosophila* lines, laboratory *Plasmodium falciparum* reference strains, or long-established cell lines). Such a study is in scope only through another condition: samples collected in Africa, or an African first, last or corresponding author. When the article does not say how recently the material left Africa, exclude it with reason R7 (laboratory strain) and note the strain name, so the decision can be reviewed.

**Extract profiling.** Metabolite profiling of plant, fungal or microbial extracts by GC-MS, LC-MS or NMR (often reported with bioactivity tests) is in scope when it meets condition 2: untargeted profiling, or at least 20 compounds identified or quantified. A phytochemical screen that names fewer than 20 compounds, or reports only compound classes, is out of scope. Automatically indexed records of this kind cannot be checked for the compound count from the abstract, so the precision check and curator verification apply this rule; visitors can separate them with the organism-group filter (plant, microbe).

**Computational studies.** Secondary analyses of existing omics data (reanalysis, pooled analysis, integration, modelling) are in scope when they meet condition 3. They use the platform `computational`, list the datasets reanalysed, and are left out of the measurement indicator because nothing new was measured.

**No start date.** Studies from any year are in scope. Work published before the "-omics" names existed (for example two-dimensional gel proteome maps or metabolic profiling of the 1970s to 1990s) is included when it meets conditions 1 to 3.

## 2. Identifiers and record status

### AOA identifiers

- Format `AOA` followed by six digits (`AOA000123`). Minted only through `data/ids.csv`, an append-only ledger checked on every change: IDs are unique, increasing, never reused and never renumbered.
- Every minted ID has a record file for ever. A record that leaves the Atlas becomes a **tombstone** (`status: withdrawn`, with reason, date and, if relevant, `superseded_by`), and its page keeps resolving.
- Every harvested study that is included, every author deposit and every dataset deposit gets its own ID.

### Status

| Status | How a record gets here | Counted in indicators |
|---|---|---|
| `registered` | Authors deposit before publication through the deposit form. Details are as declared. An embargoed registration shows only its ID and dates until the embargo ends. | No |
| `indexed` | In scope and published (or a public dataset). Arrives by author deposit (tag `author-submitted`), by the pipeline's automatic rules (tag `auto-indexed`), or by curator triage. | Yes |
| `verified` | A curator has checked every field against the relevant article sections (author list and affiliations, methods, data availability, funding, ethics and acknowledgements). A second check by another curator is recorded on the record when it is done. | Yes |
| `withdrawn` | Duplicate, out of scope, retracted, merged or abandoned registration. | No |

Registered records move to `indexed` automatically when the pipeline finds the published article (near-identical title, a registered author among the article's authors, publication after registration), or when the depositor replies with the DOI.

### What needs a person, and what does not

- **No person needed:** minting IDs for deposits; checking deposit answers; linking registrations to DOIs; indexing high-confidence harvested studies (rules in `scripts/pipeline/triage_sheets.py`, `auto_include`); building and publishing the site.
- **A person needed:** borderline harvested candidates (spreadsheet triage); verification against the article; corrections and disputes; changes to these rules.

Harvested items wait in the local candidate store until a rule or a curator decides. Excluded candidates are logged in `candidates/excluded.csv` with a reason code so they are never triaged twice; automatic exclusions use `R1-auto` and can be reversed.

## 3. Field rules

### Countries

All countries use ISO 3166-1 alpha-3 codes. African countries are those in `schema/vocab/countries.json` (54 African Union member states plus Western Sahara, grouped by UN M49 subregion).

### Sample size

`sample_size.total` is the number of individuals sampled (people, animals or plants) when the article states it. When only specimen counts are given, or the unit is not individuals (plant extracts, cell lines), leave `total` as null and describe the design in `sample_size.detail`.

### Authorship

- `first_author` is the first-listed author. `senior_author` is the last-listed author. For a single-author paper both point to the same person.
- `countries` lists the person's affiliation countries **in the order the article prints them**. The first entry is the primary affiliation and is the only one used for indicators. A researcher based in Lagos with an honorary appointment in London counts as African-affiliated; a London-based researcher with an honorary Lagos appointment does not.
- `corresponding_authors` lists every author marked as corresponding.
- Evidence is `stated` when copied from the article, `structured_metadata` when taken from OpenAlex institution records by the harvester. A curator upgrading a record to `verified` must check the automated countries against the article.

### Sample origin

Record every country where samples were collected. For non-human work, record where the organism or material was sampled, not where it was bought. Commercial cell lines have no sample origin: leave `countries` empty and set evidence to `not_stated`, with a note.

Population or ethnic group labels are recorded only as the article states them, in `sample_origin.note`, never inferred.

### Measurement location

This is the country where the omics instrument that produced the data is located. It is the most important field the Atlas records, and the one most often left unstated in articles.

- `stated`: the methods name an instrument facility, core, company or institution with a known location, or say where analysis was performed.
- `inferred`: the methods do not name a location, but an author from a core facility or MS/NMR laboratory is the only plausible source of the measurements. The reasoning goes in `measurement.note`. When two or more locations are plausible, do not infer; use `not_stated`.
- Samples shipped abroad for measurement are recorded under the receiving country.
- A commercial service provider is recorded under the country of the laboratory that ran the samples, with the company named in `facilities`.
- For indexed records with open full text, facility names are first taken from the Methods by machine (`run_pipeline.py facilities`) and noted as such in `measurement.note`. This fills `facilities` only; the measurement country is still set by a curator.
- The facilities directory lists facilities named in studies before they register, when ROR places them in an African country, with only what the studies show. A facility that registers replaces its listed entry.

### Data

- `status` follows `schema/vocab/terms.json`. A study with both a repository deposit and supplementary tables is `public_repository`.
- Each deposit names the repository by its key in `schema/vocab/repositories.json`. For an unlisted repository, add `operator_country`.
- Repository location is the country of the **operating institution**, because that institution's law and policy govern access, retention and withdrawal. Server location is not recorded.

### Funding

Record the countries of every funder named in the funding statement or acknowledgements. International organizations are recorded under the country of their headquarters, and the organization is named in `funders`. A study with no funding statement after full-text review is `not_stated`. Support named only for open-access publication (an article processing charge paid by a university, a consortium or a national agreement) is not research funding: it is written in the note and not counted; if nothing else is named, funding is `not_stated`. A statement that the work received no funding is recorded as `countries: []`, evidence `stated`, note "no external funding"; it counts as African-funded only if the article says the work was supported by an African institution's own resources. Otherwise it is shown as "No external funding (stated in article)", counted in the report, and left out of the funding share.

Funding of auto-indexed records is first filled from the publisher's funding metadata (Crossref, via OpenAlex; `run_pipeline.py funders`), with evidence `structured_metadata`. Funder countries are filled only when every listed funder has a known country; otherwise the funders are named without countries and the indicator reads "not stated". Metadata that names no funder leaves the record `not_reviewed`, because publishers often deposit no funding data. A curator who checks the article's funding statement replaces this with evidence `stated`, adding any funder the metadata missed.

### Organisations (ROR)

Institution, facility and funder names are recorded exactly as printed. The pipeline links each distinct name to the Research Organization Registry (ROR) and stores the match in `data/ror.json`; only ROR's own single best match is accepted, so some names stay unlinked rather than risk a wrong link. Counts by institution, facility or funder use the ROR name, so different spellings of one organisation are counted together. To correct a link, add a line to `data/ror_overrides.csv`: the name as printed and the correct ROR identifier (`https://ror.org/...`), or `none` to remove a wrong match. Overrides take effect at the next build.

### Ethics and permits

Record what the ethics statement says; do not infer approval from silence.

- `approval`: `approved` when a committee is named or approval is stated; list each committee in `approvals` with the country where it sits and the approval number if printed. `not_required` only when the article says approval was not needed, or the study has no human participants, no vertebrate animals and no identifiable data. `not_stated` when the full text has no ethics statement.
- `consent`: `individual`, `community_and_individual` (the article describes community, chiefs', elders' or group consent in addition to individual consent), `waived` (the committee waived consent), `not_applicable` (no human participants) or `not_stated`.
- `benefit_sharing` covers plants, animals, microbes and other non-human biological material collected in a country: `permits_held` (list each permit in `permits`: Nagoya Protocol certificate of compliance, national access and benefit-sharing permit, research or collection permit, export or import permit, material transfer agreement), `no_permit_required` (the article says so), `not_applicable` (no such material) or `not_stated`.
- A record without an `ethics` block is shown as "Not yet reviewed". Auto-indexed records start that way; add the block at verification.

The build derives one descriptive indicator from these fields: whether approval was given in a country where samples were collected (`in_sample_country`), only elsewhere (`outside_sample_country`), approved with no sampling country recorded (`approved`), `not_required`, `not_stated` or `not_reviewed`. It is reported beside the four ownership indicators and is not part of the OSI.

### Methods (assays)

Record one assay per analytical run type, following `schema/vocab/methods.json` (questions, allowed values, which platforms and omics types each field applies to, and PSI-MS accessions). Rules:

- Use the listed value when one fits; otherwise `other` with the `<field>_other` text. Never put free text in a listed field.
- Instrument makers and models, and software, follow the PSI-MS names (`schema/vocab/instruments.json`, `software.json`); other names are allowed as typed.
- `evidence: stated` for values from the article or declared by authors; `inferred` for values text-mined by the pipeline. A verified record has no `inferred` assay: confirm or correct each value against the Methods section and set `stated`.
- Completeness (shown on each record) is the share of applicable checklist items filled. It measures reporting, not quality, and is never used in the indicators.

## 4. Ownership indicators

`scripts/build.py` derives four indicators for every record. They are never typed by hand. Two descriptive fields, ethics oversight and benefit-sharing (section 3), are derived the same way but are not part of the OSI.

| Dimension | Positive | Partial | Negative | Not assessed |
|---|---|---|---|---|
| **Leadership** | First and senior authors both African-affiliated (`african_led`) | Exactly one of them (`co_led`) | Neither (`external`) | Either country list empty (`unknown`) |
| **Measurement** | All measurement countries African (`in_africa`) | Some African (`partly`) | None African (`abroad`) | `not_stated` gives `unknown`; `not_reviewed` |
| **Data custody** | All deposits in African-operated repositories (`in_africa`) | Some (`partly`) | Deposited only outside Africa (`abroad`), or not deposited in any repository (`not_deposited`) | `not_reviewed` |
| **Funding** | All funder countries African (`african`) | Some (`mixed`) | None (`external`) | `not_stated` gives `unknown`; `not_reviewed` |

### Omics Sovereignty Index (OSI)

For any group of studies (a country, region, year, omics type):

- **Dimension score** = (positives + 0.5 × partials) / assessed studies, where assessed studies exclude `unknown` and `not_reviewed`.
- **OSI** = the mean of the four dimension scores, reported on a 0 to 100 scale.
- The OSI is published only when every dimension has at least 10 assessed studies. Every published score is shown with its assessed counts, so no number is quoted without its denominator.

The OSI measures where control sits. It does not measure scientific quality, and collaboration with foreign partners is not a fault. A study can be excellent and score zero. The index exists to make visible how much of Africa's omics research Africa itself leads, measures, keeps and pays for, and to track whether that share is growing.

## 5. Corrections and disputes

Authors may ask for any field in a record about their work to be amended, from the record page by email or by opening an issue, with evidence (for example, a methods statement or facility invoice). Corrections are applied within 30 days and noted in `provenance.note`. Removal of a record is possible only if the article itself is retracted; retracted articles are excluded from indicators and kept with a `retracted` tag for transparency. Every indexed and verified record is checked against the OpenAlex retraction flag each week (`run_pipeline.py retractions`). When an article is retracted, other records with the same first or last author and overlapping titles are listed for a curator. If one reports the same participants or results, its `provenance.note` names the retracted record; it stays in the Atlas unless it is itself retracted.

## 6. Verification and the second check

A curator changes a record from `indexed` to `verified` after checking every field against the relevant article sections, and is named in the record's history with the date. When a second curator confirms the record, the second check is recorded with their name and date and shown on the record page. Records with a second check are counted separately in the accuracy report. A curator does not verify, or give a second check to, a study on which they are an author.

Until the curator team is formed, records are verified by one curator (the founder). This rule took effect on 7 December 2026, before the public launch, and replaced the earlier requirement of a second curator for every verification.

## 7. Author-declared and machine-suggested values

Values declared by depositors are recorded with evidence `stated` and a note saying they were declared through the deposit form. Values suggested by the pipeline are recorded as `inferred` (sample origin named in an abstract) or `structured_metadata` (author countries from OpenAlex), never as `stated`. Verification replaces both with values checked against the article.
