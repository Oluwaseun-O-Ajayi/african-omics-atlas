# Private storage for embargoed records

Embargoed deposits are sealed (encrypted) in the depositor's browser with the Atlas public key, so the public deposit issue shows only unreadable text. The `intake` workflow in the public repository opens the deposit with the private key, mints the AOA ID, publishes a stub (ID, registration date, embargo date) and stores the full record in a **private** repository. The `release-embargo` workflow publishes each full record on its date, or earlier when the depositor comments `release now` on their own deposit issue.

## Set up (once, about 15 minutes)

Program: a web browser for steps 1, 3 and 4; Terminal (macOS/Linux) or PowerShell (Windows) for step 2.

1. On GitHub, create a **private** repository named `aoa-private-intake` under `oluwaseun-o-ajayi`, with a README so it has a `main` branch. Copy this README into it. Check: `atlas.config.json` in the public repository has `"private_repo": "oluwaseun-o-ajayi/aoa-private-intake"`.
2. Make the sealing keys (from the public repository folder):
   ```
   mkdir -p ~/aoa-keys
   python scripts/make_deposit_keys.py ~/aoa-keys
   ```
   Check: the command prints a long public key and `~/aoa-keys/aoa-deposit-private.pem` exists. Paste the public key into `atlas.config.json` as `"deposit_public_key"`, then commit and push.
3. In the **public** repository: Settings > Secrets and variables > Actions > New repository secret.
   - `AOA_DEPOSIT_PRIVATE_KEY`: the full text of `aoa-deposit-private.pem`, including the BEGIN and END lines.
   - `AOA_PRIVATE_TOKEN`: a fine-grained personal access token (GitHub > Settings > Developer settings > Fine-grained tokens) limited to the repository `aoa-private-intake`, with **Contents: Read and write**. Set an expiry reminder in your calendar and renew it before it lapses.
4. Test: on the website, make a deposit with an embargo date and press **Submit privately**. Check: the issue shows only `aoa-deposit-encrypted/1` text, the reply gives an AOA ID, the public record page says "Embargoed record", and `aoa-private-intake/embargoed/` holds the full record. Comment `release now` on the issue and check the full record appears publicly; then withdraw the test record (`python scripts/records.py withdraw <ID> --reason registration_abandoned`).

Keep the private key file somewhere safe and personal. If it is ever exposed, run step 2 again with a new folder, replace the secret and the public key, and delete the old file.
