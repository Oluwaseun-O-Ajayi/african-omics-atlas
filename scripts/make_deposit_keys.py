"""Create the key pair that seals embargoed deposits.

The website encrypts an embargoed deposit with the PUBLIC key before it leaves the depositor's
browser, so the public GitHub issue shows only unreadable text. The intake workflow opens it with the
PRIVATE key, stored only as a GitHub secret.

Program: Terminal (macOS/Linux) or PowerShell (Windows), from the repository folder.
    python scripts/make_deposit_keys.py ~/aoa-keys
Then:
  1. GitHub > the Atlas repository > Settings > Secrets and variables > Actions > New repository secret:
     name AOA_DEPOSIT_PRIVATE_KEY, value: the whole content of ~/aoa-keys/aoa-deposit-private.pem
  2. Put the printed public key in atlas.config.json as "deposit_public_key", commit and push.
  3. Keep the .pem file in a safe personal place (password manager or encrypted drive). Never commit it.
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def main(argv: list[str]) -> int:
    out = Path(argv[0] if argv else ".").expanduser()
    out.mkdir(parents=True, exist_ok=True)
    pem_path = out / "aoa-deposit-private.pem"
    if pem_path.exists():
        print(f"{pem_path} already exists; not overwriting. Delete it first if you mean to replace the key.")
        return 1
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    pem_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    pem_path.chmod(0o600)
    spki = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    print(f"Private key written to {pem_path} (add it as the secret AOA_DEPOSIT_PRIVATE_KEY).")
    print("Public key for atlas.config.json, \"deposit_public_key\":")
    print(base64.b64encode(spki).decode())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
