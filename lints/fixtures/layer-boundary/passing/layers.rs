//! Passing fixture: the domain uses only std, thiserror and serde, and the
//! view calls a use case.
//! PLAYBOOK_DESKTOP_GPUI.md §5.2.

pub mod domain {
    use serde::Serialize;
    use thiserror::Error;

    #[derive(Debug, Serialize)]
    pub struct Lead {
        pub id: String,
        pub name: String,
    }

    #[derive(Debug, Error)]
    pub enum DomainError {
        #[error("invalid lead id")]
        InvalidId,
    }
}

pub mod view {
    use gpui::Entity;

    use crate::domain::Lead;

    pub struct LeadList {
        pub leads: Vec<Lead>,
    }

    impl LeadList {
        pub fn refresh(&mut self, use_case: &LeadUseCase) -> Result<(), LeadError> {
            self.leads = use_case.list_leads()?;
            Ok(())
        }
    }
}
