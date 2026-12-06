//! Failing fixture: the deep link is accepted on any scheme and its id is
//! used as-is, with no allowlist and no format check.
//! PLAYBOOK_DESKTOP_GPUI.md §8.2, §13.1 and Appendix C.

pub fn handle_deep_link(uri: &str) -> Result<Route, RouteError> {
    let parsed = match url::Url::parse(uri) {
        Ok(parsed) => parsed,
        Err(_) => return Err(RouteError::Malformed),
    };
    let id = parsed.path().trim_start_matches('/').to_string();
    Ok(Route::LeadDetail { id })
}
