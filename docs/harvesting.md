# Harvesting: finding every relevant study, from the earliest record to today

The pipeline searches six sources, merges what they find into one candidate per study, pre-fills the hard fields from open-access full text, ranks everything, indexes the sure cases automatically and sends the rest to spreadsheet triage.

## Sources

| Source | What it finds that others miss |
|---|---|
| **OpenAlex** | Every author's institution country from structured records; journals outside MEDLINE, including many African journals with DOIs. Two query families: omics terms with an African-affiliated author, and omics terms with an African country named in title or abstract. |
| **Europe PMC** | Section-level full-text search: studies that name an African country only in their **Methods** (where sample origin is usually stated), and grant agencies. |
| **PubMed** | MEDLINE records back to the 1990s, affiliation strings and grant countries, including records without DOIs. |
| **DataCite** | Datasets, theses, reports and preprints registered with DOIs by Zenodo, Figshare, Dryad, Mendeley Data and university repositories, including African universities, matched by creator affiliation, place or description. |
| **Repositories** (EBI Search: MetaboLights, PRIDE, BioStudies) | Public datasets with African samples, including ones never linked to a paper. |
| **Metabolomics Workbench** | Studies whose title or depositing institute names an African country. |
| **ProteomeXchange** (ProteomeCentral: PRIDE, MassIVE, jPOST, iProX, PeptideAtlas, Panorama Public) | Proteomics datasets naming an African country in title, keywords or species, with the linked article's DOI when there is one, so dataset and article merge into one candidate. |
| **ENA** (European Nucleotide Archive, which mirrors NCBI SRA and DDBJ) | Sequencing studies whose samples record an African collection country: genomics, transcriptomics and metagenomics, with instrument model and, when the submitter gave it, the sequencing location (where the measurement was made). Searched from 2005. |

Search terms cover English, French and Portuguese (for example *métabolomique*, *protéomique*, *metabolômica*), and country names include French and Portuguese forms and demonyms. Names that are substrings of others (Niger in Nigeria, Guinea in Guinea-Bissau, Sudan in South Sudan) are handled by guarded patterns. There is no start year: the default backfill begins in 1900. Years before 1990 are searched by decade, 1990 to 2009 in five-year windows, and later years one at a time. Searches for years before 2005 add the wording used before the "-omics" names were common (for example *two-dimensional gel electrophoresis*, *peptide mass fingerprinting*, *organic acid profiling*, *pyrolysis mass spectrometry*), so early African work is found. A PubMed window with more results than one query can return is split in halves automatically until every result is retrieved.

Indexing coverage before about 1990 is thinner in every bibliographic database, and some early articles have no abstract online. Those studies enter through author deposits, curator additions and the correction form, which accept any year.

**Linking datasets to articles.** Datasets from ProteomeXchange, ENA/SRA and the other repositories name no authors, so they are not indexed on their own. `python scripts/run_pipeline.py link` searches Europe PMC for each dataset's accession. When exactly one peer-reviewed article cites it, the article becomes a candidate with its authors and affiliations, and carries the dataset: the auto-indexer then records the deposit (data custody) and, for ENA/SRA, the sequencing location (measurement), both marked as inferred until a curator confirms them. When several articles cite the accession, they are listed on the dataset for a person to choose. Datasets with no citing article are checked again after six months. The local harvest scripts and the GitHub harvest run this step before scoring.

To search only some sources, name them: `python scripts/run_pipeline.py harvest --sources proteomexchange,ena`.

## Known limits

- Studies that never use an omics word and never name the country in searchable text cannot be found by search. Author deposits close this gap.
- Paywalled full text is not mined; those candidates are triaged from title and abstract.
- Journals with no DOI and no indexing in OpenAlex, Europe PMC or PubMed are invisible to all six sources; they enter by deposit and curator addition.

## Where to run it

The harvest is limited by the services' allowances, not computing power: one core and an internet connection are enough.

**OpenAlex key (needed).** OpenAlex now meters requests: without a key, all users on a network share a small daily allowance; a free key (openalex.org, Settings > API key) has its own daily allowance. A full backfill from 1900 therefore runs over two to three days: when the day's allowance is used, the run stops cleanly with a message, keeps everything fetched, and the same command continues the next day. Later weekly runs fit easily within one day.

**Size of the first harvest.** On 25 November 2026, PubMed alone returned 4,582 records with a molecular-omics term in the title or abstract and an African country in an author affiliation (689 of them reviews), and 2,378 records naming an African country or Africa in the title or abstract. The other sources add journals, datasets and theses outside PubMed. Expect several thousand candidates; after removing reviews, duplicates and out-of-scope items, a few thousand studies are likely to be indexed. The exact number is a result of the harvest, not an input.

### If the computer or connection fails

Nothing is lost. Every finished query is saved to the candidate store at once and every page fetched is cached, so the next run continues from the last finished query. Once the repository is on GitHub, the `harvest` workflow also continues any unfinished full harvest every day on GitHub's servers, so the backfill completes even if your computer is off.

### Your own computer (simplest)

```bash
git clone <your repository URL> && cd <repository folder>
export OPENALEX_MAILTO="you@personal-email"   # Windows PowerShell: $env:OPENALEX_MAILTO="you@personal-email"
export OPENALEX_API_KEY="..."                 # free key: openalex.org > Settings > API key (needed)
export NCBI_API_KEY="..."                     # free key from your NCBI account settings (optional, faster)
bash run/harvest_local.sh                     # Windows: powershell -ExecutionPolicy Bypass -File run\harvest_local.ps1
```

Any terminal works. If your code editor runs tasks (the repository includes ready-made task definitions), you can start the same run from its task menu. The machine must stay awake; the run resumes where it stopped if interrupted.

### GitHub Actions (no machine of your own)

After the repository is on GitHub, add the secrets `OPENALEX_MAILTO`, `OPENALEX_API_KEY` and optionally `NCBI_API_KEY` (Settings > Secrets and variables > Actions). Then:

- **Quarterly, automatically:** a full re-sweep from 1900 over the first five days of January, April, July and October, re-querying pages older than 60 days, so older studies indexed late are added.
- **Weekly, automatically:** the `harvest` workflow refreshes the last two years, links registrations, auto-indexes sure cases, commits, deploys the site, and uploads triage sheets as an artifact.
- **Full backfill:** Actions > harvest > Run workflow, with from_year `1900`. A single run is capped at about six hours; if it stops, run it again and it continues from the cache.
- **Deciding sheets from a GitHub run:** the candidate store of those sheets lives in the Actions cache, not on your computer. Fill the `decision` column (and the reason code for exclusions), save the sheet under `candidates/decisions/`, commit and push. The next harvest run imports it against its own store, writes the new records and exclusions, moves the sheet to `candidates/decisions/done/` and deploys. A sheet with an error stays in place, with a warning in the run log, until it is fixed.

## After harvesting

```bash
python scripts/run_pipeline.py status                     # counts by state
python scripts/run_pipeline.py auto                       # index sure cases, link registrations
python scripts/run_pipeline.py export --size 200 --region "Western Africa" --curator oluwaseun-o-ajayi
# fill 'decision' (include / exclude / skip) and check the pre-filled columns in Excel or Google Sheets
python scripts/run_pipeline.py import candidates/sheets/<sheet>.csv --curator oluwaseun-o-ajayi
python scripts/validate.py && python scripts/build.py
```

After several harvests, `python scripts/run_pipeline.py export --undecided --min-score 50` writes one fresh set of sheets for every undecided candidate, highest score first, and moves older sheets to `candidates/sheets/old/`. Add `--max-score 70` to sheet one score band at a time, or `--region "Western Africa"` to give a curator their region.

Exclusion reason codes for the `reason` column: R1 review, editorial or commentary; R2 no new omics measurements; R3 below omics scale; R4 no African connection; R5 preprint or duplicate; R6 other (explain in the note); R7 laboratory strain, colony or cell line kept outside Africa with no other African connection (curation guide, section 1).

Sheets made on your own computer include short evidence excerpts from open-access articles (data availability, funding, instrument location) to speed up checking. They are local working files: `candidates/sheets/` is never committed, and sheets made by GitHub Actions leave the excerpts out.

## Method details from the text

For every candidate the pipeline reads the title and abstract, and for open-access articles the Methods section, and extracts platform, instrument (PSI-MS names), ion source, polarity, acquisition, quantification, separation, NMR field strength, enzymes, glycan release and labels, optical detectors, QC and software (`scripts/pipeline/methods_mine.py`). Values are filled only when the wording is specific; when two values compete for a single-choice field, the field is left empty. Mined assays carry `evidence: inferred`, appear in the triage sheet column `suggested_methods`, are attached to auto-indexed and imported records, and make every harvested record searchable by method on the website. Curators confirm them at verification.
