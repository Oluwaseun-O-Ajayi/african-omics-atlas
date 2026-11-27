# Full or incremental harvest on Windows PowerShell (or any terminal on Windows).
# Usage:  powershell -ExecutionPolicy Bypass -File run\harvest_local.ps1            # full backfill
#         powershell -ExecutionPolicy Bypass -File run\harvest_local.ps1 weekly     # last two years
param([string]$Mode = "full")
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path .venv)) { py -3 -m venv .venv }
. .\.venv\Scripts\Activate.ps1
pip install -q -r requirements.txt
if (-not $env:OPENALEX_MAILTO) { throw "Set your email first:  `$env:OPENALEX_MAILTO = 'you@personal-email'" }
python scripts/run_pipeline.py check
$year = (Get-Date).Year
if ($Mode -eq "weekly") { python scripts/run_pipeline.py harvest --from ($year - 1) --to $year --refresh }
else { python scripts/run_pipeline.py harvest --from 1900 --to $year }
python scripts/run_pipeline.py enrich
python scripts/run_pipeline.py link
python scripts/run_pipeline.py score
python scripts/run_pipeline.py export --size 200
python scripts/run_pipeline.py status
