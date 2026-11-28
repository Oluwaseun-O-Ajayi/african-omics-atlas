"""One-time update: add the weekly retraction check to the harvest workflow.

Edits .github/workflows/harvest.yml in place so that any action versions updated by Dependabot are kept.
Safe to run more than once.
"""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "harvest.yml"
s = p.read_text(encoding="utf-8")
anchor = '          python scripts/run_pipeline.py ror --max 600 || echo "ROR lookups incomplete; they continue on the next run."\n'
line = '          python scripts/run_pipeline.py retractions || echo "Retraction check incomplete; it runs again next week."\n'
if line in s:
    print("Already applied: harvest.yml runs the retraction check.")
elif anchor not in s:
    raise SystemExit("Could not find the ROR step in harvest.yml; nothing changed. Send this message to your developer.")
else:
    p.write_text(s.replace(anchor, anchor + line, 1), encoding="utf-8")
    print("Updated harvest.yml: the weekly run now checks for retracted articles.")
