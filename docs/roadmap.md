# Roadmap

## Phase 1: Foundation (now)
- Schema, curation guide, harvester, validator, website. Done in 0.1.0.
- Permanent IDs, self-service deposit, multi-source pipeline, automatic indexing. Done in 0.2.0.
- Run the first full OpenAlex harvest (2015 onwards) and triage West Africa first.
- Verify the first 100 records against full text.

## Phase 2: Credibility
- Recruit country curators for Nigeria, Ghana, Kenya, South Africa, Egypt and Senegal.
- Publish the first OSI once each dimension has at least 10 assessed studies per region.
- Submit a data descriptor paper (candidate venues: Database, Scientific Data).

## Phase 3: Instrument and facility registry
- Add `data/facilities/`: omics instruments in Africa, operator, access model, contact.
- Link facilities to the studies they measured.

## Phase 4: Annual report
- "State of African Omics": OSI by country and year, coverage, and trends, released each year with a DOI.

## Later
- Optional federated layer that queries datasets held in African institutions without moving them.
- Version 2 scope review: computational reanalysis of African omics data; transcriptomics.

## Added after 0.3.0 review

- Account-free web submission (a small intake service with ORCID sign-in, so depositors need neither GitHub nor email and ORCID ownership is proven).
- Bulk deposit (one file with many studies) for core facilities and consortia.
- Method text mining from PDFs for articles that are not open access, run only on files the curator supplies.
