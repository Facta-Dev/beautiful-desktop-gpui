//! Passing fixture: the manifest signature is verified with a pinned key, the
//! artifact SHA-256 and size are checked, and the version is compared before
//! staging.
//! PLAYBOOK_DESKTOP_GPUI.md §16.2 and Appendix E.

use sha2::{Digest, Sha256};

pub fn apply_update(manifest: &UpdateManifest, artifact: &[u8]) -> Result<(), UpdateError> {
    let key = VerifyingKey::from_bytes(&PINNED_PUBLIC_KEY)?;
    manifest.signature.verify_strict(&manifest.payload, &key)?;
    let digest = Sha256::digest(artifact);
    if digest != manifest.sha256 {
        return Err(UpdateError::DigestMismatch);
    }
    if artifact.len() != manifest.size {
        return Err(UpdateError::SizeMismatch);
    }
    if !manifest.version.is_newer_than(&CURRENT_VERSION) {
        return Err(UpdateError::DowngradeRejected);
    }
    stage(manifest, artifact)
}
