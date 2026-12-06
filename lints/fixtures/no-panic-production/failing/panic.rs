//! Failing fixture: panicking calls in a production path.
//! PLAYBOOK_DESKTOP_GPUI.md §13.2 and §21.

pub fn load_leads(text: &str) -> Result<Vec<Lead>, LoadError> {
    let leads = parse(text).expect("the lead file must parse");
    if leads.is_empty() {
        panic!("empty lead file");
    }
    unreachable!("the parser always returns a value")
}
