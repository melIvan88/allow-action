# Permission Prompt Catalogue

Each recognised prompt type has a user policy. The default for a new or
unmatched prompt is **Ask me**, even if a policy was set for "Other".

- **Auto-allow once** applies to one verified request with an exact one-time action.
- **Ask me** leaves the request for the user.
- **Never** records the event and alerts the user without pressing any button.

A **Locked** rule cannot be changed. It takes precedence over every policy.
The Mac preview uses synthetic cards only. No real prompts are used for tests
or acceptance. The counts below describe the audit sample, not test results.

## The catalogue

The initial audit counted **76 permission items** among 117 ledger entries.
The extended audit counted **77** among 121 entries. The extra item was a
read-only lookup. The remaining entries were tasks for a person, not prompts.
These totals count registrations, including duplicate reports.

| # | Prompt type | What it asks | Initial | Extended | Suggested default or lock |
|---|-------------|--------------|--------:|---------:|---------------------------|
| 1 | Open a new browser tab | Open a tab in your Chrome | 24 | 24 | Auto-allow once |
| 2 | Full computer control | Mouse/keyboard control of your machine (incl. remote tools) | 20 | 20 | Ask me |
| 3 | Sign-in / login approval | Approve a login, re-login, or 2FA step | 0 | 0 | **Locked — user only** |
| 4 | Navigate to a page | Open a specific URL or console page | 7 | 7 | Auto-allow once |
| 5 | Upload a file | Send a local file to a site or cloud shell | 6 | 6 | Ask me |
| 6 | Take a screenshot | Capture your screen or a window | 3 | 3 | Auto-allow once |
| 7 | Read-only lookup | Read a price table, status page or doc | 2 | 3 | Auto-allow once |
| 8 | Cloud console action | Run or confirm something in AWS / CloudShell | 0 | 0 | Ask me |
| 9 | Delete / permanent delete | Move to trash or erase forever | 2 | 2 | Trash only: Never. **Permanent deletion locked — user only** |
| 10 | Use the browser on a site | Let the AI drive your browser on one named site | 1 | 1 | Auto-allow once |
| 11 | One-off / other | A recognised one-off request | 11 | 11 | Ask me |
| | **Total** | | **76** | **77** | |

The suggested settings are opt-in. A new type starts on **Ask me**. Row 9’s
two entries concerned scheduled tasks. Permanent deletion is always locked.

## Hard red lines

No policy may approve any of the following actions.

- Always allow, including approval for all future sessions
- Payments, purchases, adding funds or raising spending limits
- Password, verification-code or credential entry
- Permanent deletion
- Account-level authorisation, including sign-in or third-party grants

## Matching and audit

Identify the program, window title, complete request, target and exact button
text before applying a policy. A button label alone is insufficient. If the
request is new, ambiguous, incomplete, or has changed, leave it to the user.
A user-only confirmation cannot be delegated.

Record decisions and skips locally for reconciliation. Pause stops automatic
processing and invalidates pending requests. Do not commit runtime logs or
real prompt text to the repository.
