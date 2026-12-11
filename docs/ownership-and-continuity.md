# Ownership and continuity

This page records who owns the African Omics Atlas, what each hosting service may and may not do with it, and how the Atlas survives the loss of any single service. It is a practical record, not legal advice.

## Founder and ownership

The African Omics Atlas was conceived, designed and founded by **Oluwaseun O. Ajayi** (ORCID [0000-0003-0040-7217](https://orcid.org/0000-0003-0040-7217)). The founder statement is in [`NOTICE`](../NOTICE) and must be kept in every copy, fork and mirror.

| Part | Owner | Licence |
|---|---|---|
| Code (scripts, site, workflows) | Oluwaseun O. Ajayi | Apache 2.0 ([`LICENSE`](../LICENSE)); redistributions must keep `NOTICE` |
| Schema, vocabularies, curated records | Oluwaseun O. Ajayi as compiler of the database | CC BY 4.0 ([`LICENSE-DATA.md`](../LICENSE-DATA.md)) |
| Name "African Omics Atlas" and the `AOA` identifier prefix | Oluwaseun O. Ajayi | Not licensed; see below |
| Studies described in records | Their authors and publishers | Unchanged; the Atlas stores metadata only |

Open licences let others reuse the code and data with attribution. They do not transfer ownership, and they do not allow anyone to issue identifiers under the `AOA` prefix or present a copy as the Atlas. A fork is a copy, not the Atlas.

### Keep the project independent

- Create the GitHub account, the domain, the Zenodo account and the contact mailbox with a **personal** email address, and pay for them personally.
- Develop on a personal computer and personal accounts. Do not use institutional computers, clusters, storage, email or paid staff time for this project. If a question about an employer's or university's intellectual-property policy ever arises, read that policy directly or ask a lawyer; this page cannot answer it.
- Set the git identity on your own machine before the first commit (program: Terminal on macOS/Linux, PowerShell on Windows):

  ```
  git config --global user.name "Oluwaseun O. Ajayi"
  git config --global user.email "your-personal-address@example.com"
  git config --global user.name        # check: prints your name
  git config --global user.email       # check: prints the personal address
  ```

- Keep commits under your own name. Outside contributors sign off their work under the terms in [`CONTRIBUTING.md`](../CONTRIBUTING.md), which licenses their contributions to the project under the same licences.

## What GitHub can and cannot do

GitHub's Terms of Service state that users own the content they post and that GitHub does not claim ownership of it. Users grant GitHub only the permissions it needs to host and display that content (for example storing, copying for backup and showing it to visitors of a public repository). The Atlas's licences, founder statement and copyright stay with the founder.

GitHub could still change its terms, suspend an account, or stop a service. The Atlas is therefore built so that GitHub is a convenience, not a dependency.

## Why the Atlas does not depend on any one service

| Risk | What protects the Atlas |
|---|---|
| GitHub account suspended or GitHub shuts down | Every clone is a complete copy with full history. A mirror to a second forge (Codeberg or GitLab) once configured (step 3 below), and local git bundles (step 5). |
| Hosting of the website ends | The site is plain static files built by `python scripts/build.py`. It runs on any web host, object store or a USB stick (`python -m http.server` in `site/`). |
| Identifiers stop resolving | The domain is owned personally and points wherever the site lives. The ledger `data/ids.csv` is append-only and travels with every copy, so `AOA` IDs keep their meaning. |
| Long-term loss | Quarterly releases archived by Zenodo (CERN) with a DOI each; source archived by Software Heritage. |
| Workflows unavailable | Every workflow is a script that runs on a laptop: harvest (`run/harvest_local.sh`), validation, build, intake and embargo release. |

## Set up the safeguards (once)

1. **Domain.** Register a domain in your own name (for example `africanomicsatlas.org`). Point it at GitHub Pages now; it can be pointed elsewhere later without changing any identifier. Put the address in `atlas.config.json` as `site_url`.
2. **Zenodo.** Sign in to zenodo.org with your personal GitHub account, open *GitHub* in the Zenodo menu and switch the repository on. Each GitHub release then gets a DOI and a permanent copy at CERN. The `snapshot` workflow makes a release every quarter.
3. **Mirror.** Create an empty repository on Codeberg (codeberg.org) or GitLab. Create an access token there with write access, and save the push URL as the GitHub secret `MIRROR_URL` (Settings > Secrets and variables > Actions), in the form `https://USERNAME:TOKEN@codeberg.org/USERNAME/african-omics-atlas.git`. The `mirror` workflow pushes every change to it.
4. **Software Heritage.** The `mirror` workflow also asks Software Heritage to archive the public repository. You can do the same by hand at archive.softwareheritage.org (Save Code Now).
5. **Local copy.** Run `bash run/backup.sh` (Terminal) once a week, or schedule it. It writes a single-file git bundle with the whole history to `~/aoa-backups/`. Keep one copy on an external drive or personal cloud storage.

## Succession

So that no one else has to decide what happens to the Atlas if the founder cannot act for a long period:

- Keep a short written instruction with your personal papers naming a trusted person (and a second choice) who may receive access to the domain, the GitHub account recovery codes, the Zenodo account and the deposit key, and what they may do: keep the Atlas running unchanged and credited to the founder, or hand it to a named institution on the same terms.
- Store the recovery codes and the private deposit key in a password manager that supports emergency access, rather than in any shared or institutional drive.
- Until such an instruction is used, no one else holds administrative rights.

## Restore from a backup

```
git clone ~/aoa-backups/aoa-2027-01-01.bundle african-omics-atlas   # or clone the mirror URL
cd african-omics-atlas
python -m pip install -r requirements.txt
python scripts/validate.py         # check: "All records valid"
python scripts/build.py            # check: site/ rebuilt
```

Then push to any new host and point the domain at it.
