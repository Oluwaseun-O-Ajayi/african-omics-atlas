<p><img src="site/brand/aoa-logo.svg" alt="African Omics Atlas" width="420"></p>

# African Omics Atlas

An open, curated catalog of omics research on African samples or material, or led from African institutions: proteomics, metabolomics, lipidomics, glycomics, glycoproteomics, peptidomics, metallomics, genomics, transcriptomics, microbiome and more, from the earliest published work to today.

For every study the Atlas records four facts that omics data repositories do not:

| Dimension | Question |
|---|---|
| **Leadership** | Are the first and last authors based at African institutions? |
| **Measurement** | Were the omics instruments in Africa? |
| **Data custody** | Is the data held by an African-operated repository? |
| **Funding** | Did African funders pay for it? |

Together they give the **Omics Sovereignty Index (OSI)**, a 0 to 100 score for any country, region, year or field, published only with its denominators. Definitions are in [`docs/curation-guide.md`](docs/curation-guide.md).

Each record also states ethics approval and consent, and, for plants, animals and microbes, access and benefit-sharing permits, so the Atlas shows whether approval came from a country where the samples were collected. Institutions, facilities and funders are linked to ROR identifiers. The accuracy of the catalog is measured on hand-checked random samples and published with confidence intervals ([`docs/accuracy.md`](docs/accuracy.md)). A report of what the Atlas shows is written from the data at every build, in English and French ([`docs/translation.md`](docs/translation.md)).

The Atlas accepts every omics type. Its automatic search concentrates on the molecular omics that the existing African genomics resources do not index, on every platform: LC-, GC-, CE-, MALDI-, ambient, ion-mobility and ICP-MS; NMR; LC and CE with optical detection; infrared and Raman spectroscopy; microarrays; mass cytometry; affinity panels; gel-based proteomics; and any other technique a depositor names. Genomic, transcriptomic, epigenomic and microbiome studies are accepted by deposit and curator addition, with sequencing methods recorded in the same way; the pipeline indexes one automatically only when the article is confirmed to cite a deposited dataset.

Founded by Oluwaseun O. Ajayi. See [`NOTICE`](NOTICE) and [`docs/ownership-and-continuity.md`](docs/ownership-and-continuity.md).

## How studies get in

| Route | Who | Person needed? | Result |
|---|---|---|---|
| **Deposit form** (website page `deposit.html`, submitted as a GitHub issue; embargoed deposits are encrypted in the browser) | Authors, before or after publication; dataset-only deposits too | No: answers are checked, an ID is minted, the record and page are published, and the depositor gets a reply, automatically | `registered` (unpublished) or `indexed` |
| **Harvesting pipeline** | OpenAlex, Europe PMC, PubMed, DataCite, MetaboLights, PRIDE, BioStudies, Metabolomics Workbench, ProteomeXchange and ENA/SRA, 1900 to today, with method details text-mined from abstracts and open-access Methods sections | No for high-confidence studies (`auto-indexed`); yes for borderline ones (spreadsheet triage) | `indexed` |
| **Curators** | Country curators | Yes | `verified` |

Every included study gets a permanent AOA identifier (`AOA000123`) with its own page, minted through the append-only ledger `data/ids.csv`. Identifiers are never reused; withdrawn records stay as tombstones. Registered studies are linked to their DOI automatically once published.

## Repository layout

```
schema/            study.schema.json and controlled vocabularies (countries, terms, repositories, funders)
data/studies/      one YAML file per study (AOA000001.yaml ...); the source of truth
data/ids.csv       the identifier ledger (append-only)
data/ror.json      links from institution, facility and funder names to ROR identifiers
data/ror_overrides.csv  curator corrections to those links
candidates/        exclusion log; local candidate store and triage sheets (not committed)
scripts/           pipeline, deposit intake, records tool, validator, build and accuracy study (evaluate.py)
run/               ready-made runners for any computer (macOS, Linux, Windows) and any terminal or code editor
site/              the static website, including one page per AOA identifier (site/s/)
docs/              curation guide, harvesting, deposit guide, adoption plan, governance, roadmap
.github/           issue forms; intake, facility-intake, requeue, harvest, validate, pages, mirror, snapshot, health, metrics, release-embargo and windows workflows
private-intake/    setup guide for the private repository that stores embargoed records
tests/             automated tests (run: python -m pytest -q)
```

## Quick start

All commands run in a terminal from the repository folder.

```bash
python3 -m venv .venv && source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q                                       # expect every test to pass
python scripts/validate.py                                # expect "N/N records valid."
python scripts/build.py
python -m http.server 8000 --directory site               # open http://localhost:8000; Ctrl+C to stop
```

## Harvesting (1900 to today)

See [`docs/harvesting.md`](docs/harvesting.md) for instructions on your own computer and on GitHub Actions. In short:

```bash
export OPENALEX_MAILTO="you@personal-email"
bash run/harvest_local.sh                 # full backfill: harvest, enrich, score, triage sheets
python scripts/run_pipeline.py auto       # index sure cases, link registrations
python scripts/run_pipeline.py import candidates/sheets/<sheet>.csv --curator oluwaseun-o-ajayi
```

## Records by hand

```bash
python scripts/records.py register ...    # mint a registration ID (see --help)
python scripts/records.py publish AOA000123 --doi 10.xxxx/yyyy --year 2027
python scripts/records.py withdraw AOA000123 --reason duplicate --superseded-by AOA000045
```

## Publishing

Follow the launch checklist in [`docs/adoption.md`](docs/adoption.md). The `pages` workflow publishes the site on every change; `intake` handles deposits; `harvest` runs weekly.

## Methods recorded for every study

Each study lists one block per assay: platform, instrument maker and model (from the PSI-MS controlled vocabulary), separation, ion source, polarity, mass analyzer, ion mobility, acquisition, fragmentation, quantification, identification level, FDR, database, software, NMR field, nuclei and experiments, optical detector and label, spectroscopic mode, array type, number of targets, elements, sample preparation, enzymes, glycan release and derivatisation, lipid extraction and annotation level, QC, and a protocol DOI. Every list has an Other choice with a text box, and every assay has a free-text box for anything not covered. Rules live in `schema/vocab/methods.json`; the deposit form, validator and website are all built from that one file, aligned with MSI, MIAPE, MIRAGE and the Lipidomics Standards Initiative.

## Ownership and continuity

The Atlas belongs to its founder and does not depend on any one host: every clone is a full copy, the `mirror` workflow pushes to a second forge and requests Software Heritage archiving, the `snapshot` workflow makes quarterly releases for Zenodo DOIs, and `run/backup.sh` writes a local single-file backup. Details and setup: [`docs/ownership-and-continuity.md`](docs/ownership-and-continuity.md).

## Facilities directory

Laboratories and core facilities in Africa register themselves on the website (Facilities > Register a facility): instruments, services, sample types, and access and fees for each group of users (own institution, academic users in the same country, elsewhere in Africa and outside Africa, students, government and non-profit organisations, industry), each marked free, cost-recovery, commercial rate, through collaboration, on request or not offered. Each receives a permanent `AOAF` identifier from its own ledger (`data/facility_ids.csv`), appears in the searchable directory within minutes, and is linked automatically to the Atlas studies whose measurements it performed, including studies added later.

## Launch and credit

The dated steps to go live before the end of 2026 are in [`docs/launch-plan.md`](docs/launch-plan.md). How priority and credit are protected while the Atlas stays open: [`docs/credit-and-priority.md`](docs/credit-and-priority.md).

## Running it with little effort

Deposits, identifiers, harvesting, rebuilding the site and charts, publishing, embargo release, mirroring and quarterly archiving all run automatically. Deposits are processed one at a time so identifiers never collide; any deposit left unanswered because many arrived at once is picked up within the hour by the `requeue` workflow. The long harvest runs separately and never delays a deposit. A weekly `health` check tests the live site, records, tests and embargo access and opens an issue (emailed to you) if anything fails. To announce planned work, set `notice` in `atlas.config.json`; a banner shows until its date. See [`docs/security.md`](docs/security.md) and [`docs/sustainability.md`](docs/sustainability.md).

## Limitations and privacy

Known limits, likely critiques and the answer to each: [`docs/critique.md`](docs/critique.md). What personal data the Atlas holds: [`docs/privacy.md`](docs/privacy.md).

## Licences

- Data (`data/`, `schema/`, `dist/`): [CC BY 4.0](LICENSE-DATA.md)
- Code (`scripts/`, `site/`, `tests/`, `run/`): [Apache License 2.0](LICENSE), which requires anyone who redistributes the code to keep the founder credit in [`NOTICE`](NOTICE)
- Map boundaries: Natural Earth via world-atlas (public domain); they do not imply any position on disputed territories.

## Citation

See [`CITATION.cff`](CITATION.cff).
