//! Failing fixture: render reads a file and queries the database.
//! PLAYBOOK_DESKTOP_GPUI.md §4.1 and §21.

use gpui::{Context, Render, Window};

pub struct LeadList {
    pub rows: Vec<String>,
}

impl Render for LeadList {
    fn render(&mut self, _window: &mut Window, _cx: &mut Context<Self>) -> impl IntoElement {
        let raw = std::fs::read_to_string("leads.csv").unwrap_or_default();
        let count = raw.lines().count();
        self.rows.clear();
        gpui::div().child(format!("{} leads", count))
    }
}
