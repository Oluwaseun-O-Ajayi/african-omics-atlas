# Nightly run on Windows, started by Task Scheduler after the OpenAlex daily budget resets.
# Every night: searches the current year again for newly published studies, enriches new candidates from
# full text, links datasets to articles and scores candidates, then continues any unfinished older searches.
# On Sundays it also runs the weekly checks: retractions, funders from publisher metadata, and ROR.
# It does not index records: run "auto" yourself, so new records are checked before they are pushed.
# Log: candidates\logs\nightly-YYYY-MM-DD.log
Set-Location (Join-Path $PSScriptRoot "..")
New-Item -ItemType Directory -Force candidates\logs | Out-Null
$log = "candidates\logs\nightly-" + (Get-Date -Format "yyyy-MM-dd") + ".log"
# Only one run at a time: two runs at once fight over the cache and the database. If another run is still
# going (for example one started by hand), this one notes it in the log and stops.
$mutex = New-Object System.Threading.Mutex($false, "Global\AOA-nightly")
$got = $false
try { $got = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $got = $true }
if (-not $got) {
    Add-Content $log ("`n=== " + (Get-Date -Format "HH:mm:ss") + " another run is still in progress; this one stops.")
    exit 0
}
$py = ".\.venv\Scripts\python.exe"
$env:PYTHONUNBUFFERED = "1"   # progress lines reach the log as they happen, not in batches
$year = (Get-Date).Year

function Step([string]$label, [string[]]$arguments) {
    Add-Content $log ("`n=== " + (Get-Date -Format "HH:mm:ss") + " " + $label)
    # One write per line, so the log can be read (Get-Content -Tail) while a step runs.
    & $py scripts/run_pipeline.py @arguments 2>&1 | ForEach-Object { Add-Content $log "$_" }
    Add-Content $log ("=== exit code " + $LASTEXITCODE)
}

# Order matters: the short steps that matter every night run first, and the long catch-up of older years
# runs last. If the run is cut short (time limit, shutdown), only the catch-up stops, and it resumes the
# next night from where it stopped.
Step "harvest: current year, searched again" @("harvest", "--from", "$year", "--to", "$year", "--refresh", "--cache-days", "0.5")
Step "enrich" @("enrich")
Step "link" @("link", "--max", "2000")
Step "score" @("score")
if ((Get-Date).DayOfWeek -eq "Sunday") {
    Step "retractions" @("retractions")
    Step "funders" @("funders")
    Step "ror" @("ror", "--max", "600")
}
Step "status" @("status")
Step "harvest: unfinished older searches" @("harvest", "--from", "1900", "--to", "$year")
Step "enrich (catch-up results)" @("enrich")
Step "score (catch-up results)" @("score")
Add-Content $log ("`n=== finished " + (Get-Date -Format "HH:mm:ss"))
$mutex.ReleaseMutex()
