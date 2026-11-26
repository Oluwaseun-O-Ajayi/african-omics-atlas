# Adoption and launch plan

The goal: researchers cite AOA identifiers in data availability statements as routinely as they cite MetaboLights or PRIDE accessions. That depends on four things: identifiers that resolve for ever, a deposit that takes minutes, presence where researchers and journals already look, and visible institutional backing.

## 1. Before launch (must be done)

- [ ] Choose the permanent name and domain; set `site_url`, `repository_url` and `contact_email` in `atlas.config.json`. A custom domain (for example `africanomicsatlas.org`) outlives any one host; point it at GitHub Pages now and at an African host later without changing a single URL.
- [ ] Create the GitHub repository under your personal account. Keep it **private** while you review and run the backfill; make it **public on launch day** (GitHub Pages on a free account, Software Heritage and Zenodo archiving, and public trust all need a public repository).
- [ ] Enable Pages (source: GitHub Actions); add secrets `OPENALEX_MAILTO`, `OPENALEX_API_KEY` (optional), `NCBI_API_KEY` (optional), `MIRROR_URL`.
- [ ] Set up embargoed deposits: the private repository, the sealing keys and two secrets (`private-intake/README.md`).
- [ ] Add your personal email to `contact_email` in `atlas.config.json`.
- [ ] Create the Zenodo community for depositors without a repository: step by step in `docs/zenodo-community.md`.
- [ ] Work through the security checklist in `docs/security.md` (two-factor sign-in, branch protection, notifications).
- [ ] Set up the continuity safeguards in `docs/ownership-and-continuity.md` (domain, Zenodo, mirror, Software Heritage, local backup).
- [ ] Run `bash run/setup_github.sh` to create the issue labels the deposit workflow uses.
- [ ] Run the full backfill (docs/harvesting.md), then triage West Africa first so the launch shows real depth.
- [ ] Have the six seed records reviewed by a second curator (they currently list `oluwaseun-o-ajayi` as the only curator).
- [ ] Open the website's Deposit page on a phone and a laptop and complete one deposit of each kind (public, embargoed).
- [ ] Connect the repository to Zenodo and publish release v1.0.0; add the Zenodo concept DOI to `CITATION.cff` and the website.
- [ ] Do one test deposit of each kind through the form, end to end, in the separate private repository `aoa-test` (docs/launch-plan.md, step 9), so test identifiers never enter the permanent ledger.

## 2. Make AOA identifiers resolvable everywhere

- **Bioregistry** (bioregistry.io): propose the prefix `aoa` with pattern `^AOA\d{6}$` and the URI format `<site_url>/s/$1.html`. Proposals are made through its GitHub issue form.
- **identifiers.org**: request a namespace for the same pattern, so `identifiers.org/aoa:AOA000123` redirects to the record page.
- **FAIRsharing**: register the Atlas as a database, with the schema and curation guide as its standards.
- **re3data** (re3data.org): suggest the Atlas through its "Suggest" form. re3data lists research data repositories; its editors decide whether a catalog of study metadata qualifies. A listing in FAIRsharing or re3data is what journals and funders check when they ask whether a resource is recognised. The Atlas holds study metadata, not the raw data, so AOA identifiers are cited beside repository accessions, not instead of them.
- **Google Dataset Search**: already enabled; the home page describes the Atlas as a whole (schema.org `DataCatalog` and `Dataset`, with the download links and your ORCID as creator), every record page carries its own `Dataset` markup, and the sitemap lists every page once `site_url` is set. Verify the site in Google Search Console and submit `sitemap.xml`.

## 3. Be where researchers already are

- Deposit studies from your own African collaborations that meet the scope, and cite their AOA IDs in those manuscripts.
- Write to editors who have shown interest in African omics (for example the guest editor of the *Journal of Proteome Research* special issue on multiomics in Africa and the Middle East) proposing that their authors cite an AOA ID alongside repository accessions.
- Ask societies, networks and platforms (H3ABioNet, DIPLOMICS, African mass spectrometry and metabolomics groups) to list the deposit link and to nominate country curators.
- Publish a data descriptor (Database or Scientific Data) after the backfill; it becomes the paper people cite when they use the Atlas.
- Release an annual "State of African Omics" report with the Omics Sovereignty Index by country and year, each with a DOI.

## 4. Evidence of impact (collected automatically)

`site/data/summary.json` records, at every build: studies, registered and author-submitted deposits, distinct depositors, countries covered and verified records. Keep a dated copy of each release. Independent use (deposits by groups you do not know, journals citing AOA IDs, citations of the data descriptor, invitations to speak, partner endorsements) is the evidence that counts, for any reviewer.

## 5. Sustainability

- Content is plain files: the whole Atlas can move to an African institution's server without breaking an identifier, because the domain is yours.
- The founding maintainer role is written into `docs/governance.md`; a steering group with a majority at African institutions takes over rule changes as the community grows.
