//! Opt-in snapshot. Only a visible application's executable name and a
//! rounded estimate can leave this module. No paths, titles or process actions.
use serde_json::{json, Value};
use std::{
    collections::{HashMap, HashSet},
    ptr::{null, null_mut},
    sync::Mutex,
};
use windows_sys::Win32::{
    Foundation::*,
    System::{Diagnostics::ToolHelp::*, Performance::*},
    UI::WindowsAndMessaging::*,
};
type Data = HashMap<String, i64>;
struct Query(PDH_HQUERY);
impl Drop for Query {
    fn drop(&mut self) {
        unsafe {
            PdhCloseQuery(self.0);
        }
    }
}
impl Query {
    fn new() -> Option<Self> {
        let mut h = null_mut();
        (unsafe { PdhOpenQueryW(null(), 0, &mut h) } == 0).then(|| Self(h))
    }
    fn add(&self, path: &str) -> Option<PDH_HCOUNTER> {
        let mut h = null_mut();
        let path = tucano::system::wide(path);
        (unsafe { PdhAddEnglishCounterW(self.0, path.as_ptr(), 0, &mut h) } == 0).then_some(h)
    }
    fn read(&self, c: PDH_HCOUNTER) -> Option<Data> {
        let mut size = 0;
        let mut count = 0;
        // PDH writes a contiguous array of items followed by their UTF-16 names.
        unsafe {
            PdhGetFormattedCounterArrayW(c, PDH_FMT_LARGE, &mut size, &mut count, null_mut());
            if size == 0 || size > 16 * 1024 * 1024 {
                return None;
            }
            let mut buf = vec![0u64; (size as usize).div_ceil(8)];
            let first = buf.as_mut_ptr().cast::<PDH_FMT_COUNTERVALUE_ITEM_W>();
            if PdhGetFormattedCounterArrayW(c, PDH_FMT_LARGE, &mut size, &mut count, first) != 0
                || (count as usize)
                    .checked_mul(std::mem::size_of::<PDH_FMT_COUNTERVALUE_ITEM_W>())?
                    > buf.len() * 8
            {
                return None;
            }
            let mut result = Data::new();
            for item in std::slice::from_raw_parts(first, count as usize) {
                if item.FmtValue.CStatus > 1 {
                    continue;
                }
                let address = item.szName as usize;
                let base = first as usize;
                if address < base || address >= base + buf.len() * 8 || address % 2 != 0 {
                    continue;
                }
                let text =
                    std::slice::from_raw_parts(item.szName, (base + buf.len() * 8 - address) / 2);
                let Some(n) = text.iter().position(|&x| x == 0) else {
                    continue;
                };
                let name = String::from_utf16_lossy(&text[..n]);
                result.insert(name, item.FmtValue.Anonymous.largeValue);
            }
            Some(result)
        }
    }
}
fn usage(video: bool) -> Option<HashMap<u32, u64>> {
    let q = Query::new()?;
    let bytes = q.add(if video {
        r"\GPU Process Memory(*)\Dedicated Usage"
    } else {
        r"\Process(*)\Working Set - Private"
    })?;
    let counter = if video {
        None
    } else {
        Some(q.add(r"\Process(*)\ID Process")?)
    };
    if unsafe { PdhCollectQueryData(q.0) } != 0 {
        return None;
    }
    let ids = match counter {
        Some(c) => q.read(c)?,
        None => Data::new(),
    };
    let mut values = HashMap::new();
    for (instance, value) in q.read(bytes)? {
        let pid = if video {
            instance
                .strip_prefix("pid_")
                .and_then(|s| s.split('_').next()?.parse::<u32>().ok())
        } else {
            ids.get(&instance).and_then(|id| u32::try_from(*id).ok())
        };
        if let Some(p) = pid.filter(|p| *p > 4) {
            *values.entry(p).or_insert(0u64) += value.max(0) as u64
        }
    }
    Some(values)
}
unsafe extern "system" fn visible(hwnd: HWND, param: LPARAM) -> i32 {
    if IsWindowVisible(hwnd) != 0
        && GetWindow(hwnd, GW_OWNER).is_null()
        && GetWindowLongW(hwnd, GWL_EXSTYLE) as u32 & WS_EX_TOOLWINDOW == 0
    {
        let mut pid = 0;
        GetWindowThreadProcessId(hwnd, &mut pid);
        (*(param as *mut HashSet<u32>)).insert(pid);
    }
    1
}
fn label(raw: &str) -> Option<String> {
    let name = raw.trim_end_matches(".exe").trim_end_matches(".EXE");
    if name.is_empty()
        || name
            .chars()
            .any(|c| c.is_control() || matches!(c,'\u{202a}'..='\u{202e}'|'\u{2066}'..='\u{2069}'))
    {
        return None;
    }
    let key = name.to_lowercase();
    let pretty = match key.as_str() {
        "tucano"
        | "upscalecli"
        | "realesrgan-ncnn-vulkan"
        | "msedgewebview2"
        | "explorer"
        | "dwm"
        | "system"
        | "applicationframehost"
        | "shellexperiencehost"
        | "searchhost"
        | "startmenuexperiencehost"
        | "textinputhost"
        | "taskmgr"
        | "securityhealthsystray"
        | "lockapp"
        | "sihost"
        | "runtimebroker"
        | "svchost"
        | "csrss"
        | "winlogon"
        | "conhost"
        | "systemsettings"
        | "shellexperience"
        | "widgets"
        | "windowsterminal"
        | "dllhost"
        | "taskhostw" => return None,
        "chrome" => "Google Chrome",
        "msedge" => "Microsoft Edge",
        "firefox" => "Firefox",
        "brave" => "Brave",
        "photoshop" => "Photoshop",
        "code" => "Visual Studio Code",
        _ => name,
    };
    Some(pretty.chars().take(64).collect())
}
fn snapshot(video: bool) -> Option<Vec<Value>> {
    let mut windows = HashSet::<u32>::new();
    let mut tree = HashMap::<u32, u32>::new();
    let mut apps = HashMap::<u32, String>::new();
    unsafe {
        if EnumWindows(Some(visible), (&mut windows as *mut HashSet<u32>) as isize) == 0 {
            return None;
        }
        let h = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
        if h == INVALID_HANDLE_VALUE {
            return None;
        }
        let mut e = PROCESSENTRY32W::default();
        e.dwSize = std::mem::size_of_val(&e) as _;
        if Process32FirstW(h, &mut e) != 0 {
            loop {
                tree.insert(e.th32ProcessID, e.th32ParentProcessID);
                if windows.contains(&e.th32ProcessID) && e.th32ProcessID != std::process::id() {
                    let n = e
                        .szExeFile
                        .iter()
                        .position(|c| *c == 0)
                        .unwrap_or(e.szExeFile.len());
                    if let Some(name) = label(&String::from_utf16_lossy(&e.szExeFile[..n])) {
                        apps.insert(e.th32ProcessID, name);
                    }
                }
                if Process32NextW(h, &mut e) == 0 {
                    break;
                }
            }
        }
        CloseHandle(h);
    }
    let mut totals = HashMap::<String, u64>::new();
    for (mut pid, n) in usage(video)? {
        for _ in 0..12 {
            if pid == std::process::id() {
                break;
            }
            if let Some(name) = apps.get(&pid) {
                *totals.entry(name.clone()).or_default() += n;
                break;
            }
            if windows.contains(&pid) {
                break;
            }
            let Some(parent) = tree.get(&pid) else { break };
            pid = *parent;
        }
    }
    let mut sorted: Vec<_> = totals
        .into_iter()
        .filter(|(_, n)| *n >= 1024 * 1024)
        .collect();
    sorted.sort_by_key(|(_, n)| std::cmp::Reverse(*n));
    Some(
        sorted
            .into_iter()
            .take(3)
            .map(|(name, n)| json!({"name":name,"mib":n.div_ceil(1048576)}))
            .collect(),
    )
}
fn cause(state: &Value) -> Option<bool> {
    if state["busy"] != false {
        return None;
    }
    state["rows"]
        .as_array()?
        .iter()
        .rev()
        .filter(|r| r["status"] == "error")
        .find_map(|r| match r["info"].as_str()? {
            "Pouca memória de vídeo" => Some(true),
            "Pouca memória RAM" => Some(false),
            _ => None,
        })
}
pub fn current() -> Value {
    static BUSY: Mutex<()> = Mutex::new(());
    let Ok(_guard) = BUSY.try_lock() else {
        return Value::Null;
    };
    let Some(video) = cause(&tucano::batch::call("batch_status", &[])) else {
        return Value::Null;
    };
    json!({"video":video,"apps":snapshot(video).unwrap_or_default()})
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn privacy() {
        for name in [
            "Tucano.exe",
            "explorer.exe",
            "dwm.exe",
            "svchost.exe",
            "a\u{202e}txt.exe",
        ] {
            assert!(label(name).is_none())
        }
        assert!(current().is_null());
        assert_eq!(
            cause(&json!({"busy":false,"rows":[{"status":"error","info":"Pouca memória RAM"}]})),
            Some(false)
        );
        assert_eq!(
            cause(
                &json!({"busy":true,"rows":[{"status":"error","info":"Pouca memória de vídeo"}]})
            ),
            None
        );
        assert_eq!(
            cause(
                &json!({"busy":false,"rows":[{"status":"error","info":"Pouco espaço em disco"}]})
            ),
            None
        );
    }
}

#[cfg(test)]
#[test]
#[ignore = "Leitura pontual de contadores locais, sem imprimir nomes"]
fn windows_memory_counters() {
    for v in [false, true] {
        let reading = snapshot(v).expect("Windows não forneceu os contadores");
        assert!(!reading.is_empty() && reading.len() <= 3);
        for item in &reading {
            assert_eq!(item.as_object().unwrap().len(), 2);
            assert!(item["name"].is_string() && item["mib"].as_u64().is_some());
        }
        assert!(reading
            .windows(2)
            .all(|pair| pair[0]["mib"].as_u64() >= pair[1]["mib"].as_u64()));
    }
}
