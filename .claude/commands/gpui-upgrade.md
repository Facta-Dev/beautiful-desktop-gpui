---
name: gpui-upgrade
description: "Delegate to the gpui-upgrade skill — run the GPUI version upgrade and compatibility gate: pin the exact gpui version, check the breaking-change surface against the current code, and rebuild every OS target before the bump is allowed to land."
division: core
---

# /gpui-upgrade

## Delegate

Delegate to the **gpui-upgrade** skill. Activate when the pinned `gpui`
version has to move: an upstream release is available, a security advisory
lands, or a feature needs an API the current pin does not have.

The gate is the whole point. GPUI is pre-1.0 and its API churns between
releases, so a version bump is never a one-line `Cargo.toml` change: the
breaking-change surface is checked against the current code, the bump gets
its own ADR, and all three OS targets are rebuilt before it lands.
