use rusqlite::{params, Connection, OptionalExtension};
use serde_json::{json, Value as V};
use sha2::{Digest, Sha256};
use std::{collections::HashSet, fs, io::Read, sync::Mutex, thread, time::Duration};
type R<T> = Result<T, Box<dyn std::error::Error>>;
static OP: Mutex<()> = Mutex::new(());
fn dir() -> std::path::PathBuf {
    crate::profile().join("prompts")
}
pub fn enabled() -> bool {
    dir().join("ativo").is_file()
}
fn db() -> R<Connection> {
    open_in(&dir())
}
pub(crate) fn open_in(d: &std::path::Path) -> R<Connection> {
    fs::create_dir_all(&d)?;
    let p = d.join("fila.sqlite3");
    if p.is_symlink() || d.is_symlink() {
        return Err("Pasta redirecionada.".into());
    }
    let c = Connection::open(p)?;
    c.busy_timeout(Duration::from_secs(3))?;
    c.execute_batch("BEGIN IMMEDIATE;
 CREATE TABLE IF NOT EXISTS rounds(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS prompts(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,body TEXT,rid INTEGER,queued INTEGER DEFAULT 1);
 CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,pid INTEGER,body TEXT,sent_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS imports(key TEXT PRIMARY KEY,digest TEXT,rid INTEGER);
 CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY,revision INTEGER DEFAULT 0,target TEXT);
 CREATE TABLE IF NOT EXISTS active_import(id INTEGER PRIMARY KEY);
 INSERT OR IGNORE INTO state(id) VALUES(1);
 INSERT INTO rounds(title) SELECT 'Minha fila' WHERE NOT EXISTS(SELECT 1 FROM rounds);
 COMMIT;")?;
    Ok(c)
}
fn list(c: &Connection, sql: &str, id: i64) -> R<Vec<V>> {
    let mut st = c.prepare(sql)?;
    let names: Vec<_> = st.column_names().into_iter().map(String::from).collect();
    let mut rows = st.query([id])?;
    let mut out = vec![];
    while let Some(r) = rows.next()? {
        let mut v = json!({});
        for (i, key) in names.iter().enumerate() {
            v[key] = match r.get_ref(i)? {
                rusqlite::types::ValueRef::Integer(x) => json!(x),
                rusqlite::types::ValueRef::Text(t) => json!(std::str::from_utf8(t)?),
                _ => V::Null,
            };
        }
        out.push(v);
    }
    Ok(out)
}
fn item(t: &str, b: &str) -> R<(String, String)> {
    let b = b.trim().replace("\r\n", "\n").replace('\r', "\n");
    if b.is_empty()
        || b.contains('\0')
        || t.contains('\0')
        || b.chars().count() > 200000
        || t.chars().count() > 500
    {
        return Err("Confira o título e o texto do prompt.".into());
    }
    Ok((
        if t.trim().is_empty() {
            b.lines().next().unwrap().chars().take(65).collect()
        } else {
            t.trim().into()
        },
        b,
    ))
}
const LIMIT: usize = 4194304;
fn parse(s: &str, js: bool) -> R<Vec<(String, String)>> {
    if s.len() > LIMIT || s.contains('\0') {
        return Err("Use até 4 MiB de texto UTF-8.".into());
    }
    let s = s
        .trim_start_matches('\u{feff}')
        .replace("\r\n", "\n")
        .replace('\r', "\n");
    let mut out = vec![];
    if js {
        for v in serde_json::from_str::<Vec<V>>(&s)? {
            if v.as_object()
                .ok_or("Item inválido.")?
                .keys()
                .any(|k| !matches!(k.as_str(), "title" | "body" | "prompt"))
                || v.get("body").is_some() && v.get("prompt").is_some()
            {
                return Err("Use title e body.".into());
            }
            out.push(item(
                match v.get("title") {
                    Some(t) => t.as_str().ok_or("Título inválido.")?,
                    None => "",
                },
                v["body"]
                    .as_str()
                    .or(v["prompt"].as_str())
                    .ok_or("Prompt inválido.")?,
            )?);
        }
    } else if s.trim_start().starts_with("# ") || s.trim_start().starts_with("#\t") {
        let (mut title, mut body) = ("", String::new());
        for line in s.trim_start().lines() {
            if line.starts_with("# ") || line.starts_with("#\t") {
                if !title.is_empty() {
                    out.push(item(title, &body)?);
                    body.clear()
                }
                title = line[1..].trim();
                if title.is_empty() {
                    return Err("Escreva o título após #.".into());
                }
            } else {
                body.push_str(line);
                body.push('\n')
            }
        }
        out.push(item(title, &body)?)
    } else {
        out.push(item("", &s)?)
    }
    if !(1..=500).contains(&out.len()) {
        return Err("Envie de 1 a 500 prompts.".into());
    }
    Ok(out)
}
fn start(c: &Connection, title: &str) -> R<i64> {
    c.execute("DELETE FROM active_import", [])?;
    c.execute("UPDATE prompts SET queued=0 WHERE queued=1", [])?;
    c.execute("INSERT INTO rounds(title) VALUES(?)", [title])?;
    Ok(c.last_insert_rowid())
}
fn dispatch(m: &str, args: &[V], cli: bool) -> R<V> {
    let arg = |i: usize| args.get(i).unwrap_or(&V::Null);
    let s = |i: usize| arg(i).as_str().ok_or("Texto inválido.");
    let flag = dir().join("ativo");
    if m == "prompts_ativos" {
        return Ok(json!(enabled()));
    }
    if m == "definir_prompts" {
        if arg(0).as_bool().ok_or("Preferência inválida.")? {
            db()?;
            fs::OpenOptions::new()
                .create(true)
                .append(true)
                .open(flag)?;
        } else if enabled() {
            fs::remove_file(flag)?
        }
        return Ok(json!({"ok":true}));
    }
    if !enabled() {
        if m == "queue_revision" {
            return Ok(json!(""));
        }
        return Err("Ative a fila pelo balão do Tucano.".into());
    }
    let _lock = if matches!(m, "connect" | "send") {
        Some(OP.try_lock().map_err(|_| "Aguarde a operação atual.")?)
    } else {
        None
    };
    let chosen = if m == "connect" {
        thread::sleep(Duration::from_secs(5));
        Some(flow::choose()?)
    } else {
        None
    };
    let mut conn = db()?;
    let tx = conn.transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)?;
    let c = &*tx;
    if !enabled() {
        return Err("Fila desativada.".into());
    }
    let mut rid: i64 = c.query_row(
        "SELECT coalesce((SELECT id FROM active_import),max(id)) FROM rounds",
        [],
        |r| r.get(0),
    )?;
    let (rev, target): (i64, Option<String>) =
        c.query_row("SELECT revision,target FROM state WHERE id=1", [], |r| {
            Ok((r.get(0)?, r.get(1)?))
        })?;
    let revision = rev.to_string();
    let id = arg(0).as_i64().unwrap_or(-1);
    let mut result = json!({"ok":true});
    match m {
        "queue_revision" => return Ok(json!(revision)),
        "data" | "list" => {
            let mut queue=list(c,"SELECT p.id,p.title,p.body,(SELECT count(*) FROM history WHERE pid=p.id) sends FROM prompts p WHERE queued=1 AND rid=? ORDER BY p.id",rid)?;
            if m == "list" && cli {
                for v in &mut queue {
                    v.as_object_mut().unwrap().remove("sends");
                    if arg(0).as_bool() != Some(true) {
                        v.as_object_mut().unwrap().remove("body");
                    }
                }
                return Ok(json!({"ok":true,"round_id":rid,"items":queue}));
            }
            let history=list(c,"SELECT r.id,r.title,r.created_at,count(distinct p.id) total,count(distinct h.pid) sent FROM rounds r LEFT JOIN prompts p ON p.rid=r.id LEFT JOIN history h ON h.pid=p.id WHERE r.id<>? GROUP BY r.id ORDER BY r.id DESC",rid)?;
            let title: String =
                c.query_row("SELECT title FROM rounds WHERE id=?", [rid], |r| r.get(0))?;
            return Ok(
                json!({"queue":queue,"history":history,"title":title,"active":rid,"revision":revision,"connected":flow::resolve(target.as_deref()).is_some()}),
            );
        }
        "preview_prompts" | "import_prompts" => {
            let preview = m == "preview_prompts";
            let new = arg(1).as_bool().ok_or("Rodada inválida.")?;
            if !preview && !cli && arg(3) != &json!(revision) {
                return Err("A fila mudou. Confira a prévia novamente.".into());
            }
            let title = arg(2).as_str().unwrap_or("").trim();
            let title = if title.is_empty() {
                "Nova rodada"
            } else {
                title
            };
            if title.contains('\0') || title.chars().count() > 500 {
                return Err("Título inválido.".into());
            }
            let items = parse(s(0)?, cli && arg(4).as_bool() == Some(true))?;
            let request = arg(5).as_str().filter(|_| cli);
            let digest = format!(
                "{:x}",
                Sha256::digest(serde_json::to_vec(&(new, title, &items))?)
            );
            if let Some(k) = request {
                if !(1..=128).contains(&k.len())
                    || !k
                        .bytes()
                        .all(|b| b.is_ascii_alphanumeric() || b"._:-".contains(&b))
                {
                    return Err("Identificador inválido.".into());
                }
                if let Some((d, r)) = c
                    .query_row("SELECT digest,rid FROM imports WHERE key=?", [k], |r| {
                        Ok((r.get::<_, String>(0)?, r.get::<_, i64>(1)?))
                    })
                    .optional()?
                {
                    if d != digest {
                        return Err("Identificador usado em outro pedido.".into());
                    }
                    return Ok(
                        json!({"ok":true,"count":0,"duplicates":0,"round_id":r,"replayed":true}),
                    );
                }
            }
            let mut seen = HashSet::new();
            if !new {
                for v in list(c, "SELECT body FROM prompts WHERE queued=1 AND rid=?", rid)? {
                    seen.insert(v["body"].as_str().unwrap().to_owned());
                }
            } else if !preview {
                rid = start(c, title)?;
            }
            let mut count = 0;
            for (t, b) in &items {
                if seen.insert(b.clone()) {
                    count += 1;
                    if !preview {
                        c.execute(
                            "INSERT INTO prompts(title,body,rid) VALUES(?,?,?)",
                            params![t, b, rid],
                        )?;
                    }
                }
            }
            result = json!({"ok":true,"count":count,"duplicates":items.len()-count,"revision":revision,"round_id":if preview&&new{V::Null}else{json!(rid)}});
            if preview {
                return Ok(result);
            }
            if let Some(k) = request {
                c.execute("INSERT INTO imports VALUES(?,?,?)", params![k, digest, rid])?;
            }
            result["revision"] = json!((rev + 1).to_string());
        }
        "save" => {
            let (t, b) = item(s(1)?, s(2)?)?;
            if arg(0).is_null() {
                c.execute(
                    "INSERT INTO prompts(title,body,rid) VALUES(?,?,?)",
                    params![t, b, rid],
                )?;
            } else if c.execute(
                "UPDATE prompts SET title=?,body=? WHERE id=? AND rid=? AND queued=1",
                params![t, b, id, rid],
            )? == 0
            {
                return Err("Esse prompt saiu da fila.".into());
            }
        }
        "remove" => {
            c.execute(
                "UPDATE prompts SET queued=0 WHERE id=? AND rid=?",
                [id, rid],
            )?;
        }
        "details" | "reuse" => {
            if id == rid {
                return Err("Rodada indisponível.".into());
            }
            let items=list(c,"SELECT p.title,coalesce(h.body,p.body) body,h.sent_at FROM prompts p LEFT JOIN history h ON h.id=(SELECT max(id) FROM history WHERE pid=p.id) WHERE p.rid=? ORDER BY p.id",id)?;
            if items.is_empty() {
                return Err("Rodada indisponível.".into());
            }
            if m == "details" {
                return Ok(json!({"items":items}));
            }
            let title: String =
                c.query_row("SELECT title FROM rounds WHERE id=?", [id], |r| r.get(0))?;
            rid = start(c, &title)?;
            for v in items {
                c.execute(
                    "INSERT INTO prompts(title,body,rid) VALUES(?,?,?)",
                    params![v["title"].as_str(), v["body"].as_str(), rid],
                )?;
            }
        }
        "delete_history" => {
            let ids = arg(0).as_array().ok_or("Seleção inválida.")?;
            let n: usize = c.query_row("SELECT count(*) FROM rounds WHERE id<>?", [rid], |r| {
                r.get(0)
            })?;
            if ids.is_empty()
                || ids.len()
                    != if arg(1).as_bool().ok_or("Seleção inválida.")? {
                        n
                    } else {
                        1
                    }
            {
                return Err("A lista mudou.".into());
            }
            for v in ids {
                let r = v.as_i64().ok_or("Seleção inválida.")?;
                if r == rid || c.execute("DELETE FROM rounds WHERE id=?", [r])? != 1 {
                    return Err("A lista mudou.".into());
                }
                c.execute(
                    "DELETE FROM history WHERE pid IN (SELECT id FROM prompts WHERE rid=?)",
                    [r],
                )?;
                c.execute("DELETE FROM prompts WHERE rid=?", [r])?;
            }
        }
        "connect" => {
            c.execute("UPDATE state SET target=?", [chosen])?;
        }
        "send" => {
            let text: String = c.query_row(
                "SELECT body FROM prompts WHERE id=? AND rid=? AND queued=1",
                [id, rid],
                |r| r.get(0),
            )?;
            flow::paste(target.as_deref(), &text)?;
            c.execute(
                "INSERT INTO history(pid,body) VALUES(?,?)",
                params![id, text],
            )?;
        }
        _ => return Err("Operação indisponível.".into()),
    }
    c.execute("UPDATE state SET revision=revision+1", [])?;
    tx.commit()?;
    Ok(result)
}
pub fn call(m: &str, args: &[V]) -> V {
    dispatch(m, args, false).unwrap_or_else(|e| json!({"error":e.to_string()}))
}
pub fn cli(args: &[String]) -> V {
    let run = || -> R<V> {
        if !enabled() {
            return Err("Ative a fila pelo balão do Tucano.".into());
        }
        if args.first().map(String::as_str) == Some("list")
            && (args.len() == 1 || args.len() == 2 && args[1] == "--full")
        {
            return dispatch("list", &[json!(args.len() == 2)], true);
        }
        if args.first().map(String::as_str) != Some("add") {
            return Err("Use prompts list ou add.".into());
        }
        let (mut file, mut format, mut name, mut key, mut dry) = (None, "text", None, None, false);
        let mut it = args.iter().skip(1).map(String::as_str);
        while let Some(opt) = it.next() {
            if opt == "--dry-run" {
                dry = true;
                continue;
            }
            let v = it.next().ok_or("Falta valor.")?;
            match opt {
                "--file" => file = Some(v),
                "--format" if matches!(v, "text" | "json") => format = v,
                "--new-round" => name = Some(v),
                "--request-id" => key = Some(v),
                _ => return Err("Opção inválida.".into()),
            }
        }
        let input: Box<dyn Read> = match file.ok_or("Use --file.")? {
            "-" => Box::new(std::io::stdin()),
            path => Box::new(fs::File::open(path)?),
        };
        let mut text = String::new();
        input.take(LIMIT as u64 + 1).read_to_string(&mut text)?;
        let mut result = dispatch(
            if dry {
                "preview_prompts"
            } else {
                "import_prompts"
            },
            &[
                json!(text),
                json!(name.is_some()),
                json!(name),
                V::Null,
                json!(format == "json"),
                json!(key),
            ],
            true,
        )?;
        result.as_object_mut().unwrap().remove("revision");
        result["dry_run"] = json!(dry);
        Ok(result)
    };
    run().unwrap_or_else(|e| json!({"ok":false,"error":e.to_string()}))
}

mod flow {
    use super::*;
    use windows_sys::Win32::{
        Foundation::*,
        System::{DataExchange::*, Memory::*, Threading::*},
        UI::{Input::KeyboardAndMouse::*, WindowsAndMessaging::*},
    };
    fn browser(h: HWND) -> Option<(u32, String, String, u64)> {
        unsafe {
            let mut pid = 0;
            if IsWindowVisible(h) == 0 || GetWindowThreadProcessId(h, &mut pid) == 0 {
                return None;
            }
            let mut t = [0u16; 1024];
            let n = GetWindowTextW(h, t.as_mut_ptr(), 1024);
            let title = String::from_utf16_lossy(&t[..n as usize]);
            if !title
                .split(|x: char| !x.is_alphanumeric() && x != '_')
                .any(|x| x.eq_ignore_ascii_case("flow"))
            {
                return None;
            }
            let p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
            if p.is_null() {
                return None;
            }
            let mut path = [0u16; 2048];
            let mut size = 2048;
            let mut times = [FILETIME::default(); 4];
            let ptr = times.as_mut_ptr();
            let ok = QueryFullProcessImageNameW(p, 0, path.as_mut_ptr(), &mut size) != 0
                && GetProcessTimes(p, ptr, ptr.add(1), ptr.add(2), ptr.add(3)) != 0;
            CloseHandle(p);
            if !ok {
                return None;
            }
            let exe = String::from_utf16_lossy(&path[..size as usize]).to_lowercase();
            if !matches!(
                exe.rsplit('\\').next()?,
                "firefox.exe" | "chrome.exe" | "msedge.exe" | "brave.exe" | "opera.exe"
            ) {
                return None;
            }
            Some((
                pid,
                exe,
                title,
                (times[0].dwHighDateTime as u64) << 32 | times[0].dwLowDateTime as u64,
            ))
        }
    }
    pub fn choose() -> R<String> {
        unsafe {
            let mut pt = POINT::default();
            if GetCursorPos(&mut pt) == 0 {
                return Err("Marque o campo do Flow.".into());
            }
            let h = GetAncestor(WindowFromPoint(pt), GA_ROOT);
            let mut bounds = RECT::default();
            if windows_sys::Win32::Graphics::Gdi::ScreenToClient(h, &mut pt) == 0
                || GetClientRect(h, &mut bounds) == 0
                || pt.x < 0
                || pt.y < 0
                || pt.x >= bounds.right
                || pt.y >= bounds.bottom
            {
                return Err("Deixe o mouse dentro do campo de prompt.".into());
            }
            let b = browser(h).ok_or("Ative a aba do Flow e tente conectar novamente.")?;
            Ok(serde_json::to_string(&(h as usize, b))?)
        }
    }
    type Saved = (usize, (u32, String, String, u64));
    pub fn resolve(raw: Option<&str>) -> Option<HWND> {
        let (x, (pid, exe, title, time)): Saved = serde_json::from_str(raw?).ok()?;
        let h = x as HWND;
        if browser(h).is_some_and(|(p, e, _, t)| p == pid && exe == e && time == t) {
            return Some(h);
        }
        let mut found = None;
        unsafe {
            let mut w = GetTopWindow(std::ptr::null_mut());
            for _ in 0..10000 {
                if w.is_null() {
                    return found;
                }
                if browser(w).is_some_and(|(_, e, t, _)| exe == e && title == t) {
                    if found.is_some() {
                        return None;
                    }
                    found = Some(w)
                }
                w = GetWindow(w, GW_HWNDNEXT);
            }
        }
        None
    }
    pub fn paste(raw: Option<&str>, text: &str) -> R<()> {
        let h = resolve(raw).ok_or("Conecte a janela do Flow.")?;
        let text: Vec<u16> = text.encode_utf16().chain([0]).collect();
        unsafe {
            if IsIconic(h) != 0 {
                ShowWindow(h, SW_RESTORE);
            }
            SetForegroundWindow(h);
            thread::sleep(Duration::from_millis(200));
            let verify = || -> R<()> {
                if GetForegroundWindow() != h || resolve(raw) != Some(h) || !enabled() {
                    return Err("Ative o Flow e confira o campo antes de repetir.".into());
                }
                Ok(())
            };
            verify()?;
            let mem = GlobalAlloc(GMEM_MOVEABLE, text.len() * 2);
            if mem.is_null() {
                return Err("Pouca memória.".into());
            }
            let ptr = GlobalLock(mem);
            if ptr.is_null() {
                GlobalFree(mem);
                return Err("Falha ao copiar.".into());
            }
            std::ptr::copy_nonoverlapping(text.as_ptr(), ptr.cast(), text.len());
            GlobalUnlock(mem);
            if OpenClipboard(h) == 0 {
                GlobalFree(mem);
                return Err("Área de transferência ocupada.".into());
            }
            let copied = EmptyClipboard() != 0 && !SetClipboardData(13, mem).is_null();
            let sequence = GetClipboardSequenceNumber();
            CloseClipboard();
            if !copied {
                GlobalFree(mem);
                return Err("Falha ao copiar.".into());
            }
            for k in [b'A', b'V'] {
                verify()?;
                if sequence != GetClipboardSequenceNumber() {
                    return Err("Área de transferência alterada.".into());
                }
                keybd_event(VK_CONTROL as u8, 0, 0, 0);
                keybd_event(k, 0, 0, 0);
                keybd_event(k, 0, KEYEVENTF_KEYUP, 0);
                keybd_event(VK_CONTROL as u8, 0, KEYEVENTF_KEYUP, 0);
                thread::sleep(Duration::from_millis(80));
            }
        }
        Ok(())
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn text() {
        assert_eq!(parse("# A\r\nUm\r\n# B\r\nDois", false).unwrap().len(), 2);
        assert!(parse("# A", false).is_err());
        assert!(parse("[]", true).is_err());
        assert_eq!(parse(r#"[{"prompt":" Olá "}]"#, true).unwrap()[0].0, "Olá");
    }
}
