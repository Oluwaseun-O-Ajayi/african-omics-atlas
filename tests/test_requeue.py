import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from requeue import needs_run  # noqa: E402

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)


def c(login, t):
    return {"author": {"login": login}, "createdAt": t}


def test_unanswered_issue_is_requeued_after_grace_period():
    assert needs_run({"createdAt": "2026-12-01T11:00:00Z", "comments": {"nodes": []}}, NOW)
    assert not needs_run({"createdAt": "2026-12-01T11:50:00Z", "comments": {"nodes": []}}, NOW)


def test_answered_issue_is_left_alone_until_edited():
    answered = {"createdAt": "2026-12-01T10:00:00Z", "comments": {"nodes": [c("github-actions", "2026-12-01T10:02:00Z")]}}
    assert not needs_run(answered, NOW)
    edited = dict(answered, lastEditedAt="2026-12-01T11:00:00Z")
    assert needs_run(edited, NOW)
    human = {"createdAt": "2026-12-01T10:00:00Z", "comments": {"nodes": [c("someone", "2026-12-01T10:30:00Z")]}}
    assert needs_run(human, NOW)
