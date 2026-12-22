# Allow Action for Claude Desktop

This engineering preview tests a narrow customer choice. A customer can delegate one repeated request in a dedicated Claude window, leave each request for review, or forbid delegation. It starts paused. The only live candidate is a standalone request to open a new Chrome tab with no destination shown. The pilot does not grant general computer control.

**Validation status.** The local policy, queue example and simulated accessibility trees run under Python. No real Claude dialog has been verified on a Mac. Claude may render the prompt as web content or use a different signature, sheet hierarchy or wording. In any of those cases the pilot will leave the prompt alone. Treat the Mac component as experimental until the owner observes a successful controlled trial.

## Customer choices

| Choice for a new tab | What the helper does |
| --- | --- |
| Ask me (default) | Leaves the prompt to the customer. |
| Unattended | Checks the session and exact request twice, then submits one press on the matched Allow once button. |
| Never | Never submits a press. This setting does not change Claude's own permissions. |
| Pause or close | Stops new decisions. A press already delivered to the OS cannot be undone. |

The default trial expires after 15 minutes or ten presses. Customers may explicitly select continuous operation until they pause or close the pilot. This removes both trial caps for the bound window only. A detected change of the bound window or its title stops the session. Switching to another application suspends decisions while Claude is in the background. Changing a setting stops the session. No policy survives a restart. A new approval requires the original bound window to be seen without a sheet between prompts.

## Try the offline example

Use Python 3.10 or later in this directory. The following commands do not start Claude, install dependencies or change permissions.

```sh
python3 allow_action.py --demo
python3 -m unittest -v
```

For the graphical preview, use a Python installation with Tk and run `python3 allow_action.py`. Changing the new-tab policy updates the sample outcomes. The financial examples are inert text. The local example sorts a pair of sample words. All preview results are simulated except that local operation.

## Boundaries

- Exclude all banking and money-related work, including reading prices, balances, statements and invoices. Use a dedicated, reviewed, non-financial task with a distinct, non-sensitive window title. The title filter is only an additional precaution. **It cannot establish the subject of the conversation or the destination of a future tab.** If financial information or credentials could appear, leave the pilot paused.
- Only the exact standalone English template in `policy.py` can qualify. Destination URLs, page-reading requests, bundled text, additional buttons, session-wide approvals and changed dialog trees do not qualify.
- Never delegate login, account grants, password entry, system changes, control of a device, screenshots, uploads, sending, sharing, cloud actions, purchases or deletion. Unknown prompts stay pending. No fallback uses screen coordinates, OCR, keyboard shortcuts or a web page.
- A blocked modal can stop the Claude window. The example illustrates how a separate task could continue. This release has no live job scheduler and cannot make a blocked Claude conversation proceed.
- The pilot has no network client. Claude and Chrome may have their own network activity or usage charges. This helper cannot meter or prevent provider charges.

## Controlled Mac trial

1. The machine owner first reviews the code and tests. Use an isolated, non-financial test environment, with no real customer data or authenticated banking sessions. Keep browser extensions and startup pages in mind when opening a tab.
2. The controller needs Python with Tk and the macOS PyObjC packages for Cocoa and ApplicationServices. The Mac adapter expects the signed app at `/Applications/Claude.app`. Accessibility is a powerful system permission. Only the owner may decide whether to authorize a dedicated runtime on the target Mac. The helper does not request or change the grant. Do not authorize a shared interpreter just to try this preview.
3. Start the graphical preview. Test Ask me and Never first. Confirm the preview result changes without pressing anything in Claude.
4. For the live trial the owner must choose Unattended, enter the exact dedicated window title, confirm the isolation check and select Start Mac pilot. Keep continuous operation off for the first trial. Bring the empty, reviewed Claude window to the foreground within six seconds. Binding requires a clear window before the first request.
5. Observe a harmless new-tab request. Verify a single matching press and the expected outcome in Chrome. Pause immediately. Check the local log against the observed result. No matching sheet means the trial remains unverified. Never modify protections to make the test pass.
6. Test a paused synthetic request, repeated inspection of one sheet, a mismatched title and a mock financial case. Never use a real account or a real payment as a negative test. Stop the trial after any unexpected action.

The private local log lives at `~/.allow-action-pilot/events.jsonl`. It includes a random device identifier, session, UTC time and decision. Only accepted templates can add the dedicated window title, prompt and button names. Unknown content and screenshots are excluded. A submitted press records the OS return status, not business success. Reconcile actual outcomes separately. Keep these logs out of the repository.

## Next review

The Mac reviewer should verify the application identity, actual modal hierarchy, one-action scope and pause behavior. A second reviewer should supply sanitized negative fixtures and independently check the event log. Further categories require their own structured checks, explicit customer choices and real-device acceptance. No client rollout is approved by the offline test result.
