//! Passing fixture: the OS branch lives in a platform adapter behind a trait,
//! and the core module only calls the trait.
//! PLAYBOOK_DESKTOP_GPUI.md §12.

pub trait PlatformAdapter {
    fn open_external(&self, path: &str);
}

pub struct LinuxAdapter;

impl PlatformAdapter for LinuxAdapter {
    fn open_external(&self, path: &str) {
        let _ = Command::new("xdg-open").arg(path).spawn();
    }
}
