# Packaging, signing and signed self-updates

Digest of `PLAYBOOK_DESKTOP_GPUI.md` §14–§16 and Appendix E. This is the
part of the GPUI contract a user meets on the day the app installs itself or
updates itself — and the part that decides whether a compromised mirror can
push a modified binary to every desktop.

## Per-OS packaging and signing (§16.1)

| OS | Artifacts | Signing and verification | Fleet delivery |
|---|---|---|---|
| **Windows** | `.msi` (WiX), signed `.zip`, optional Winget / Scoop / Chocolatey manifests | Authenticode on `.exe`, `.dll` and `.msi`, with an enterprise or cloud HSM key and an RFC 3161 timestamp; verify the signature in CI | Enterprise MSI through Intune / GPO / SCCM; per-user updates through the signed manifest and a staged binary swap |
| **macOS** | `.app`, `.dmg`, `.pkg`, signed `.zip`, optional Homebrew cask | Apple Developer ID, hardened runtime with a minimal entitlement set, notarization through the notary service, and stapling of the ticket onto the `.dmg` / `.pkg` | MDM `.pkg` deployment, or the signed manifest and an atomic `.app` update with rollback |
| **Linux** | `.deb`, `.rpm`, `.AppImage`, `.flatpak`, `.tar.gz` | GPG for packages and repositories, `cosign` or `minisign` for release bundles and checksums, SBOMs per artifact | `apt` / `dnf` repositories, Flatpak remotes, or the signed manifest and an atomic binary replacement |

Signing happens in CI, not on a laptop, and CI **verifies** the signature
after signing. A signing step that nobody checks is a signing step that
quietly stopped working.

## The six-step update protocol (§16.2, Appendix E)

The updater is a service, not a script. It follows exactly this sequence:

1. **Fetch** the manifest from the configured channel URL or the enterprise
   `update_mirror_url`.
2. **Validate** the manifest against `update-manifest.schema.json`: version,
   channel, `min_supported_version`, rollout cohort, per-target artifact URL,
   SHA-256 digest, size and signature.
3. **Verify the Ed25519 signature** over the canonical manifest payload
   using a public key pinned into the binary. A key fetched from the same
   server as the manifest verifies nothing.
4. **Compare the version** against the current version and
   `min_supported_version`. **Reject downgrades** unless an explicit
   administrative rollback operation is invoked. A downgrade is how a
   previously-fixed vulnerability comes back.
5. **Download and verify** the artifact into a temporary staging directory,
   then check its **SHA-256 digest** and byte size before applying it. The
   digest comes from the *signed* manifest, so it is trustworthy only
   because of step 3.
6. **Keep a rollback path.** Retain the previous binary or version so
   `rollback` can restore it when the post-update health check fails.

Steps 3, 4 and 5 are the ones the lint rule `unsigned-update-manifest`
enforces: an artifact applied without a signature check, a digest check and
a version comparison is a finding.

On Windows the swap cannot happen in place — the running `.exe` is locked.
The staged binary is swapped on the next launch or by an out-of-process
updater (§12.3).

## Managed policy precedence (§14.1, Appendix D)

The effective configuration is computed by one resolver, with one order:

1. **Managed enterprise policy** (OS policy file, registry, MDM profile) —
   highest precedence, and it **locks** the keys it governs.
2. **CLI or environment override**, where policy permits it.
3. **User configuration** in the user config directory.
4. **Built-in safe defaults** — lowest precedence.

A locked setting is displayed as "Managed by your organization", the
conflicting user edit is disabled rather than silently lost, and the active
source is shown in Settings and in `doctor`.

The policy key catalog (§14.2) covers the API host allowlist, the OIDC
issuer and client id, `realtime_mode`, the update channel and pinning, the
kill switch and disabled features, telemetry level, hardware acceleration,
data retention, session idle lock and the support contact.

## Observability and GPU safe mode (§15)

- **Tracing.** `tracing` spans carry `correlation_id` across UI actions,
  SDK requests, realtime events and storage operations, so one user action
  can be followed end to end.
- **Logs.** Rotating files under the platform log directory, with file-count
  and size caps so a long-running app cannot fill the user's disk.
- **Telemetry.** Opt-in, governed by `telemetry_level`. Never raw prompts,
  document bodies, tokens or sensitive paths.
- **GPU safe mode.**
  1. A **startup sentinel** (an atomic write) plus a **crash counter**:
     if the app crashes during startup, or the renderer or the process
     fails repeatedly in a short window, the next launch switches to
     software or compatibility mode and shows a banner offering to
     re-test GPU acceleration.
  2. **Explicit flags** — `--disable-gpu`, `--software-rendering` and
     `--safe-mode` — plus a Settings and policy toggle, so IT support can
     diagnose a graphics problem immediately instead of shipping a
     workaround script.
  3. **A controlled panic hook** that logs panic metadata without leaking
     secrets, writes a diagnostic crash record, and exits cleanly instead
     of hanging or leaving a half-written state file behind.

## Rules this digest feeds

| Rule | Sections | What it fires on |
|---|---|---|
| `unsigned-update-manifest` | §16.2, Appendix E | An update applied without an Ed25519 signature check, a SHA-256 digest check and a version comparison |
| `unsafe-gpu-resource-leak` | §13.2, §15.2 | A GPU handle allocated with no explicit drop path |
