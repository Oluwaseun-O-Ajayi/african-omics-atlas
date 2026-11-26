#!/usr/bin/env bash
# Writes a complete, single-file copy of the repository (all history and branches).
# Program: Terminal (macOS/Linux) or Git Bash (Windows).  Usage: bash run/backup.sh [folder]
set -euo pipefail
cd "$(dirname "$0")/.."
git rev-parse --git-dir >/dev/null 2>&1 || { echo "Run this inside the git repository."; exit 1; }
DEST="${1:-$HOME/aoa-backups}"
mkdir -p "$DEST"
FILE="$DEST/aoa-$(date +%Y-%m-%d).bundle"
git bundle create "$FILE" --all
git bundle verify "$FILE" >/dev/null && echo "Backup written and verified: $FILE"
ls -1t "$DEST"/aoa-*.bundle | tail -n +13 | xargs -r rm --   # keep the 12 most recent
