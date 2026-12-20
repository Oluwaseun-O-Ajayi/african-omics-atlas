"""Shared test helpers.

Tests run against a fixed copy of the six seed records, never the live catalog, so they give the
same result however many studies the Atlas holds and never touch the real records or ledger.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_IDS = {f"AOA{i:06d}" for i in range(1, 7)}
SKIP_CANDIDATES = shutil.ignore_patterns("*.sqlite", "*.sqlite-*", "sheets", ".cache", "verify", "curation")


def copy_seed_repo(tmp_path: Path, parts=("data", "schema", "candidates")) -> Path:
    """Copy repository folders into tmp_path, keeping only the seed studies and their ledger lines."""
    for d in parts:
        if d == "data":
            shutil.copytree(ROOT / "data", tmp_path / "data",
                            ignore=lambda folder, names: [n for n in names if Path(folder).name == "studies"
                                                          and n.endswith(".yaml") and n[:-5] not in SEED_IDS])
            ledger = (ROOT / "data" / "ids.csv").read_text(encoding="utf-8").splitlines()
            keep = [ledger[0]] + [line for line in ledger[1:] if line.split(",", 1)[0] in SEED_IDS]
            (tmp_path / "data" / "ids.csv").write_text("\n".join(keep) + "\n", encoding="utf-8")
        elif d == "candidates":
            shutil.copytree(ROOT / d, tmp_path / d, ignore=SKIP_CANDIDATES)
        else:
            shutil.copytree(ROOT / d, tmp_path / d)
    return tmp_path
