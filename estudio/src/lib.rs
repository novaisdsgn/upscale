pub mod batch;
pub mod engine;
pub mod migration;
pub mod prompts;
pub mod system;
use std::{env, path::PathBuf};
pub fn home() -> PathBuf {
    env::current_exe().unwrap().parent().unwrap().to_owned()
}
pub fn profile() -> PathBuf {
    let p = PathBuf::from(env::var_os("LOCALAPPDATA").expect("LOCALAPPDATA")).join(
        if home().join("principal.flag").is_file() {
            "TucanoPrincipal"
        } else {
            "TucanoStudio"
        },
    );
    let _ = std::fs::create_dir_all(&p);
    p
}
pub fn images(folder: &std::path::Path) -> Vec<PathBuf> {
    let mut files = Vec::new();
    if let Ok(entries) = folder.read_dir() {
        for f in entries.flatten() {
            let p = f.path();
            if f.file_type().is_ok_and(|t| t.is_file())
                && matches!(
                    p.extension()
                        .unwrap_or_default()
                        .to_string_lossy()
                        .to_ascii_lowercase()
                        .as_str(),
                    "png" | "jpg" | "jpeg" | "webp"
                )
            {
                files.push(p)
            }
        }
    }
    files.sort();
    files
}
pub fn disk_path(p: &std::path::Path) -> bool {
    use std::path::{Component, Prefix};
    match p.components().next() {
        Some(Component::Prefix(c)) => match c.kind() {
            Prefix::Disk(d) | Prefix::VerbatimDisk(d) => {
                let root = [d as u16, 58, 92, 0];
                matches!(
                    unsafe {
                        windows_sys::Win32::Storage::FileSystem::GetDriveTypeW(root.as_ptr())
                    },
                    2 | 3 | 6
                )
            }
            _ => false,
        },
        _ => false,
    }
}
mod scan;
