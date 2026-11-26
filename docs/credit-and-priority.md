# Credit, priority and how the Atlas is shared

The Atlas is open so that anyone can check and reuse it. Openness and credit are compatible when the right steps are taken in the right order. Ideas themselves cannot be owned; what protects credit is a dated public record that you created the work first, licences that require attribution, and a name others cannot use.

## 1. Make the founding date provable (before or on launch day)

- **Git history.** Every commit records its date and author. Commit under your own name and personal email from the first day (`docs/ownership-and-continuity.md`).
- **A citable founding record with a DOI.** On launch day, make the first GitHub release (`v1.0.0`) with Zenodo connected. Zenodo gives it a DOI and a permanent, dated copy at CERN. This is the strongest evidence of priority.
- **A preprint.** Post a short description of the Atlas (aims, design, first results) on a preprint server in the same week. It is dated, citable, indexed by Google Scholar, and it puts your name on the concept in the literature.
- **Software Heritage.** The mirror workflow asks Software Heritage to archive the public repository; its archive records the date the code was first seen.

## 2. Licences that require credit

| What | Licence | What it requires of anyone who reuses it |
|---|---|---|
| Code | Apache License 2.0 | Keep the copyright notice and the `NOTICE` file, which names you as founder, in every redistribution; state changes |
| Records and vocabularies | CC BY 4.0 | Credit the Atlas, its founder and the release, as specified in `LICENSE-DATA.md` |
| Name "African Omics Atlas" and the `AOA` prefix | Not licensed | Nobody else may issue AOA identifiers or present a copy as the Atlas |

**Why not "non-commercial" or "no derivatives" licences?** They block journals, indexing services, companies that build reagents and public agencies from using the data, which slows adoption and citations. Attribution licences give credit without limiting reach.

**What these licences cannot stop.** Someone may build a similar database from scratch with their own code and data. That is not theft, and no licence prevents it. What you have that they do not: the date, the DOI, the name, the identifiers researchers already cite, and the record of being first.

## 3. Credit on every page and every reuse

- Every page carries "Founded by Oluwaseun O. Ajayi".
- `CITATION.cff` makes GitHub show a "Cite this repository" button with your name.
- Every record page shows the sentence for data availability statements, which names the Atlas.
- Release notes, the annual report and the data paper list you as founder and corresponding author.

## 4. The name

Register the domain in your name now. Trademark registration of "African Omics Atlas" is a legal step: a lawyer or your country's trademark office can advise on cost and classes. Until then, consistent public use of the name with your name beside it builds an unregistered claim in many jurisdictions.

## 5. Sharing order

1. Repository private while you review and run the first harvest.
2. Launch day: make the repository public, publish release `v1.0.0` (Zenodo DOI), point the domain, then announce.
3. Same week: preprint.
4. Later: the data paper and annual reports, each citing the release DOI.

This is practical guidance, not legal advice.
