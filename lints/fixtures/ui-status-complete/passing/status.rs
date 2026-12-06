//! Passing fixture: the full UiStatus set the playbook requires.
//! PLAYBOOK_DESKTOP_GPUI.md §5.3 and Appendix B.

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum UiStatus {
    Loading,
    Ready,
    Empty,
    Forbidden {
        required_permission: Option<String>,
    },
    NotFound,
    Offline,
    PolicyBlocked {
        reason: String,
    },
    Error {
        code: String,
        message: String,
        correlation_id: Option<String>,
    },
}
