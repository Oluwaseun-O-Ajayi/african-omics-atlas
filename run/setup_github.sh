#!/usr/bin/env bash
# One-time GitHub setup after pushing the repository. Needs the GitHub CLI (gh) logged in: gh auth login
# Usage: bash run/setup_github.sh
set -euo pipefail
gh label create deposit   --color 1b64be --description "Study deposit (automatic ID minting)" --force
gh label create minted    --color 0aac23 --description "AOA ID issued" --force
gh label create needs-fix --color f2a600 --description "Submission answers need revision" --force
gh label create correction --color ec4647 --description "Correction to a record" --force
gh label create facility  --color 5319e7 --description "Facility registration (automatic AOAF ID)" --force
echo "Now add Actions secrets: gh secret set OPENALEX_MAILTO; gh secret set OPENALEX_API_KEY; gh secret set NCBI_API_KEY"
echo "Then enable Pages: Settings > Pages > Source: GitHub Actions"
