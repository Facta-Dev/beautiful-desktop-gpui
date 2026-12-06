//! Passing fixture: render reads only precomputed ViewModel state and
//! dispatches a typed action.
//! PLAYBOOK_DESKTOP_GPUI.md §4.1 and §5.3.

use gpui::{Context, Render, Window};

pub struct LeadList {
    pub rows: Vec<String>,
}

impl Render for LeadList {
    fn render(&mut self, _window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
        let count = self.rows.len();
        let refresh = cx.on_action(|_, _, _| {});
        gpui::div()
            .child(format!("{} leads", count))
            .on_click(move |_, _, _| refresh())
    }
}
