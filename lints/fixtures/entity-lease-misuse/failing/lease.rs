//! Failing fixture: a strong Entity is captured by a background task and the
//! entity is mutated re-entrantly inside its own update closure.
//! PLAYBOOK_DESKTOP_GPUI.md §4.1 and §21.

use gpui::Entity;

pub fn spawn_refresh(cx: &mut gpui::App, panel: Entity<Panel>) {
    cx.background_spawn(async move {
        let data = fetch().await;
        panel.update(cx, |panel, cx| {
            panel.data = data;
            cx.update(|_, _, _| {});
        });
    });
}

async fn fetch() -> Vec<String> {
    Vec::new()
}
