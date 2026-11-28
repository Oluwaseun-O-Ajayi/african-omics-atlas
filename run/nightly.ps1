# Nightly run on Windows, started by Task Scheduler after the OpenAlex daily budget resets.
# Continues any unfinished harvest searches, links datasets to articles, and scores candidates.
# It does not index records: run "auto" yourself, so new records are checked before they are pushed.
# Log: candidates\logs\nightly-YYYY-MM-DD.log
Set-Location (Join-Path $PSScriptRoot "..")
New-Item -ItemType Directory -Force candidates\logs | Out-Null
Start-Transcript -Path ("candidates\logs\nightly-" + (Get-Date -Format "yyyy-MM-dd") + ".log") -Append | Out-Null
$py = ".\.venv\Scripts\python.exe"
$year = (Get-Date).Year
& $py scripts/run_pipeline.py harvest --from 1900 --to $year
& $py scripts/run_pipeline.py link --max 2000
& $py scripts/run_pipeline.py score
& $py scripts/run_pipeline.py status
Stop-Transcript | Out-Null
