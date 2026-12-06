//! Passing fixture: the same work is dispatched to a background task.
//! PLAYBOOK_DESKTOP_GPUI.md §4.2.

use std::fs;

pub fn refresh_action(cx: &mut gpui::App, path: String) {
    cx.background_spawn(async move {
        let raw = fs::read_to_string(path).unwrap_or_default();
        cx.update(|_, _, _| {});
        raw
    });
}
