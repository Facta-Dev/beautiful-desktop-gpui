//! Failing fixture: a second launch opens another window instead of
//! forwarding the URI to the running instance and exiting.
//! PLAYBOOK_DESKTOP_GPUI.md §8.2 and §11.2.

pub fn main() {
    let args: Vec<String> = std::env::args().collect();
    let uri = args.get(1).cloned();
    open_main_window(uri);
}
