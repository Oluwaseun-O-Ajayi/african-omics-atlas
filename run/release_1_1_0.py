"""Prepare release 1.1.0 of the African Omics Atlas (launch release).

Sets the version and release date in CITATION.cff, moves the Unreleased changes in CHANGELOG.md under
1.1.0, and brings the plain-text citation in atlas.config.json into the same form as the site.
The concept DOI 10.5281/zenodo.25362048 stays: it always resolves to the newest version, so every
citation that uses it now points to 1.1.0 once Zenodo archives the GitHub release.

Run:  python run/release_1_1_0.py
Then commit, push, and publish the GitHub release v1.1.0.
"""
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.1.0"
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
        "- Launch release: 553 studies from 37 African countries, 548 verified field by field against the relevant article sections.\n"
        "- Verification batches 10 to 22 completed; AOA000483 records its sampling site (Victoria, Seychelles).\n"
        "- Withdrawn after re-reading the articles: AOA000476 (retracted by the journal), and AOA000073, AOA000094, AOA000179, AOA000185, AOA000192, AOA000226, AOA000305, AOA000485, AOA000491 and AOA000524 as out of scope under the curation guide.\n"
        "- Catalog filter \"How it entered the Atlas\" lists only routes of entry; record pages say \"Not yet reviewed\" or \"Not stated in the article\" consistently.\n"
        "- Critique, translation and governance guides updated in English and French.\n"
    )
    c = c.replace("## Unreleased\n", notes, 1)
    ch.write_text(c, encoding="utf-8")

cfg_path = ROOT / "atlas.config.json"
cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
cfg["citation"] = f"Ajayi, O. O. ({TODAY[:4]}). African Omics Atlas (Version {VERSION}) [Data set]. https://doi.org/{DOI}"
cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

print(f"CITATION.cff: version {VERSION}, released {TODAY}. CHANGELOG.md: section {VERSION} added. atlas.config.json: citation updated.")
