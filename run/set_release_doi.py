"""Record the Zenodo DOI of the Atlas once the first release is archived.

Give the concept DOI (Zenodo: "Cite all versions"). This writes it into CITATION.cff and atlas.config.json
sets date-released to today, and changes the About page from "releases will be archived" to "releases are archived", in English and French.
Run:  python run/set_release_doi.py 10.5281/zenodo.1234567
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2 or not re.fullmatch(r"10\.5281/zenodo\.\d+", sys.argv[1].strip()):
    sys.exit("Give the Zenodo concept DOI, for example: python run/set_release_doi.py 10.5281/zenodo.1234567")
doi = sys.argv[1].strip()

cff = ROOT / "CITATION.cff"
t = re.sub(r'^doi:.*\n', "", cff.read_text(encoding="utf-8"), flags=re.M)
t = re.sub(r"^version:", f'doi: "{doi}"\nversion:', t, count=1, flags=re.M)
t = t.replace('message: "If you use the African Omics Atlas, please cite it as below, with the date you accessed it."',
              'message: "If you use the African Omics Atlas, please cite the release you used."')
t = re.sub(r"^date-released:.*$", f'date-released: "{__import__("datetime").date.today().isoformat()}"', t, count=1, flags=re.M)
cff.write_text(t, encoding="utf-8")

cfg_path = ROOT / "atlas.config.json"
cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
cfg["zenodo_record"] = doi.rsplit(".", 1)[1]
cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

PAIRS = [
    ("The source code and its history are preserved by Software Heritage, releases will be archived with a DOI, and the Atlas can be migrated to an African host without changing any identifier.",
     "Every release is archived with a DOI, the source code and its history are preserved by Software Heritage, and the Atlas can be migrated to an African host without changing any identifier.",
     "Chaque version est archivée avec un DOI, le code source et son historique sont conservés par Software Heritage, et l'Atlas peut être transféré chez un hébergeur africain sans changer aucun identifiant."),
    ("All records are open under the Creative Commons Attribution 4.0 licence; the code is under the Apache License 2.0. Releases will be versioned and archived with a DOI; until the first release, cite the Atlas with the date you accessed it.",
     "All records are open under the Creative Commons Attribution 4.0 licence; the code is under the Apache License 2.0. Releases are versioned, and each release is archived with a DOI.",
     "Toutes les fiches sont ouvertes sous licence Creative Commons Attribution 4.0 ; le code est sous licence Apache 2.0. Les versions sont numérotées, et chaque version est archivée avec un DOI."),
]
about = ROOT / "site" / "about.html"
a = about.read_text(encoding="utf-8")
fr_path = ROOT / "site" / "i18n" / "fr.json"
fr = json.loads(fr_path.read_text(encoding="utf-8"))
for old, new, new_fr in PAIRS:
    a = a.replace(old, new)
    fr.pop(old, None)
    fr[new] = new_fr
about.write_text(a, encoding="utf-8")
fr_path.write_text(json.dumps(fr, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"DOI {doi} recorded in CITATION.cff and atlas.config.json (record {cfg['zenodo_record']}); About page updated.")
