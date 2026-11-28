# Roadmap

## Vision

The African Omics Atlas is to be the global reference for omics science involving Africa: the record that researchers, journals, funders and governments consult to see where the work was done, who led it, where the data are held and who paid for it. Its identifiers (AOA for studies, AOAF for facilities) and its researcher and institution profiles should become part of how this work is published, credited and funded.

The Atlas earns that position through four things, in this order: a record that is complete and measured for accuracy; identifiers that other systems resolve and link to; adoption by journals, funders and institutions; and scholarly standing through peer-reviewed description and annual reporting.

Founded by Oluwaseun O. Ajayi, who directs it. See `NOTICE` and `docs/ownership-and-continuity.md`.

## Done

- Schema, curation guide, harvester, validator and website (0.1.0).
- Permanent AOA identifiers, self-service deposit, multi-source harvesting pipeline and automatic indexing (0.2.0).
- Ethics and benefit-sharing fields, ROR linking, accuracy method, French interface and report, facilities directory with AOAF identifiers (0.3.0).
- Sources: OpenAlex, Europe PMC, PubMed, DataCite, MetaboLights, PRIDE, BioStudies, Metabolomics Workbench, ProteomeXchange and ENA/SRA; linking of datasets to the articles that cite them.
- Record improvement links on every record (corrections, author confirmation, telling the authors), follow feeds by country and omics type, the Get involved page with role descriptions and terms.

## Now: before launch

- Finish the OpenAlex harvest, the dataset linking and the review of newly indexed records.
- Measure and publish accuracy on a hand-checked random sample (`docs/accuracy.md`).
- Set the contact address, invite the scientific advisory board, complete the French review, generate the embargo keys.
- Counsel review of the contributor terms.
- Make the repository public, set the security settings, remove the beta label, and publish release 1.0.0 with its Zenodo DOI in `CITATION.cff`.

## Next: make the Atlas the record

- **Researcher profiles keyed to ORCID.** A permanent page per researcher showing the studies they led, where the work was measured, where the data are held and who funded it. Built only from facts printed in the articles; authors can confirm, complete or ask to be removed.
- **Institution and country pages keyed to ROR.** The same four facts for each university, hospital, institute and country.
- **"Listed in the African Omics Atlas" badge** that laboratories, journals and authors can embed, linking to the record.

## Next: connect to the systems scientists already use

- **Europe PMC External Links**, so that each article on Europe PMC links to its AOA record.
- **Identifiers.org and Bioregistry** prefix registration, so `aoa:AOA000123` resolves anywhere.
- **Wikidata property** for the AOA identifier, through the community property proposal process.
- **FAIRsharing and re3data** listings.
- Account-free web submission with ORCID sign-in, so depositors need neither GitHub nor email and ORCID ownership is proven.
- Bulk deposit (one file with many studies) for core facilities and consortia.

## Then: scholarly standing and adoption

- **Founding database paper.** Target: the Nucleic Acids Research Database Issue (by invitation after a pre-submission inquiry with a fully functional URL; deadline for new databases 15 August each year). Alternatives: Database, Scientific Data.
- **Annual report, "State of African Omics Research"**, released each year with a DOI, in English and French.
- **Journal adoption.** Ask journals, starting with African journals, to accept AOA accessions in data availability statements.
- Recruit country curators, starting with Nigeria, Ghana, Kenya, South Africa, Egypt and Senegal.
- Publish the Omics Sovereignty Index once each dimension has at least 10 assessed studies per region.

## Later

- Optional federated layer that queries datasets held in African institutions without moving them.
- Method text mining from PDFs for articles that are not open access, run only on files a curator supplies.
- Version 2 scope review: computational reanalysis of African omics data.
- Additional interface languages (Arabic, Portuguese, Swahili) with native-speaker reviewers.
