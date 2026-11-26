"""Finish the 25 November 2026 update: add the ROR step to two workflows without touching anything else.

The workflows are edited in place (not replaced) so that the action versions Dependabot updated stay as
they are. Safe to run more than once.

Run (PowerShell or Terminal, in the repository folder):
    python run/apply_update_2026-11-25.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDITS = [
    (".github/workflows/harvest.yml",
     "          python scripts/validate.py\n          python scripts/build.py\n          if [ -n \"$(git status --porcelain data/ candidates/excluded.csv)\" ]; then",
     "          python scripts/run_pipeline.py ror --max 600 || echo \"ROR lookups incomplete; they continue on the next run.\"\n"),
    (".github/workflows/intake.yml",
     "          if [ -z \"$(git status --porcelain data/)\" ]; then echo \"No new record.\"; exit 0; fi\n          python scripts/validate.py",
     None),
]


def main() -> int:
    ok = True
    for rel, anchor, before in EDITS:
        p = ROOT / rel
        text = p.read_text(encoding="utf-8")
        if "run_pipeline.py ror" in text:
            print(f"{rel}: already updated.")
            continue
        if anchor not in text:
            print(f"{rel}: the expected lines were not found; nothing changed. Send this message to the maintainer.")
            ok = False
            continue
        if before:
            new = text.replace(anchor, before + anchor, 1)
        else:
            first, second = anchor.split("\n", 1)
            new = text.replace(anchor, first + "\n          python scripts/run_pipeline.py ror --max 40 || echo \"ROR lookups incomplete; they continue on the next run.\"\n" + second, 1)
        p.write_text(new, encoding="utf-8", newline="\n")
        print(f"{rel}: ROR step added.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
