//! Failing fixture: the status enum is missing the arms the view has to
//! render (forbidden, not-found, offline, policy-blocked).
//! PLAYBOOK_DESKTOP_GPUI.md §5.3, §22.1 and Appendix B.

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum UiStatus {
    Loading,
    Ready,
    Empty,
    Error {
        code: String,
        message: String,
        correlation_id: Option<String>,
    },
}
