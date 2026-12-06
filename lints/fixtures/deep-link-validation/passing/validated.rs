//! Passing fixture: the scheme is compared against the allowlist, every
//! segment is checked with is_safe_id, and length and control characters are
//! rejected.
//! PLAYBOOK_DESKTOP_GPUI.md §8.2 and Appendix C.

pub const ALLOWED_SCHEMES: &[&str] = &["myapp"];

pub fn handle_deep_link(uri: &str) -> Result<Route, RouteError> {
    let parsed = url::Url::parse(uri).map_err(|_| RouteError::Malformed)?;
    let scheme = parsed.scheme();
    if !ALLOWED_SCHEMES.contains(&scheme) {
        return Err(RouteError::SchemeNotAllowed);
    }
    let mut segments = parsed.path_segments().ok_or(RouteError::Malformed)?;
    let module = segments.next().ok_or(RouteError::Malformed)?;
    let id = segments.next().ok_or(RouteError::Malformed)?;
    if segments.next().is_some() {
        return Err(RouteError::Malformed);
    }
    if id.len() > MAX_ID_LEN || id.chars().any(char::is_control) {
        return Err(RouteError::Malformed);
    }
    if !is_safe_id(id) {
        return Err(RouteError::Malformed);
    }
    Ok(Route::LeadDetail { module: module.to_string(), id: id.to_string() })
}
