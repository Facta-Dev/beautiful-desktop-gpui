//! Passing fixture: the handle is owned by an entity with an explicit drop
//! path, and the unsafe code carries a SAFETY invariant.
//! PLAYBOOK_DESKTOP_GPUI.md §13.2 and §4.1.

pub struct TextureCache {
    handle: Option<TextureHandle>,
}

impl TextureCache {
    pub fn insert(&mut self, handle: TextureHandle) {
        self.handle = Some(handle);
    }

    pub fn release(&mut self) {
        if let Some(handle) = self.handle.take() {
            drop(handle);
        }
    }
}

/// # Safety
/// `bytes` must be a valid slice for the length of the call.
pub unsafe fn upload(bytes: &[u8]) {
    // SAFETY: the pointer is valid for the length of the call and the GPU is
    // not touched concurrently from another thread.
    unsafe {
        upload_to_gpu(bytes.as_ptr(), bytes.len());
    }
}
