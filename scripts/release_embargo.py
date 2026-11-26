#!/usr/bin/env python3
"""Publish embargoed records whose embargo has ended (or one record on request).

Runs daily in the private intake repository (private-intake/release.yml). For each record in the
private folder whose embargo date has passed, it replaces the public stub with the full record.

    python scripts/release_embargo.py --private-dir ../aoa-private/embargoed            # due records
    python scripts/release_embargo.py --private-dir ../aoa-private/embargoed --now AOA000123
"""
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib as lib  # noqa: E402


def release(private_dir: Path, now_ids: set[str], today: dt.date) -> list[str]:
    done = []
    for p in sorted(private_dir.glob("AOA*.yaml")):
        rec = lib.load_record(p)
        emb = rec.get("embargo_private") or {}
        due = emb and dt.date.fromisoformat(emb["until"]) <= today
        if not (due or rec["id"] in now_ids):
            continue
        public = {k: v for k, v in rec.items() if k != "embargo_private"}
        public["provenance"]["note"] = (public["provenance"].get("note", "") +
                                        f" Embargo released on {today.isoformat()}.").strip()
        target = lib.STUDIES_DIR / f"{rec['id']}.yaml"
        if not target.exists() or not lib.load_record(target).get("embargo"):
            print(f"{rec['id']}: no public stub found; skipped")
            continue
        lib.dump_record(public, target)
        v = subprocess.run([sys.executable, str(lib.ROOT / "scripts/validate.py"), str(target)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if v.returncode != 0:
            print(v.stdout)
            raise SystemExit(f"{rec['id']}: released record failed validation; nothing else changed")
        p.rename(p.with_suffix(".released"))
        done.append(rec["id"])
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--private-dir", required=True)
    ap.add_argument("--now", nargs="*", default=[], help="release these IDs immediately")
    a = ap.parse_args(argv)
    done = release(Path(a.private_dir), set(a.now), dt.date.today())
    print(f"Released: {', '.join(done) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
