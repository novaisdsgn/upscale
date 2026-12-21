use serde_json::Value;
use std::{
    ffi::OsStr,
    os::windows::ffi::{OsStrExt, OsStringExt},
    path::PathBuf,
    ptr::{null, null_mut},
};
use windows_sys::Win32::{
    Networking::WinHttp::*,
    UI::{Controls::Dialogs::*, Shell::ShellExecuteW, WindowsAndMessaging::*},
};
pub fn wide(s: impl AsRef<OsStr>) -> Vec<u16> {
    s.as_ref().encode_wide().chain([0]).collect()
}
pub fn alert(s: &str) {
    unsafe {
        MessageBoxW(
            null_mut(),
            wide(s).as_ptr(),
            wide("Tucano 2.0").as_ptr(),
            MB_ICONWARNING,
        );
    }
}
pub fn open(s: impl AsRef<OsStr>) -> bool {
    unsafe {
        ShellExecuteW(
            null_mut(),
            wide("open").as_ptr(),
            wide(s).as_ptr(),
            null(),
            null(),
            SW_SHOWNORMAL,
        ) as isize
            > 32
    }
}
pub fn pick(owner: windows_sys::Win32::Foundation::HWND) -> Result<Vec<PathBuf>, String> {
    let mut buf = vec![0u16; 1_048_576];
    let filter = wide("Imagens\0*.jpg;*.jpeg;*.png;*.webp\0Todos os arquivos\0*.*\0");
    let mut dlg: OPENFILENAMEW = unsafe { std::mem::zeroed() };
    dlg.lStructSize = std::mem::size_of_val(&dlg) as _;
    dlg.hwndOwner = owner;
    dlg.lpstrFilter = filter.as_ptr();
    dlg.nFilterIndex = 1;
    dlg.lpstrFile = buf.as_mut_ptr();
    dlg.nMaxFile = buf.len() as _;
    dlg.Flags = OFN_ALLOWMULTISELECT
        | OFN_EXPLORER
        | OFN_FILEMUSTEXIST
        | OFN_PATHMUSTEXIST
        | OFN_NOCHANGEDIR;
    if unsafe { GetOpenFileNameW(&mut dlg) } == 0 {
        return if unsafe { CommDlgExtendedError() } == 0 {
            Ok(vec![])
        } else {
            Err("Não foi possível abrir a seleção.".into())
        };
    }
    let mut paths = buf
        .split(|&c| c == 0)
        .take_while(|a| !a.is_empty())
        .map(|s| PathBuf::from(std::ffi::OsString::from_wide(s)));
    let folder = paths.next().ok_or("Seleção vazia")?;
    let list: Vec<_> = paths.map(|p| folder.join(p)).collect();
    Ok(if list.is_empty() { vec![folder] } else { list })
}
fn latest(v: &Value) -> Option<String> {
    if v["draft"] != false || v["prerelease"] != false {
        return None;
    }
    let tag = v["tag_name"].as_str()?.strip_prefix('v')?;
    let parts: Vec<u32> = tag
        .split('.')
        .map(str::parse)
        .collect::<Result<_, _>>()
        .ok()?;
    (parts.len() == 3
        && parts.as_slice()
            > [
                env!("CARGO_PKG_VERSION_MAJOR").parse().ok()?,
                env!("CARGO_PKG_VERSION_MINOR").parse().ok()?,
                env!("CARGO_PKG_VERSION_PATCH").parse().ok()?,
            ]
            .as_slice())
    .then(|| tag.to_string())
}
struct Internet(*mut std::ffi::c_void);
impl Drop for Internet {
    fn drop(&mut self) {
        unsafe {
            WinHttpCloseHandle(self.0);
        }
    }
}
fn handle(p: *mut std::ffi::c_void) -> Option<Internet> {
    (!p.is_null()).then(|| Internet(p))
}
fn query() -> Option<String> {
    unsafe {
        let session = handle(WinHttpOpen(
            wide("Tucano-Windows").as_ptr(),
            WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,
            null(),
            null(),
            0,
        ))?;
        WinHttpSetTimeouts(session.0, 5000, 5000, 5000, 5000);
        let conn = handle(WinHttpConnect(
            session.0,
            wide("api.github.com").as_ptr(),
            443,
            0,
        ))?;
        let req = handle(WinHttpOpenRequest(
            conn.0,
            wide("GET").as_ptr(),
            wide("/repos/novaisdsgn/upscale/releases/latest").as_ptr(),
            null(),
            null(),
            null(),
            WINHTTP_FLAG_SECURE,
        ))?;
        let policy = WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
        if WinHttpSetOption(
            req.0,
            WINHTTP_OPTION_REDIRECT_POLICY,
            (&policy as *const u32).cast(),
            4,
        ) == 0
            || WinHttpSendRequest(req.0, null(), 0, null(), 0, 0, 0) == 0
            || WinHttpReceiveResponse(req.0, null_mut()) == 0
        {
            return None;
        }
        let mut buf = [0u8; 8192];
        let mut body = Vec::new();
        let mut n = 0;
        while body.len() <= 131072 {
            if WinHttpReadData(req.0, buf.as_mut_ptr().cast(), 8192, &mut n) == 0 {
                return None;
            }
            if n == 0 {
                return latest(&serde_json::from_slice(&body).ok()?);
            }
            body.extend_from_slice(&buf[..n as usize])
        }
        None
    }
}
pub fn update() -> Option<String> {
    use std::{sync::Mutex, time::Instant};
    static LAST: Mutex<Option<(Instant, Option<String>)>> = Mutex::new(None);
    let mut cache = LAST.lock().ok()?;
    if let Some((t, v)) = &*cache {
        if t.elapsed().as_secs() < 60 {
            return v.clone();
        }
    }
    let v = query();
    *cache = Some((Instant::now(), v.clone()));
    v
}
#[test]
fn versions() {
    use serde_json::json;
    for (tag, ok) in [
        ("v1.0.9", false),
        ("v2.0.0", false),
        ("v2.0.1-beta.1", false),
        ("v2.0.1", false),
        ("v2.0.2", true),
        ("v9.1.1x", false),
    ] {
        assert_eq!(
            latest(&json!({"draft":false,"prerelease":false,"tag_name":tag})).is_some(),
            ok
        )
    }
}
