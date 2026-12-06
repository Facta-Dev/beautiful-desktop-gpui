//! Failing fixture: a domain module imports gpui and reqwest, and a view
//! module issues SQL directly.
//! PLAYBOOK_DESKTOP_GPUI.md §5.1 and §5.2.

use gpui::Entity;
use reqwest::Client;

pub fn load_leads(client: &Client) -> Result<Vec<Lead>, LoadError> {
    let body = client.get("https://api.example.com/leads").send()?;
    Ok(body.json()?)
}
