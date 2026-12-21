// Optional Windows counters for the benchmark only. Process working sets
// include shared pages, so their sum is an estimate, not physical allocation.
use std::ptr::{null, null_mut};
use windows_sys::Win32::{
    Foundation::*,
    System::{Diagnostics::ToolHelp::*, Performance::*, ProcessStatus::*, Threading::*},
};
pub struct Meter {
    query: PDH_HQUERY,
    counter: PDH_HCOUNTER,
    pub ram: usize,
    pub gpu: i64,
}
impl Drop for Meter {
    fn drop(&mut self) {
        unsafe {
            if !self.query.is_null() {
                PdhCloseQuery(self.query);
            }
        }
    }
}
impl Meter {
    pub fn new() -> Self {
        let mut s = Self {
            query: null_mut(),
            counter: null_mut(),
            ram: 0,
            gpu: 0,
        };
        unsafe {
            if PdhOpenQueryW(null(), 0, &mut s.query) == 0 {
                let path = tucano::system::wide(r"\GPU Process Memory(*)\Dedicated Usage");
                if PdhAddEnglishCounterW(s.query, path.as_ptr(), 0, &mut s.counter) != 0 {
                    s.counter = null_mut()
                }
            }
        }
        s
    }
    pub fn sample(&mut self, parent: u32) {
        let mut ids = vec![parent];
        let mut total = 0;
        // The CLI starts the Vulkan worker directly, without intermediaries.
        unsafe {
            let snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
            if snapshot != INVALID_HANDLE_VALUE {
                let mut e = PROCESSENTRY32W::default();
                e.dwSize = std::mem::size_of_val(&e) as u32;
                if Process32FirstW(snapshot, &mut e) != 0 {
                    loop {
                        if e.th32ParentProcessID == parent {
                            ids.push(e.th32ProcessID)
                        }
                        if Process32NextW(snapshot, &mut e) == 0 {
                            break;
                        }
                    }
                }
                CloseHandle(snapshot);
            }
            for &pid in &ids {
                let h = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, 0, pid);
                if h.is_null() {
                    continue;
                }
                let mut m = PROCESS_MEMORY_COUNTERS::default();
                let size = std::mem::size_of_val(&m) as u32;
                if K32GetProcessMemoryInfo(h, &mut m, size) != 0 {
                    total += m.WorkingSetSize
                }
                CloseHandle(h);
            }
            self.ram = self.ram.max(total);
            if self.counter.is_null() || PdhCollectQueryData(self.query) != 0 {
                return;
            }
            let mut size = 0;
            let mut count = 0;
            PdhGetFormattedCounterArrayW(
                self.counter,
                PDH_FMT_LARGE,
                &mut size,
                &mut count,
                null_mut(),
            );
            if size == 0 || size > 16 * 1024 * 1024 {
                return;
            }
            let mut buffer = vec![0u64; (size as usize).div_ceil(8)];
            let items = buffer.as_mut_ptr().cast::<PDH_FMT_COUNTERVALUE_ITEM_W>();
            if PdhGetFormattedCounterArrayW(
                self.counter,
                PDH_FMT_LARGE,
                &mut size,
                &mut count,
                items,
            ) != 0
            {
                return;
            }
            let mut sum = 0;
            for item in std::slice::from_raw_parts(items, count as usize) {
                if item.FmtValue.CStatus > 1 || item.szName.is_null() {
                    continue;
                }
                // PDH returns NUL-terminated strings backed by buffer.
                let mut n = 0;
                while *item.szName.add(n) != 0 {
                    n += 1
                }
                let text = String::from_utf16_lossy(std::slice::from_raw_parts(item.szName, n));
                if text
                    .strip_prefix("pid_")
                    .and_then(|x| x.split('_').next()?.parse::<u32>().ok())
                    .is_some_and(|pid| ids.contains(&pid))
                {
                    sum += item.FmtValue.Anonymous.largeValue;
                }
            }
            self.gpu = self.gpu.max(sum);
        }
    }
}
