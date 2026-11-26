"""Find deposit and facility issues that were never answered, and run their intake again.

GitHub keeps at most one queued run per concurrency group; when a third run arrives while one is
running and one is waiting, the waiting run is cancelled. An issue whose run was cancelled stays open
with no reply. This script finds such issues (no reply from the intake after the issue was opened or
last edited, and more than 20 minutes old) and starts their intake again. Run hourly by the `requeue`
workflow, or by hand (Terminal, repository folder, with GH_TOKEN set):

    python scripts/requeue.py --repo owner/name
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

BOTS = {"github-actions", "github-actions[bot]"}
WORKFLOWS = {"deposit": "intake.yml", "facility": "facility-intake.yml"}
QUERY = """query($owner:String!,$name:String!,$label:String!){repository(owner:$owner,name:$name){
issues(states:OPEN,labels:[$label],first:100){nodes{number createdAt lastEditedAt
comments(last:30){nodes{author{login} createdAt}}}}}}"""


def ts(s: str | None) -> dt.datetime | None:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def needs_run(issue: dict, now: dt.datetime, grace_minutes: int = 20) -> bool:
    """True when the intake has not replied since the issue was opened or last edited."""
    changed = max(t for t in (ts(issue.get("createdAt")), ts(issue.get("lastEditedAt"))) if t)
    if now - changed < dt.timedelta(minutes=grace_minutes):
        return False
    replies = [ts(c["createdAt"]) for c in (issue.get("comments") or {}).get("nodes", [])
               if (c.get("author") or {}).get("login") in BOTS]
    return not any(r >= changed for r in replies)


def graphql(query: str, variables: dict, token: str) -> dict:
    req = urllib.request.Request("https://api.github.com/graphql", method="POST",
                                 data=json.dumps({"query": query, "variables": variables}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not (a.repo and token):
        print("Needs --repo and GH_TOKEN.")
        return 2
    owner, name = a.repo.split("/", 1)
    now = dt.datetime.now(dt.timezone.utc)
    for label, wf in WORKFLOWS.items():
        data = graphql(QUERY, {"owner": owner, "name": name, "label": label}, token)
        for issue in data["data"]["repository"]["issues"]["nodes"]:
            if needs_run(issue, now):
                print(f"Issue #{issue['number']} ({label}): no reply yet; running {wf} again.")
                if not a.dry_run:
                    subprocess.run(["gh", "workflow", "run", wf, "--repo", a.repo, "-f", f"issue={issue['number']}"], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
