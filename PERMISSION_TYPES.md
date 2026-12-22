# Permission Prompt Catalogue

Allow Action does not decide for you. It collects **every type of permission
prompt** your AI tools can raise, and **you choose the policy for each type**:

- **Auto-allow once** — click the one-time approval for me
- **Ask me** — leave the prompt for me to click (default)
- **Never** — never auto-click; log it and alert me

Counts below come from a real operations ledger: 117 permission items logged
by one company running Claude, ChatGPT and Gemini seats daily.

## The catalogue

| # | Prompt type | What it asks | Seen | Suggested default |
|---|-------------|--------------|------|-------------------|
| 1 | Open a new browser tab | Open a tab in your Chrome | 23 | Auto-allow once |
| 2 | Full computer control | Mouse/keyboard control of your machine (incl. remote tools) | 20 | Ask me |
| 3 | Sign-in / login approval | Approve a login, re-login, or 2FA step | 15 | Ask me |
| 4 | Navigate to a page | Open a specific URL or console page | 7 | Auto-allow once |
| 5 | Upload a file | Send a local file to a site or cloud shell | 6 | Ask me |
| 6 | Take a screenshot | Capture your screen or a window | 5 | Auto-allow once |
| 7 | Read-only lookup | Read a price table, status page or doc | 4 | Auto-allow once |
| 8 | Cloud console action | Run or confirm something in AWS / CloudShell | 3 | Ask me |
| 9 | Delete / permanent delete | Move to trash or erase forever | 3 | **Never** |
| 10 | Use the browser on a site | Let the AI drive your browser on one named site | 1 | Auto-allow once |
| 11 | One-off / other | Anything that fits no type above | 30 | Ask me |

## Hard red lines (no policy can enable these)

Allow Action will never click, whatever the user selects:

- **Always allow / allow for all future sessions** — defeats the point of asking
- **Payments, purchases, adding funds, raising spend limits**
- **Password, verification-code or credential entry**
- **Permanent deletion confirmations**
- **Account-level authorisations** (new sign-ins, permission grants to third parties)

## Rules are matched, not guessed

A prompt is auto-clicked only when it matches a type the user enabled, by
program + window title + exact button text (e.g. "Allow once"). Anything
unmatched is treated as **Ask me**. Every click — and every skip — is written
to a log (time, machine, window, full prompt text, action taken) that can be
reconciled against a human-kept ledger, and a one-tap pause stops all
auto-clicking instantly.

## Status

Design catalogue v0.1, seeded from the live ledger above. The type list is
meant to grow: when a new prompt type appears, it enters the catalogue as
**Ask me** until the user chooses otherwise.
