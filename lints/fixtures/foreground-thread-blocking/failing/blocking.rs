//! Failing fixture: a blocking read on the foreground thread.
//! PLAYBOOK_DESKTOP_GPUI.md §4.2.

use std::fs;

fn load_leads(path: &str) -> Result<String, std::io::Error> {
    let raw = fs::read_to_string(path)?;
    Ok(raw)
}

pub fn refresh_action(path: String) {
    if let Ok(raw) = load_leads(&path) {
        println!("{}", raw);
    }
}
