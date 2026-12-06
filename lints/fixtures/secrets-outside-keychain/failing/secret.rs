//! Failing fixture: the refresh token is written to a plaintext config file
//! and echoed in a tracing field.
//! PLAYBOOK_DESKTOP_GPUI.md §9.2, §13.1 and §21.

pub fn persist_refresh_token(path: &str, refresh_token: &str) -> std::io::Result<()> {
    config_writer().write(path, refresh_token)
}

pub fn log_session(refresh_token: &str) {
    tracing::info!(token = %refresh_token, "session persisted");
}
