"""One-time update: add the weekly funder fill to the harvest workflow.

Edits .github/workflows/harvest.yml in place so that any action versions updated by Dependabot are kept.
The fill runs just before the ROR step, so new funder names are linked to ROR in the same run. Safe to run more than once.
"""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "harvest.yml"
s = p.read_text(encoding="utf-8")
anchor = '          python scripts/run_pipeline.py ror --max 600 || echo "ROR lookups incomplete; they continue on the next run."\n'
line = '          python scripts/run_pipeline.py funders || echo "Funder fill incomplete; it continues next week."\n'
if line in s:
    print("Already applied: harvest.yml fills funders.")
elif anchor not in s:
    raise SystemExit("Could not find the ROR step in harvest.yml; nothing changed. Send this message to your developer.")
else:
    p.write_text(s.replace(anchor, line + anchor, 1), encoding="utf-8")
    print("Updated harvest.yml: the weekly run now fills funders from publisher metadata.")
