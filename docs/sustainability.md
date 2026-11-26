# Sustainability statement

The African Omics Atlas is designed to run for decades, at almost no cost, with little routine work, and to stay usable where connectivity and budgets are limited.

## Funding and operating cost

| Item | Service | Cost |
|---|---|---|
| Code, history, deposits, automation | GitHub (public repository, Actions, Pages) | Free for public repositories |
| Release archives with DOIs | Zenodo (CERN) | Free |
| Source code archive | Software Heritage | Free |
| Mirror | Codeberg or GitLab | Free |
| Domain name | Any registrar, owned personally | About the price of a domain each year |

No grant is required to keep the Atlas online. Future funding will support curation, training and outreach; the persistence of records never depends on it.

## Technical

- The website is static: plain files built from the records. There is no server or database to maintain, patch or pay for.
- Every change is checked automatically (schema, vocabularies, identifier ledger, tests) before it is published. A failed check stops publication and leaves the live site as it was.
- Publishing replaces the whole site at once, so visitors never see a half-updated page, and routine maintenance needs no downtime.
- A weekly health check tests the live site, the records and the embargo access, and opens an issue (which emails the maintainer) if anything fails.
- Formats are open and plain (YAML, JSON, CSV, HTML), readable without special software decades from now.

## Environmental

Stored pages need no computation per visit. The site loads no third-party scripts, fonts, trackers or advertising, and charts are drawn in the visitor's browser from one small data file.

## Social and scientific

- Deposits take minutes, need no software, and work on a phone.
- Rules, definitions and every count are public and versioned, so results can be checked, challenged and reproduced.
- Credit is permanent: every study keeps its AOA identifier, and every page credits its authors and depositors.
- Curators are recruited from African institutions, and the governance gives African researchers the majority voice on rules as the community grows.

## Continuity

Mirrors, archives, backups and succession are described in [ownership and continuity](ownership-and-continuity.md).
