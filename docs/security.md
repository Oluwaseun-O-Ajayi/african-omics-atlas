# Security: keeping the Atlas safe from theft, hacking and damage

## What is open on purpose

The records and code are openly licensed, so anyone may copy and reuse them with credit. That is how the Atlas earns trust and citations. What cannot be taken: the name, the `AOA` identifier prefix, the founder credit (`NOTICE`), the domain, and the history in git, which shows when and by whom everything was created. A copy is a copy; it cannot issue AOA identifiers or replace the original record pages.

## What protects the Atlas

| Threat | Protection |
|---|---|
| Someone breaks into the website | There is no server, database or login to break into; the site is plain files on GitHub Pages. |
| Someone takes over your GitHub account | Two-factor authentication with a passkey or authenticator app, recovery codes stored offline (see checklist). |
| A bad change is pushed | Every change runs validation and tests; failing changes are not published. Branch protection blocks force-pushes and deletion of `main`. |
| Records are deleted or corrupted | Full history in git; mirror on a second forge; weekly local bundle; quarterly Zenodo releases; Software Heritage archive. Any version can be restored. |
| A malicious deposit (script or spreadsheet formula in a field) | All deposit text is escaped on every page; CSV exports neutralise formulas; JSON-LD is escaped. |
| Spam or bulk fake deposits | ORCID checksum and name check, DOI title match, 10 deposits a day per ORCID iD or GitHub account; withdrawals are public tombstones. |
| Embargoed work leaks | Deposits are encrypted in the browser; the key exists only as a GitHub secret; full records live in a private repository. |
| A tool the workflows use is compromised | Workflows request only the permissions they need; Dependabot proposes updates to actions and packages each week for you to approve. |
| A token expires or leaks | Tokens are limited to one repository; the weekly health check reports a broken token; replace it in Settings > Secrets. |

## GitHub account: beyond two-factor sign-in

Two-factor sign-in is the most important step. These add to it (github.com > Settings):

- **Passkeys** (Password and authentication): add a passkey on your phone or laptop. It cannot be phished like a code.
- **Recovery codes**: download them again if you have not, and keep them offline. They are the only way back in if you lose your phone.
- **A second two-factor method** (for example an authenticator app and a passkey), so one lost device does not lock you out.
- **Sessions** (Sessions): sign out of devices you do not recognise; review once a year.
- **Applications and tokens** (Applications; Developer settings > Personal access tokens): remove anything you no longer use; give every token an expiry and access to one repository only.
- **Repository security** (repository Settings > Code security): turn on Dependabot alerts now; turn on secret scanning and push protection on launch day, when they become free for the public repository, so a password or key pasted by mistake is blocked.
- **Email**: use a personal address with its own two-factor sign-in; whoever controls that email can reset the GitHub password.

## Checklist for the maintainer (once, then yearly)

Program: a web browser, on github.com.

1. **Account security** (Settings > Password and authentication): turn on two-factor authentication; add a passkey; download the recovery codes and keep them offline (password manager or printed in a safe place).
2. **Branch protection, on launch day** (rulesets work on private repositories only with a paid plan; on a free account set this once the repository is public. Repository Settings > Rules > Rulesets > New branch ruleset): target `main`; turn on "Restrict deletions" and "Block force pushes". Do not require pull requests, because the automatic workflows commit directly. Check: the ruleset shows as Active.
3. **Actions permissions** (Settings > Actions > General): "Workflow permissions: Read repository contents" as default (each workflow asks for what it needs); allow GitHub Actions to create pull requests: off.
4. **Notifications**: watch the repository (All activity) so health-check issues and deposits reach your personal email.
5. **Secrets**: note the expiry dates of `AOA_PRIVATE_TOKEN` and, if used, `AOA_METRICS_TOKEN` in your calendar; review the secrets list once a year.
6. **Backups**: run `bash run/backup.sh` monthly and copy the newest file to an external drive.
