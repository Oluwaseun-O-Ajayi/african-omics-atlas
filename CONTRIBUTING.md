# Contributing

Thank you for helping build the African Omics Atlas.

## Deposit a study
Use the **Deposit a study (get an AOA ID)** issue form. Answers are checked automatically and the ID is issued within minutes, before or after publication. See `docs/deposit-guide.md`.

## Correct a record
Open a **Correct a record** issue quoting the record ID (for example `AOA000003`) and the evidence. Corrections are applied within 30 days.

## Curate
1. Read `docs/curation-guide.md` in full.
2. Set up the tools (see README, Quick start) and run `python -m pytest -q`.
3. Edit or add records in `data/studies/`, run `python scripts/validate.py`, and open a pull request.
4. Another curator reviews and approves. Do not verify studies you co-authored.

## Code
Keep the website free of external runtime dependencies (no CDNs, trackers or analytics). Add tests for any change to `scripts/atlas_lib.py`, because it computes the published indicators.

## Terms for contributions
By opening a pull request, deposit or correction you confirm that you have the right to submit it, and you license code contributions under the Apache License 2.0 and record or vocabulary contributions under CC BY 4.0, the same licences the Atlas uses. Contributors keep the copyright in their own contributions and are credited in the git history and on the records they deposit. Ownership of the Atlas, its name and the `AOA` identifier prefix stays with the founder (see `NOTICE` and `docs/ownership-and-continuity.md`).
