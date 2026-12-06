//! Passing fixture: typed errors propagate with ? and an explicit match.
//! PLAYBOOK_DESKTOP_GPUI.md §13.2.

pub fn load_leads(text: &str) -> Result<Vec<Lead>, LoadError> {
    if text.is_empty() {
        return Err(LoadError::Empty);
    }
    match parse(text) {
        Ok(leads) => Ok(leads),
        Err(error) => Err(LoadError::Parse(error)),
    }
}
