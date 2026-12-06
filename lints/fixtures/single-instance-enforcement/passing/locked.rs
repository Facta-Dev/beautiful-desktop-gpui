//! Passing fixture: an exclusive lock is taken; on failure the URI is
//! forwarded to the primary instance over IPC and the duplicate exits.
//! PLAYBOOK_DESKTOP_GPUI.md §8.2 and §11.2.

pub fn main() -> Result<(), StartupError> {
    let args: Vec<String> = std::env::args().collect();
    let uri = args.get(1).cloned();
    match SingleInstance::try_lock(LOCK_PATH)? {
        SingleInstance::Primary(lock) => open_main_window(uri, lock),
        SingleInstance::Secondary => {
            forward_to_primary(uri)?;
            std::process::exit(0);
        }
    }
}
