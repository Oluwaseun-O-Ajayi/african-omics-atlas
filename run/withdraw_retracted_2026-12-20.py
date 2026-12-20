"""AOA000476 is withdrawn as retracted.

Proteome Science has retracted the article (10.1186/s12953-017-0113-5); the publisher page now titles it
"RETRACTED ARTICLE". The record was already left out of the counts by its "retracted" tag. Withdrawal makes
it a tombstone: the ID keeps resolving and is never reused.

Run:  python run/withdraw_retracted_2026-12-20.py           (lists what would change)
      python run/withdraw_retracted_2026-12-20.py --apply
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

RID = "AOA000476"
NOTE = ("Retracted by Proteome Science; the publisher page for 10.1186/s12953-017-0113-5 titles it "
        "RETRACTED ARTICLE.")
rec = lib.load_record(lib.STUDIES_DIR / f"{RID}.yaml")
if rec.get("status") == "withdrawn":
    print(f"{RID}: already withdrawn")
elif "--apply" in sys.argv:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "records.py"), "withdraw", RID,
                    "--reason", "retracted", "--note", NOTE], check=True)
else:
    print(f"{RID}: withdraw (retracted) - {NOTE}\n\nDry run. Add --apply to make this change.")
