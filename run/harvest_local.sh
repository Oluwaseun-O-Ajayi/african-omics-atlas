#!/usr/bin/env bash
# Full or incremental harvest in any terminal on a laptop or desktop (macOS/Linux, or WSL on Windows).
# Usage:  bash run/harvest_local.sh            # full backfill 1900 to this year
#         bash run/harvest_local.sh weekly     # current and previous year only
set -euo pipefail
cd "$(dirname "$0")/.."

# 1. Environment (created once, reused after)
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
pip install -q -r requirements.txt

# 2. Settings check: stop early if keys are missing or sources are unreachable
: "${OPENALEX_MAILTO:?Set OPENALEX_MAILTO to your email first: export OPENALEX_MAILTO=you@personal-email}"
[ -n "${OPENALEX_API_KEY:-}" ] || echo "Note: OPENALEX_API_KEY is not set. Get a free key at openalex.org (Settings > API key); without it the run stops early each day."
python scripts/run_pipeline.py check

# 3. Harvest
YEAR=$(date +%Y)
if [ "${1:-full}" = "weekly" ]; then
  python scripts/run_pipeline.py harvest --from $((YEAR-1)) --to "$YEAR" --refresh
else
  python scripts/run_pipeline.py harvest --from 1900 --to "$YEAR"
fi

# 4. Enrich, score, export sheets, and show where things stand
python scripts/run_pipeline.py enrich
python scripts/run_pipeline.py link
python scripts/run_pipeline.py score
python scripts/run_pipeline.py export --size 200
python scripts/run_pipeline.py status
echo "Sheets are in candidates/sheets/. Fill them, then: python scripts/run_pipeline.py import <sheet> --curator oluwaseun-o-ajayi"
