//! Failing fixture: the downloaded artifact is applied without an Ed25519
//! signature check, a SHA-256 digest check, or a version comparison.
//! PLAYBOOK_DESKTOP_GPUI.md §16.2, Appendix E and §21.

use std::fs;

pub fn apply_update(artifact: &str) -> std::io::Result<()> {
    let staging = format!("{}.new", artifact);
    fs::copy(artifact, &staging)?;
    fs::rename(&staging, artifact)?;
    Ok(())
}
