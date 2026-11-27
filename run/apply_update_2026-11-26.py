"""Add the dataset-linking step to the GitHub harvest workflow, keeping Dependabot's action versions.

Safe to run more than once. Run (PowerShell or Terminal, in the repository folder):
    python run/apply_update_2026-11-26.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / ".github" / "workflows" / "harvest.yml"
ANCHOR = "      - run: python scripts/run_pipeline.py score\n"
LINE = "      - run: python scripts/run_pipeline.py link --max 1000 || echo \"Dataset linking incomplete; it continues on the next run.\"\n"

text = P.read_text(encoding="utf-8")
if "run_pipeline.py link" in text:
    print("harvest.yml: already updated.")
elif ANCHOR not in text:
    print("harvest.yml: the expected line was not found; nothing changed. Send this message to the maintainer.")
    raise SystemExit(1)
else:
    P.write_text(text.replace(ANCHOR, LINE + ANCHOR, 1), encoding="utf-8", newline="\n")
    print("harvest.yml: dataset-linking step added.")
