//! Failing fixture: a GPU texture is allocated per frame and never dropped,
//! and an unsafe block carries no SAFETY invariant outside platform/.
//! PLAYBOOK_DESKTOP_GPUI.md §13.2 and §15.2.

pub fn render_row(surface: &Surface) -> TextureHandle {
    let texture = surface.create_texture("row.png");
    texture
}

pub fn upload(bytes: &[u8]) {
    unsafe {
        upload_to_gpu(bytes.as_ptr(), bytes.len());
    }
}
