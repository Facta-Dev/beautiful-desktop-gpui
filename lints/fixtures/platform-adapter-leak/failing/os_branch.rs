//! Failing fixture: cfg(target_os) and a direct OS API call in a core module.
//! PLAYBOOK_DESKTOP_GPUI.md §1.2, §12 and §21.

pub fn open_editor(path: &str) {
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        let _ = Command::new("notepad").creation_flags(0x08000000).arg(path).spawn();
    }
    #[cfg(not(target_os = "windows"))]
    {
        let _ = Command::new("xdg-open").arg(path).spawn();
    }
}
