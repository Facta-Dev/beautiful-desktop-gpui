//! Passing fixture: the background task holds a WeakEntity, and the view
//! stores its Subscription and a CancellationToken.
//! PLAYBOOK_DESKTOP_GPUI.md §4.1 and §21.

use gpui::{Context, Subscription, WeakEntity};

pub struct Panel {
    subscription: Subscription,
    cancel: tokio_util::sync::CancellationToken,
}

impl Panel {
    pub fn spawn_refresh(&mut self, cx: &mut Context<Self>) {
        let weak: WeakEntity<Self> = cx.weak_entity();
        let cancel = self.cancel.clone();
        cx.spawn(async move |cx| {
            let data = fetch().await;
            if let Some(panel) = weak.update(cx, |panel, _, _| {
                panel.data = data;
            }) {
                let _ = panel;
            }
            cancel.cancel();
        });
    }
}

async fn fetch() -> Vec<String> {
    Vec::new()
}
