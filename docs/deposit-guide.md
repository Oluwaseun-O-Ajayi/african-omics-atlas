# Depositing a study

Deposit on the Atlas website: **Add your study** in the top menu (`deposit.html`). The form checks each answer as you type, keeps a draft in your browser, and produces a deposit file. Pressing **Submit on GitHub** opens a pre-filled issue; within minutes a reply gives your AOA ID or lists exactly what to fix. A free GitHub account is needed for online submission. Without one, download the deposit file and email it to the Atlas address shown at the foot of every page.

## Who can deposit

Studies with samples from an African country, or with a first, last or corresponding author whose main affiliation is in Africa. Deposits are accepted before submission, after acceptance, after publication, and for datasets with no article.

## The questions

| Section | What to give | Unusual cases |
|---|---|---|
| Stage and DOI | Published (with DOI), accepted, in preparation, or dataset only | Preprint only: choose "In preparation or under review". The title must match the DOI's title. |
| You | Your name as on ORCID, and your ORCID iD | The name on the ORCID record is checked. |
| What was studied, design, sample types | One organism group, one design, every sample type | Anything not listed: choose Other and name it. |
| Countries where samples were collected | Where collected, not where analysed | Purchased commercial material: leave empty. |
| First, last and corresponding authors | Name and the country of the first affiliation printed in the article | Dual appointments: the first one printed. |
| Facilities | The laboratory or core that ran the instruments, and its country | Commercial service: the country of the lab that ran the samples. |
| Methods (one block per assay) | Omics type and platform, then the questions for that platform | See below. |
| Data | Where the data are, and each repository accession | Not deposited yet: "Will be deposited at publication"; add the accession later with a correction. No suitable repository: upload to Zenodo (free, any file type, up to 50 GB per record) and give its DOI. |
| Funding | Each funder and its country, or "No external funding" | International organisations: their headquarters country. |
| Ethics and permits | Whether a committee approved the study, each committee and its country, the kind of consent, and any permits for non-human biological material collected in a country | Several committees (for example one in each country): list each. Collected plants, animals or microbes: give each access and benefit-sharing, collection or export permit and the issuing country. |
| Visibility | Public now, or embargo until a date (unpublished studies, up to three years) | See below. |

### Methods

After you choose the omics type and platform, the form shows only the questions that apply: for example ion source, polarity and acquisition for mass spectrometry; field strength, nuclei and pulse sequences for NMR; detector and label for LC or CE with optical detection; technique and spectral range for infrared or Raman; array type for microarrays. Instruments and software come from the PSI-MS controlled vocabulary with autocomplete, and any model or program can be typed.

- **A technique that is not listed:** choose **Other** as the platform (or omics type) and name it. Every list in the form has an Other choice with a box, and every assay ends with **Any other method detail not covered above**, a free-text box shown on the record page and included in search.
- **Positive and negative mode:** one assay with polarity "Both, in separate runs" (or "Both, polarity switching within a run"), or two assays if the runs differ in other ways.
- **Several platforms or omics types:** one block each (**Add another assay** copies the platform and instrument from the block above).

## Embargo

Choose **Embargo** under Visibility and pick the date (unpublished studies, up to three years). Then press **Submit privately (embargo)**. Your browser encrypts the deposit with the Atlas public key before it leaves your computer, so the GitHub issue shows only unreadable text and only the Atlas intake can open it. The public site shows only the AOA ID, the deposit date and the embargo date. On the date the full record is published automatically. To publish earlier, comment `release now` on your deposit issue.

## What you receive

An AOA identifier and a permanent page at `<site>/s/AOA000123.html`, with the sentence for your data availability statement:

> Study metadata are registered in the African Omics Atlas under accession AOA000123.

Unpublished deposits are *registered*; when the article appears, the Atlas finds its DOI and links it automatically.

## Editing a deposit

Open the deposit form, choose **Load it to edit**, select your deposit file, correct it, and paste the new file into your issue. For records that already have an ID, open a **Correct a record** issue.
