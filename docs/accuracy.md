# Measuring accuracy

Two numbers say how far the Atlas can be trusted, and both are published with their sample sizes, dates and 95% confidence intervals.

| Measure | Question | How |
|---|---|---|
| **Precision** | Of the studies indexed automatically, what share are correct? | A random sample of auto-indexed records, checked by hand against the articles. |
| **Recall** | Of the studies that should be in the Atlas, what share did the harvest find? | Comparison with an independent reference list that the harvest did not use. |

Results are stored in `data/accuracy.json`; the website's Method section and the launch report show them automatically after the next build.

## Precision

Program: Terminal (macOS) or PowerShell (Windows), in the repository folder.

1. Draw the sample. The seed is fixed, so anyone can draw the same records and repeat the check:
   ```
   python scripts/evaluate.py sample --n 200
   ```
   Check: `candidates/sheets/precision_sample.csv` exists and has 200 rows (fewer if fewer records are auto-indexed).
2. Open the sheet in Excel or LibreOffice. Each row links to the article and shows what the Atlas recorded. For each `ok_` column write `yes` or `no`; leave it empty if the article does not let you decide. Save as CSV.
3. For the strongest result, a second person checks the same rows independently on a copy of the sheet.
4. Score:
   ```
   python scripts/evaluate.py score candidates/sheets/precision_sample.csv
   ```
   With a second checker: add `--second <their file>`. Agreement is reported as Cohen's kappa; values above 0.8 indicate strong agreement.
5. Rebuild (`python scripts/build.py`), commit and push.

Every error found in the sample is also a correction: fix those records with the usual correction process, so the sample improves the Atlas as well as measuring it. Quote the precision of the sample as drawn, before corrections.

Why 200: at a true precision near 90%, a sample of 200 gives a 95% confidence interval of about ±4 percentage points. A sample of 100 gives about ±6.

## Recall

1. Choose a reference list made independently of the Atlas harvest, for example a research consortium's or funder's publication list, or the included-studies table of a published systematic review of African omics. Save it as CSV with a `doi` or `pmid` column.
2. Remove studies outside the Atlas scope (reviews, single-analyte work), so recall is measured only against studies the Atlas should hold.
3. Run:
   ```
   python scripts/evaluate.py recall reference.csv --name "Name of the list"
   ```
4. The result gives two figures: the share already in the Atlas, and the share found by the harvest (in the Atlas or awaiting triage). `candidates/sheets/recall_missed.csv` lists each missed study, with the triage state and reason when the harvest saw it but did not index it. Studies the harvest never saw point to search terms or sources to add.

Report recall separately for each reference list; lists differ in what they cover, and pooling them would hide that.

A field that the record leaves empty although the article gives it is marked `missing` in the sheet. It is counted apart from errors and published as a completeness figure, so a gap is never presented as a wrong value. Author countries are judged in the article's order, because the first affiliation decides the leadership indicator.
