"""Prepare release 1.1.1 of the African Omics Atlas (dataset type on Zenodo, one record correction).

Sets the version and release date in CITATION.cff, moves the Unreleased changes in CHANGELOG.md under
1.1.1, and brings the plain-text citation in atlas.config.json into the same form as the site.
The concept DOI 10.5281/zenodo.25362048 stays: it always resolves to the newest version, so every
citation that uses it now points to 1.1.1 once Zenodo archives the GitHub release.

Run:  python run/release_1_1_1.py
Then commit, push, and publish the GitHub release v1.1.1.
"""
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.1.1"
TODAY = dt.date.today().isoformat()
DOI = "10.5281/zenodo.25362048"

cff = ROOT / "CITATION.cff"
t = cff.read_text(encoding="utf-8")
t = re.sub(r'^version:.*$', f'version: "{VERSION}"', t, count=1, flags=re.M)
t = re.sub(r'^date-released:.*$', f'date-released: "{TODAY}"', t, count=1, flags=re.M)
cff.write_text(t, encoding="utf-8")

ch = ROOT / "CHANGELOG.md"
c = ch.read_text(encoding="utf-8")
if f"## {VERSION}" not in c:
    notes = (
        f"## Unreleased\n\n"
        f"## {VERSION} ({TODAY})\n\n"
        "- Zenodo archives the Atlas as a dataset (.zenodo.json), in the African Omics Atlas community.\n"
        "- AOA000483 records its sampling site, Victoria, Seychelles, as the article states.\n"
        "- Tests skip the local working folders candidates/verify and candidates/curation.\n"
    )
    c = c.replace("## Unreleased\n", notes, 1)
    ch.write_text(c, encoding="utf-8")

cfg_path = ROOT / "atlas.config.json"
cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
cfg["citation"] = f"Ajayi, O. O. ({TODAY[:4]}). African Omics Atlas (Version {VERSION}) [Data set]. https://doi.org/{DOI}"
cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

print(f"CITATION.cff: version {VERSION}, released {TODAY}. CHANGELOG.md: section {VERSION} added. atlas.config.json: citation updated.")
