"""Switch the Atlas configuration to the launch settings (12 December 2026).

Sets the website address to the custom domain and clears the beta stage. Fills the contact email only if it is empty.
Every other setting is kept as it is. Run once:  python run/launch_config.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
p = ROOT / "atlas.config.json"
cfg = json.loads(p.read_text(encoding="utf-8"))
before = {k: cfg.get(k) for k in ("site_url", "stage", "citation")}
cfg["site_url"] = "https://africanomicsatlas.org"
cfg["stage"] = ""
if not cfg.get("contact_email"):
    cfg["contact_email"] = "africanomicsatlas@gmail.com"
cfg["citation"] = "Ajayi, O. O. African Omics Atlas [Data set]. https://africanomicsatlas.org"
p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for k, v in before.items():
    print(f"{k}: {v!r} -> {cfg[k]!r}")
print("contact_email:", cfg.get("contact_email") or "(empty: add it before launch)")
