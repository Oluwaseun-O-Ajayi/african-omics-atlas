# Using the Atlas as a research dataset

The Atlas is built so that its records can be analysed, not only browsed: for example, how the source of funding relates to who leads African omics studies, where samples are measured and where data are held, by country and over time. This page describes the files, the variables and the limits that any such analysis has to state.

## Files

| File | Unit | Where |
|---|---|---|
| `atlas-studies.csv` | One row per study | Website "Data" section and each release |
| `atlas-assays.csv` | One row per assay (method block) within a study | Same |
| `atlas-studies.json` | Full records with derived indicators | Same |
| API (`api/`) | One JSON file per study, plus indexes | Website |

For a published analysis, use the files of a numbered release and cite its Zenodo DOI. The live files change every week, so only a release can be reproduced.

## Variables for funding questions

| Column | Meaning |
|---|---|
| `year` | Publication year |
| `atlas_countries` | African countries the study is attributed to (sample origin, leadership or measurement) |
| `first_author_country`, `senior_author_country` | Primary affiliation country of the first and last author |
| `funders`, `funding_countries`, `funder_rors` | Funders named, their countries, and their ROR identifiers where linked |
| `funding_evidence` | `stated` (checked against the article), `structured_metadata` (publisher funding metadata), `not_stated`, `not_reviewed` |
| `ind_funding` | `african`, `mixed`, `external`, `none` (article states no external funding), `unknown`, `not_reviewed` |
| `ind_leadership`, `ind_measurement`, `ind_data_custody` | The other three indicators, defined in the curation guide |
| `status` | `verified` (checked by a curator) or `indexed` (accepted from title, abstract and structured data) |

International funders are recorded under the country of their headquarters (curation guide, Funding).

## Limits to state in any analysis

1. **Coverage.** The Atlas holds the studies it has found. Harvesting relies on OpenAlex, Europe PMC, PubMed and data repositories, which index English-language and international journals better than African and French-language journals. Report results as "studies in the Atlas", and report the Atlas's measured recall (`docs/accuracy.md`) beside them.
2. **Missing funding is not absence of funding.** `not_reviewed` and `unknown` mean the funding is not known. Only `none` means the article states there was no external funding. Exclude the first two from shares, or analyse them as a separate group; never treat them as unfunded.
3. **Metadata funding is incomplete.** Publishers deposit funding metadata for some articles and not others, and sometimes list only some funders. For strict analysis, restrict to `funding_evidence = stated`, and show how the result changes when `structured_metadata` is included.
4. **Indexed and verified records.** Indexed records have a measured error rate (`docs/accuracy.md`). Report results for verified records alone and for all records.
5. **No amounts.** Articles rarely state grant amounts, so the Atlas records who funded a study, not how much. Questions about money need grant databases, joined through funder ROR identifiers and award numbers.
6. **Publication lag.** Funding shows up in articles years after it is awarded. Effects of a programme that started in a given year appear in later publication years.
7. **Counts are of studies, not of people or quality.** A study count says nothing about the size or importance of a study. The Atlas publishes no scores of researchers or institutions, and its data should not be used to build them.

## Suggested designs

- Share of African-led studies by funding category, by country and year, with the denominators shown.
- Whether studies funded from Africa are more often measured and held in Africa than externally funded ones, adjusted for omics type and sample type.
- Changes in a country's indicators before and after a named funding programme, using publication lag and a comparison country.

## Citing

Cite the release DOI (see `CITATION.cff`) and, where the method matters, the Atlas's database paper once published. Please tell us about publications that use the Atlas, at the address shown at the foot of every page, so they can be listed.
