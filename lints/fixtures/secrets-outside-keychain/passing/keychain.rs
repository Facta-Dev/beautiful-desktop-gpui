//! Passing fixture: the refresh token is stored through the SecretStorePort
//! (the OS keyring adapter) and is never written or logged.
//! PLAYBOOK_DESKTOP_GPUI.md §9.2 and §13.2.

#[async_trait::async_trait]
pub trait SecretStorePort {
    async fn set_refresh_token(&self, value: &str) -> Result<(), SecretError>;
    async fn refresh_token(&self) -> Result<Option<String>, SecretError>;
}

pub struct KeyringStore {
    service: String,
}

#[async_trait::async_trait]
impl SecretStorePort for KeyringStore {
    async fn set_refresh_token(&self, value: &str) -> Result<(), SecretError> {
        self.service.set_entry("refresh", value)
    }

    async fn refresh_token(&self) -> Result<Option<String>, SecretError> {
        self.service.get_entry("refresh")
    }
}
