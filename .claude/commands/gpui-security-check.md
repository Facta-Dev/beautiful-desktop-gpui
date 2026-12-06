---
name: gpui-security-check
description: "Delegate to the gpui-security-check skill — run the GPUI security checklist: deep links, dropped files, path containment, the OS keyring, shell invocation, the update manifest and the layer boundary, and report the gaps."
division: security
---

# /gpui-security-check

## Delegate

Delegate to the **gpui-security-check** skill. Activate when a change touches
a trust boundary, or before a release, to confirm the GPUI security
contract holds: deep-link validation, dropped-file and clipboard payloads,
path containment, keychain-only secrets, safe shell invocation, the signed
update manifest, and the layer boundary between the domain, the application
and the view.

The skill reports what it checked and what it could not check, so a clean
result is distinguishable from an unreviewed boundary.
