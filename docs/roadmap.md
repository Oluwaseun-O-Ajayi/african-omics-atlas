# Roadmap

## Vision

The African Omics Atlas is to be the global reference for omics science involving Africa: the record that researchers, journals, funders and governments consult to see where the work was done, who led it, where the data are held and who paid for it. Its identifiers (AOA for studies, AOAF for facilities) and its researcher and institution profiles should become part of how this work is published, credited and funded.

It serves three uses, each built on the same verified record:

- **Evidence.** A dataset on which researchers, funders and governments can measure how funding, infrastructure and policy relate to who leads the science, where it is measured and where the data stay, by country and over time (`docs/research-use.md`).
- **Discovery.** A place where funders, partners and collaborators find African-led work, the people who led it and the facilities that measured it, from what the articles show rather than from reputation.
- **Credit.** Permanent identifiers and profiles that give researchers and institutions credit for the work they lead, measure and hold.

The Atlas earns that position through four things, in this order: a record that is complete and measured for accuracy; identifiers that other systems resolve and link to; adoption by journals, funders and institutions; and scholarly standing through peer-reviewed description and annual reporting.

Founded by Oluwaseun O. Ajayi, who directs it. See `NOTICE` and `docs/ownership-and-continuity.md`.

## Done

- Schema, curation guide, harvester, validator and website (0.1.0).
- Permanent AOA identifiers, self-service deposit, multi-source harvesting pipeline and automatic indexing (0.2.0).
- Ethics and benefit-sharing fields, ROR linking, accuracy method, French interface and report, facilities directory with AOAF identifiers (0.3.0).
- Sources: OpenAlex, Europe PMC, PubMed, DataCite, MetaboLights, PRIDE, BioStudies, Metabolomics Workbench, ProteomeXchange and ENA/SRA; linking of datasets to the articles that cite them.
- Record improvement links on every record (corrections, author confirmation, telling the authors), follow feeds by country and omics type, the Get involved page with role descriptions and terms.
- Researcher profiles keyed to ORCID and institution pages keyed to ROR, with opt-out.
- Weekly retraction check; "No external funding (stated in article)" as its own funding category.
- Funders of auto-indexed records filled from publisher funding metadata; exports carry funder names, ROR identifiers and the evidence for each.
- Guide to using the Atlas as a research dataset (`docs/research-use.md`).
- Homepage loads a slim catalog and fetches search words on first search.
- Facility names read from article Methods; facilities directory lists African facilities named in studies, with a claim button.

## Now: before launch

- Finish the OpenAlex harvest, the dataset linking and the review of newly indexed records.
- Measure and publish accuracy on a hand-checked random sample (`docs/accuracy.md`).
- Set the contact address, invite the scientific advisory board, complete the French review, generate the embargo keys.
- Legal review of the contributor terms, governing law and trademark registration of the name.
- Make the repository public, set the security settings, remove the beta label, and publish release 1.0.0 with its Zenodo DOI in `CITATION.cff`.

## Next: make the Atlas the record

- **Funding review at scale.** Curators check the funding statements of auto-indexed records, starting with the most cited and the most recent, so that funding analyses can rest on `stated` evidence. Publish the share of records at each evidence level on the website and in the report.
- **Country pages.** One page per country with its studies, leadership, measurement, data custody and funding over time, its facilities and its institutions, each figure with its denominator.
- **"Listed in the African Omics Atlas" badge** that laboratories, journals and authors can embed, linking to the record.

## Next: connect to the systems scientists already use

- **Europe PMC External Links**, so that each article on Europe PMC links to its AOA record.
- **Identifiers.org and Bioregistry** prefix registration, so `aoa:AOA000123` resolves anywhere.
- **Wikidata property** for the AOA identifier, through the community property proposal process.
- **FAIRsharing and re3data** listings.
- Account-free web submission with ORCID sign-in, so depositors need neither GitHub nor email and ORCID ownership is proven.
- Bulk deposit (one file with many studies) for core facilities and consortia.

## Next: evidence for policy, funding and investment

These are built once accuracy is published and at least half of the funding fields rest on `stated` or `structured_metadata` evidence, so that nothing is shown before it can be defended.

- **Funding and capacity view.** For each country, omics type and funder: number of studies, share African-led, share measured and held in Africa, facilities used, and studies that state no external funding (work done without outside money). Every figure carries its denominator and evidence level.
- **Funder type.** Each funder classed as government, philanthropy, multilateral, industry or institution, from ROR and the funder's own description, so analyses can compare kinds of funding.
- **Award identifiers.** Grant numbers from publisher funding metadata where open, so studies can be joined to funders' own grant databases.
- **Funder and partner briefings.** On request, a short evidence brief for a funder, government or journal on its field or region, built from the public data and published with the method.
- **Opportunity statements (opt-in).** A researcher with a profile may add a short statement of what would advance their work (instrument time, a collaborator, training, funding). Shown only on their profile and in an opt-in list that funders and partners can follow by country and omics type. No scores, no rankings, no payment.
- **Research use.** Quarterly dataset releases with DOIs; a list of publications that use the Atlas.
- **Scale.** When the catalog nears 10,000 records (about 6 MB of compressed data on first load at today's record size), split the homepage data by country and load the rest on demand, still without a server.

## Next: direction for the field and a place to meet

The Atlas should help African scholars decide what to work on next and find the people and money to do it. Each piece below is built from data or written by named people, and each is moderated.

- **Frontiers and gaps (from data).** Each quarter, compare growth worldwide (OpenAlex counts by omics type, platform and sample type) with growth in Africa (the Atlas). Show where the world is moving fast and Africa is absent, and where Africa already leads. Every figure links to its query, so anyone can check it.
- **Perspectives (written by people).** Short signed pieces by African and international scholars on where a field is going and what African laboratories could lead, reviewed by the advisory board before publication. No unsigned or machine-written commentary.
- **Annual State of African Omics.** The report extended with the frontiers analysis and a small number of perspectives, released with a DOI.
- **Needs and offers board.** Researchers with a profile post a need or an offer: a collaborator, samples, instrument time, analysis help, training, a student place. Posts are signed with ORCID, reviewed before they appear, expire after six months, and can be followed by country and omics type. Built on a moderated form first; a sign-in system only if use justifies it.
- **Open calls.** A list of open funding calls and fellowships relevant to omics in Africa, each with a link to the funder's own page and its deadline, checked before listing and removed when closed. Funders may submit calls; listing is free and confers no endorsement.
- **Matching.** Once the board and calls exist, a researcher's need can be shown beside open calls and facilities that fit it. Matches are suggestions shown to the researcher, never a ranking.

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
