# Launch plan: live before 31 December 2026 (setup this weekend)

Each step names the program to use. Complete them in order.

## Saturday: repository, keys, first harvest (about 3 hours of your time)

1. **Browser, github.com:** create the **private** repository `african-omics-atlas` under `oluwaseun-o-ajayi`. Complete the account steps in `docs/security.md`.
2. **Browser, openalex.org:** create a free account and copy the API key (Settings > API key).
3. **Terminal:** unzip the package, then from inside the folder:
   ```
   git init -b main
   git config user.name "Oluwaseun O. Ajayi"
   git config user.email "your-personal-address@example.com"
   git add -A
   git commit -m "African Omics Atlas 0.3.0"
   git remote add origin https://github.com/oluwaseun-o-ajayi/african-omics-atlas.git
   git push -u origin main
   ```
   Check: the files appear on GitHub and the `validate` workflow shows a green tick under Actions.
4. **Browser:** add the repository secrets `OPENALEX_MAILTO` (your email) and `OPENALEX_API_KEY`. **Terminal:** `bash run/setup_github.sh` for the issue labels.
5. **Terminal:** set the keys, check every source, then start the full harvest:
   ```
   export OPENALEX_API_KEY="..."; export OPENALEX_MAILTO="your-personal-address@example.com"
   python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
   python scripts/run_pipeline.py check        # check: every source answers 200
   bash run/harvest_local.sh                   # runs until the OpenAlex daily allowance is used
   ```
   Leave the computer awake and connected. If the computer fails or you must stop, nothing is lost: on GitHub, Settings > Secrets and variables > Actions > Variables, add `AOA_GITHUB_HARVEST` with the value `on`. GitHub then runs the harvest every day until it is complete (a full sweep takes about 3 days of the OpenAlex allowance and fits within the free monthly minutes of a private repository).

## Sunday: continue the harvest, index the sure cases

6. **Terminal:** run `bash run/harvest_local.sh` again; it continues where it stopped (OpenAlex allowance resets at midnight UTC, 7 pm Eastern).
7. **Terminal:** `python scripts/run_pipeline.py auto` to index high-confidence studies, `python scripts/run_pipeline.py ror` to link institutions, facilities and funders to ROR, then `python scripts/run_pipeline.py status` to see the totals. Before pushing, run `git pull --rebase origin main` (GitHub has changes your computer does not), then commit and push: the site rebuilds automatically.

## Following week: finish and review

8. Day 3 of the harvest if needed (same command). Triage the spreadsheets for West Africa first (`docs/harvesting.md`).
9. Make one test deposit of each kind (public and embargoed) in a second private repository, `aoa-test`, created from the same package with steps 1, 3 and 4. Test IDs then never enter the real ledger, which is permanent. Then ask one colleague to review the six seed records and a sample of auto-indexed records.
9a. **Accuracy study** (`docs/accuracy.md`): `python scripts/evaluate.py sample --n 200`, check the sheet against the articles (ideally with a second person), then `python scripts/evaluate.py score ...`. The result appears on the website and in the report.
9b. **Ethics fields on the six seed records:** add the `ethics` block to each from its article's ethics statement (curation guide, "Ethics and permits").
9c. **People:** send the advisory board invitations (`docs/advisory-board-invitation.md`) and ask a francophone colleague to review the French pages (`docs/translation.md`).
10. Set up the embargo keys (`private-intake/README.md`) and the Zenodo community (`docs/zenodo-community.md`).

## Launch (target: mid-December, before 31 December at the latest)

11. **Browser:** make the repository public. Settings > Pages > Source: GitHub Actions. Settings > Secrets and variables > Actions > Variables: add `AOA_GITHUB_HARVEST` = `on`, so the continual harvest runs on GitHub from now on. Then complete the launch-day items in `docs/security.md` (branch ruleset; secret scanning and push protection). Check: the site opens at the Pages address, and the `harvest` workflow can be started by hand.
12. **Text editor:** remove the word `beta` from the header of `site/index.html`, `site/deposit.html` and `site/facilities.html` (the `<span>beta</span>` after the name), and delete the line `"stage": "beta",` from `atlas.config.json` (it labels the report page).
13. **Browser, zenodo.org:** connect the repository. In `CITATION.cff` set `version: "1.0.0"` and `date-released`, commit, then create release `v1.0.0` on GitHub. Check: Zenodo shows a DOI. Add it to `CITATION.cff` as a line `doi: "10.5281/zenodo.<number>"` (use the concept DOI, which always resolves to the latest release) and the record number as `zenodo_record` in `atlas.config.json`. Commit: the citation text on the website and on every record page updates itself.
14. **Browser:** register the Atlas where funders, journals and search engines look (`docs/adoption.md`, section 2): Bioregistry and identifiers.org (the `aoa` prefix), FAIRsharing, re3data, and Google Search Console (submit `sitemap.xml`). Then publish the launch report and announce.

## After launch: the search keeps running

The first harvest is not the last. The `harvest` workflow runs every Monday for the current and previous year, so new publications enter within a week of being indexed. In the first five days of January, April, July and October it re-sweeps every year from 1900, catching older articles that databases index late and items from newly added sources. Author deposits arrive continuously. No action is needed from you beyond triaging the borderline candidates it lists.

## Reports and papers

| What | When | Where |
|---|---|---|
| "State of African Omics 2026", a short report with the charts and figures from the site | January 2027 | Zenodo (DOI the same day), linked from the site |
| Preprint describing the Atlas | Launch week | A preprint server |
| Data paper describing the Atlas | When the first harvest is triaged | A data journal (for example a data-descriptor journal) |
| Nucleic Acids Research Database Issue | Pre-submission inquiry with a working URL; for new databases the article deadline is 15 August, so the realistic target is the 2028 issue | Nucleic Acids Research (by invitation) |
| Annual report | Every January | Zenodo, with each year's release DOI |
