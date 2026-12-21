//! Fila serial compartilhada pela janela, automação e Flash.
use rusqlite::{params, Connection};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, HashMap, HashSet},
    fs,
    os::windows::fs::MetadataExt,
    path::{Path, PathBuf},
    sync::{LazyLock, Mutex, MutexGuard},
    thread,
    time::{Duration, Instant},
};

#[derive(Default)]
struct Batch {
    files: Vec<PathBuf>,
    rows: Vec<Value>,
    pending: Vec<PathBuf>,
    previous: Value,
    folder: PathBuf,
    busy: bool,
    stopping: bool,
    elapsed: f64,
    started: Option<Instant>,
    overwrite: Option<bool>,
    protected: HashMap<usize, Vec<u8>>,
    errors: BTreeMap<usize, String>,
    options: String,
}
static QUEUE: LazyLock<Mutex<Batch>> = LazyLock::new(Default::default);
fn lock() -> MutexGuard<'static, Batch> {
    QUEUE.lock().unwrap_or_else(|e| e.into_inner())
}
pub fn busy() -> bool {
    lock().busy
}
fn error(msg: &str) -> Value {
    json!({"error":msg,"report":format!("Tucano {} | Windows | Seleção ou início do lote\n{}",env!("CARGO_PKG_VERSION"),msg)})
}
fn local(p: &Path) -> bool {
    fs::symlink_metadata(p).is_ok_and(|m| m.file_attributes() & 0x400 == 0)
}
fn key(p: &Path) -> Vec<u8> {
    Sha256::digest(p.to_string_lossy().to_lowercase().as_bytes()).to_vec()
}
fn fresh(p: &Path) -> Value {
    json!({"name":p.file_name().unwrap_or_default().to_string_lossy(),"status":"ready","info":""})
}
impl Batch {
    fn ready(&mut self, files: Vec<PathBuf>) {
        *self = Self {
            rows: files.iter().map(|p| fresh(p)).collect(),
            files,
            ..Default::default()
        };
    }
    fn status(&self) -> Value {
        let mut rows = self.rows.clone();
        if let Some(t) = self.started {
            if let Some(r) = rows.iter_mut().find(|r| r["status"] == "running") {
                r["elapsed"] = json!(t.elapsed().as_secs_f64())
            }
        }
        let mut state = json!({"rows":rows,"busy":self.busy,"stopping":self.stopping,"folder":self.folder.to_string_lossy(),"elapsed":self.elapsed,"previous":self.previous,"next_count":self.pending.len()});
        if !self.errors.is_empty() {
            state["report"] = json!(format!(
                "Tucano {} | Windows | Rust\n{}\nFalhas registradas: {}\n{}",
                env!("CARGO_PKG_VERSION"),
                self.options,
                self.errors.len(),
                self.errors.values().cloned().collect::<Vec<_>>().join("\n")
            ))
        }
        state
    }
}
pub fn select(paths: Vec<PathBuf>) -> Value {
    if paths.is_empty() {
        return lock().status();
    }
    let mut files: Vec<PathBuf> = vec![];
    let mut seen = HashSet::new();
    for p in paths {
        let Ok(path) = std::path::absolute(p) else {
            return error("Caminho inválido.");
        };
        if !crate::disk_path(&path)
            || path
                .components()
                .any(|c| matches!(c, std::path::Component::ParentDir))
            || path
                .file_name()
                .is_none_or(|s| s.to_string_lossy().contains(':'))
            || !path.is_file()
            || !path
                .canonicalize()
                .is_ok_and(|real| crate::disk_path(&real))
            || !local(&path)
            || files.first().is_some_and(|f| f.parent() != path.parent())
        {
            return error("Selecione arquivos locais da mesma pasta, sem links.");
        }
        if seen.insert(key(&path)) {
            files.push(path)
        }
    }
    let mut b = lock();
    if b.busy {
        b.pending = files
    } else {
        b.ready(files)
    }
    b.status()
}
pub fn call(method: &str, args: &[Value]) -> Value {
    let mut b = lock();
    match method {
        "batch_status" => {}
        "clear_batch" => {
            if b.busy {
                return error("Aguarde o fim da operação para limpar a fila.");
            }
            b.ready(vec![])
        }
        "stop_batch" => b.stopping = b.busy,
        "open_output" => {
            return if b.folder.is_dir()
                && local(&b.folder)
                && std::process::Command::new(
                    PathBuf::from(std::env::var_os("SystemRoot").unwrap()).join("explorer.exe"),
                )
                .arg(&b.folder)
                .spawn()
                .is_ok()
            {
                json!({"ok":true})
            } else {
                error("Pasta indisponível.")
            }
        }
        "start_batch" => return start(&mut b, args, false),
        _ => return error("Comando desconhecido."),
    }
    b.status()
}
pub fn flash(path: PathBuf) -> Result<(), String> {
    let state = select(vec![path]);
    if let Some(e) = state["error"].as_str() {
        return Err(e.into());
    }
    let state = start(&mut lock(), &[json!(3), json!(true), json!(false)], true);
    if let Some(e) = state["error"].as_str() {
        return Err(e.into());
    }
    while busy() {
        thread::sleep(Duration::from_millis(100))
    }
    let b = lock();
    if b.rows[0]["status"] == "done" {
        Ok(())
    } else {
        Err(b.rows[0]["info"]
            .as_str()
            .unwrap_or("Falha na ampliação")
            .into())
    }
}
#[derive(Clone, Copy)]
struct Settings {
    scale: u32,
    fast: bool,
    overwrite: bool,
    repair: bool,
    flash: bool,
}
fn start(b: &mut Batch, args: &[Value], flash: bool) -> Value {
    if b.busy || b.files.is_empty() {
        return error("Confira a seleção e aguarde o fim do lote.");
    }
    let arg = |i: usize| args.get(i).unwrap_or(&Value::Null);
    let (Some(scale @ (2 | 3)), Some(fast), Some(overwrite)) =
        (arg(0).as_u64(), arg(1).as_bool(), arg(2).as_bool())
    else {
        return error("Opções de ampliação inválidas.");
    };
    let scale = scale as u32;
    let repair = arg(4).as_bool().unwrap_or(false);
    let retry = arg(3).as_i64();
    let repeat = arg(5).as_i64();
    if (!arg(3).is_null() && retry.is_none())
        || (!arg(5).is_null() && repeat.is_none())
        || (!arg(4).is_null() && !arg(4).is_boolean())
    {
        return error("Opções inválidas.");
    }
    if let Some(i) = repeat {
        if overwrite
            || retry.is_some()
            || repair
            || b.protected.is_empty()
            || (i != -1 && !b.protected.contains_key(&(i as usize)))
        {
            return error("Confira a seleção e ative as cópias para repetir.");
        }
    }
    if let Some(i) = retry {
        if Some(overwrite) != b.overwrite {
            return error("Para retomar, mantenha o destino do lote anterior.");
        }
        if i != -1
            && b.rows
                .get(i as usize)
                .is_none_or(|r| r["status"] != "error")
        {
            return error("A fila mudou. Confira a seleção.");
        }
    } else if repair {
        return error("Selecione uma falha para tentar de novo.");
    }
    if repair && !b.rows.iter().any(|r| r["repair"].is_string()) {
        return error("O modo leve não se aplica a esta falha.");
    }
    let mut folder = b.files[0].parent().unwrap().to_owned();
    if !overwrite && !flash {
        folder.push("upscaled");
        if (!folder.exists() && fs::create_dir(&folder).is_err())
            || !folder.is_dir()
            || !local(&folder)
        {
            return error("Pasta upscaled indisponível.");
        }
    }
    let mut allowed = HashMap::new();
    for (i, row) in b.rows.iter_mut().enumerate() {
        if let Some(n) = repeat {
            if n != -1 && n != i as i64 {
                continue;
            }
            let Some(hash) = b.protected.get(&i) else {
                continue;
            };
            allowed.insert(i, hash.clone());
        }
        if let Some(n) = retry {
            if row["status"] == "done"
                || row["status"] == "protected"
                || (row["status"] == "error"
                    && ((n != -1 && n != i as i64) || (repair && !row["repair"].is_string())))
            {
                continue;
            }
        }
        b.protected.remove(&i);
        b.errors.remove(&i);
        *row = fresh(&b.files[i]);
        row["status"] = json!("waiting");
    }
    if retry.is_none() {
        b.elapsed = 0.
    }
    b.options = format!(
        "{scale}× | {} | {} | {} arquivo(s){}",
        if fast { "Rápido" } else { "Normal" },
        if overwrite { "Substituir" } else { "Cópias" },
        b.files.len(),
        if repair { " | Modo leve" } else { "" }
    );
    b.overwrite = Some(overwrite);
    b.previous = Value::Null;
    b.folder = folder;
    b.busy = true;
    b.stopping = false;
    let settings = Settings {
        scale,
        fast,
        overwrite,
        repair,
        flash,
    };
    if thread::Builder::new().spawn(move||{
 let t=Instant::now();
 let failed=std::panic::catch_unwind(||process(settings,allowed)).is_err();
 let mut b=lock();
 if failed{for row in &mut b.rows{if row["status"]=="running"||row["status"]=="waiting"{row["status"]=json!("skipped");row["info"]=json!("Pendente")}}
 b.errors.insert(usize::MAX,"Falha interna. Retome a fila.".into());}
 b.elapsed+=t.elapsed().as_secs_f64();b.busy=false;b.stopping=false;b.started=None;
 if !b.pending.is_empty()&&b.rows.iter().all(|r|r["status"]=="done"||r["status"]=="protected"){
 let previous=json!({"done":b.rows.iter().filter(|r|r["status"]=="done").count(),"count":b.files.len(),"error":""});
 let folder=b.folder.clone();let pending=std::mem::take(&mut b.pending);b.ready(pending);b.folder=folder;b.previous=previous;
 }
 }).is_err(){b.busy=false;return error("Não foi possível iniciar o lote.")}
    b.status()
}

const HISTORY: &str =
    "Não foi possível conferir o histórico local. Confira o arquivo e a pasta de dados.";
fn db() -> Result<Connection, String> {
    let base = crate::profile().join("ampliacao");
    fs::create_dir_all(&base).map_err(|_| HISTORY)?;
    let file = base.join("resultados.sqlite3");
    if !local(&base) || !local(base.parent().unwrap()) || (file.exists() && !local(&file)) {
        return Err(HISTORY.into());
    }
    let c = Connection::open(file).map_err(|_| HISTORY)?;
    c.execute_batch("PRAGMA trusted_schema=OFF;CREATE TABLE IF NOT EXISTS resultados(destino BLOB PRIMARY KEY,entrada BLOB,saida BLOB,escala INTEGER,rapido INTEGER,largura INTEGER,altura INTEGER);CREATE INDEX IF NOT EXISTS por_saida ON resultados(saida); CREATE INDEX IF NOT EXISTS por_entrada ON resultados(entrada);").map_err(|_|HISTORY)?;
    Ok(c)
}
fn digest(path: &Path) -> Result<Vec<u8>, String> {
    if !local(path) {
        return Err("Arquivo indisponível ou redirecionado.".into());
    }
    let mut f = fs::File::open(path)
        .map_err(|_| "Arquivo bloqueado. Feche o programa que o está usando.")?;
    let mut h = Sha256::new();
    std::io::copy(&mut f, &mut h).map_err(|_| "Falha na leitura.")?;
    Ok(h.finalize().to_vec())
}
fn dims(path: &Path) -> Option<(u32, u32)> {
    image::ImageReader::open(path)
        .ok()?
        .with_guessed_format()
        .ok()?
        .into_dimensions()
        .ok()
}
fn check(
    c: &Connection,
    src: &Path,
    dest: &Path,
    input: &[u8],
    s: Settings,
    (w, h): (u32, u32),
) -> rusqlite::Result<Option<&'static str>> {
    if c.query_row(
        "SELECT EXISTS(SELECT 1 FROM resultados WHERE saida=?)",
        [input],
        |r| r.get::<_, bool>(0),
    )? {
        return Ok(Some("Já ampliada"));
    }
    let known = |p: &Path| {
        c.query_row(
            "SELECT EXISTS(SELECT 1 FROM resultados WHERE destino=?)",
            [key(p)],
            |r| r.get::<_, bool>(0),
        )
    };
    if src
        .parent()
        .and_then(Path::file_name)
        .is_some_and(|x| x.eq_ignore_ascii_case("upscaled"))
        && !known(src)?
    {
        if let Some(up) = src.parent().and_then(Path::parent) {
            let orig = up.join(src.file_name().unwrap());
            if local(&orig)
                && dims(&orig).is_some_and(|(x, y)| {
                    [2, 3]
                        .iter()
                        .any(|&n| Some(w) == x.checked_mul(n) && Some(h) == y.checked_mul(n))
                })
            {
                return Ok(Some("Possível ampliação"));
            }
        }
    }
    if src == dest {
        return Ok(None);
    }
    let (tw, th) = (w.saturating_mul(s.scale), h.saturating_mul(s.scale));
    if local(dest) && !known(dest)? && dims(dest) == Some((tw, th)) {
        return Ok(Some("Possível cópia"));
    }
    let mut st=c.prepare("SELECT destino,saida FROM resultados WHERE entrada=? AND escala=? AND rapido=? AND largura=? AND altura=?")?;
    let matches = st
        .query_map(params![input, s.scale, s.fast, tw, th], |r| {
            Ok((r.get::<_, Vec<u8>>(0)?, r.get::<_, Vec<u8>>(1)?))
        })?
        .collect::<rusqlite::Result<HashMap<_, _>>>()?;
    if !matches.is_empty() {
        if let Ok(files) = dest.parent().unwrap().read_dir() {
            for file in files.flatten() {
                let path = file.path();
                if let Some(expected) = matches.get(&key(&path)) {
                    if path.is_file() && digest(&path).as_ref().ok() == Some(expected) {
                        return Ok(Some("Cópia pronta"));
                    }
                }
            }
        }
    }
    Ok(None)
}
fn transient(msg: &str) -> bool {
    matches!(
        msg,
        "Pouca memória RAM"
            | "Pouca memória de vídeo"
            | "Aguarde a GPU esfriar"
            | "Upscale já em uso"
            | "Arquivo bloqueado. Feche o programa que o está usando."
    )
}
fn pause(msg: &str) -> bool {
    (transient(msg) && !msg.starts_with("Arquivo"))
        || matches!(
            msg,
            "Falha no teste Vulkan"
                | "Tempo limite da GPU"
                | "Falha na ampliação"
                | "Pouco espaço em disco"
                | "Motor ou modelo ausente"
                | "Confira a instalação do motor"
                | "Proteção do motor indisponível"
                | "Trava redirecionada"
        )
}
fn process(s: Settings, allowed: HashMap<usize, Vec<u8>>) {
    let (files, folder) = {
        let b = lock();
        (b.files.clone(), b.folder.clone())
    };
    for (i, src) in files.iter().enumerate() {
        let t = Instant::now();
        {
            let mut b = lock();
            if b.rows[i]["status"] != "waiting" {
                continue;
            }
            if b.stopping {
                b.rows[i]["status"] = json!("skipped");
                b.rows[i]["info"] = json!("Pendente");
                continue;
            }
            b.rows[i]["status"] = json!("running");
            b.rows[i]["info"] = json!("Leitura");
            b.started = Some(t);
        }
        let mut details = String::from("Formato desconhecido");
        let result = one(src, &folder, s, i, allowed.get(&i), &mut details);
        let mut b = lock();
        b.started = None;
        let elapsed = t.elapsed().as_secs_f64();
        let mut row = fresh(src);
        row["elapsed"] = json!(elapsed);
        match result {
            Ok(Outcome::Protected(reason, hash)) => {
                row["status"] = json!("protected");
                row["info"] = json!(reason);
                b.protected.insert(i, hash);
            }
            Ok(Outcome::Done(path, msg)) => {
                row["status"] = json!("done");
                row["info"] = json!(msg);
                row["output"] = json!(path.file_name().unwrap().to_string_lossy());
            }
            Err(msg) => {
                if pause(&msg) {
                    b.stopping = true
                }
                let tip = match msg.as_str() {
                    "Pouco espaço em disco" => {
                        "Libere espaço na unidade de destino e retome a fila."
                    }
                    "Motor ou modelo ausente" | "Confira a instalação do motor" => {
                        "Verifique os arquivos do motor antes de retomar."
                    }
                    m if transient(m)
                        || matches!(
                            m,
                            "Falha no teste Vulkan" | "Tempo limite da GPU" | "Falha na ampliação"
                        ) =>
                    {
                        let tip = "Tente novamente em modo leve após liberar recursos.";
                        row["repair"] = json!(tip);
                        tip
                    }
                    _ => "",
                };
                let stage = b.rows[i]["info"].as_str().unwrap_or("").to_owned();
                b.errors.insert(
                    i,
                    format!(
                        "Item {} | {details} | {stage} | {elapsed:.2}s | {msg}\n{tip}",
                        i + 1
                    ),
                );
                row["status"] = json!("error");
                row["info"] = json!(msg);
            }
        }
        b.rows[i] = row;
    }
}
enum Outcome {
    Protected(&'static str, Vec<u8>),
    Done(PathBuf, String),
}
fn one(
    src: &Path,
    folder: &Path,
    s: Settings,
    i: usize,
    allowed: Option<&Vec<u8>>,
    details: &mut String,
) -> Result<Outcome, String> {
    if !local(src) || !local(folder) {
        return Err("Arquivo ou pasta redirecionada.".into());
    }
    let reader = image::ImageReader::open(src)
        .map_err(|_| "Arquivo bloqueado. Feche o programa que o está usando.")?
        .with_guessed_format()
        .map_err(|_| "Falha na leitura.")?;
    let (name, suffix) = match reader.format() {
        Some(image::ImageFormat::Jpeg) => ("JPEG", "jpg"),
        Some(image::ImageFormat::Png) => ("PNG", "png"),
        Some(image::ImageFormat::WebP) => ("WEBP", "webp"),
        _ => return Err("Formato não reconhecido. Escolha JPG, PNG ou WebP.".into()),
    };
    let (w, h) = reader
        .into_dimensions()
        .map_err(|_| "Imagem inválida ou incompleta. Baixe outra cópia.")?;
    let ext = src.extension().and_then(|s| s.to_str()).unwrap_or("");
    let corrected = !(suffix.eq_ignore_ascii_case(ext)
        || (suffix == "jpg" && ext.eq_ignore_ascii_case("jpeg")));
    let ext = if corrected { suffix } else { ext };
    *details = format!(
        "{name} | {w}×{h}{}",
        if corrected {
            " | Extensão corrigida"
        } else {
            ""
        }
    );
    let stem = src.file_stem().unwrap().to_string_lossy();
    let mut dest = folder.join(src.file_name().unwrap()).with_extension(ext);
    if s.flash {
        dest = folder.join(format!("{stem}_3x.{ext}"));
        if dest.symlink_metadata().is_ok() {
            return Err("A cópia com sufixo _3x já existe. Nenhum arquivo foi substituído.".into());
        }
    }
    let progress = |text: &str| {
        let mut b = lock();
        let row = &mut b.rows[i];
        if let Ok(n) = text.trim_end_matches('%').parse::<u32>() {
            row["info"] = json!("Ampliando…");
            row["progress"] = json!(n.min(99))
        } else {
            row["info"] = json!(text);
            row["progress"] = if text == "Salvando…" {
                json!(99)
            } else {
                Value::Null
            }
        }
    };
    progress("Verificação de cópias");
    let input = digest(src)?;
    if allowed.is_some_and(|x| *x != input) {
        return Err("A imagem mudou. Selecione o arquivo novamente.".into());
    }
    let c = db()?;
    if allowed.is_none() {
        if let Some(reason) = check(&c, src, &dest, &input, s, (w, h)).map_err(|_| HISTORY)? {
            return Ok(Outcome::Protected(reason, input));
        }
    }
    let replace = s.overwrite && dest == src;
    if !replace && !s.flash {
        let mut n = 1;
        while dest.symlink_metadata().is_ok() {
            n += 1;
            dest = folder.join(format!("{stem} ({n}).{ext}"));
        }
    }
    let work = tempfile::Builder::new()
        .prefix(".tucano-rust-")
        .tempdir_in(folder)
        .map_err(|_| "Sem permissão para criar temporários na pasta de destino.")?;
    let tmp = work.path().join(format!("resultado.{ext}"));
    let start = Instant::now();
    let (ow, oh) = loop {
        match crate::engine::run(src, &tmp, s.scale, s.fast, s.repair, progress) {
            Err(e)
                if s.repair
                    && transient(&e)
                    && start.elapsed().as_secs() < 30
                    && !lock().stopping =>
            {
                progress("Aguardando recursos…");
                thread::sleep(Duration::from_secs(2));
                if lock().stopping {
                    return Err(e);
                }
            }
            other => break other?,
        }
    };
    if w.checked_mul(s.scale) != Some(ow)
        || h.checked_mul(s.scale) != Some(oh)
        || dims(&tmp) != Some((ow, oh))
    {
        return Err("Dimensões de saída incorretas.".into());
    }
    if !local(folder) || digest(src)? != input {
        return Err("A imagem mudou. Selecione o arquivo novamente.".into());
    }
    let output = digest(&tmp)?;
    if replace {
        fs::rename(&tmp, &dest)
            .map_err(|_| "Falha ao substituir o original. Confira as permissões.")?
    } else {
        use std::os::windows::ffi::OsStrExt;
        let wide = |p: &Path| {
            p.as_os_str()
                .encode_wide()
                .chain(Some(0))
                .collect::<Vec<_>>()
        };
        // MoveFileW refuses to replace a destination created after the collision check.
        if unsafe {
            windows_sys::Win32::Storage::FileSystem::MoveFileW(
                wide(&tmp).as_ptr(),
                wide(&dest).as_ptr(),
            )
        } == 0
        {
            return Err("Falha ao salvar. Verifique se a cópia já existe.".into());
        }
    }
    let mut message = format!("{ow} × {oh}");
    if corrected {
        message = format!("{name} · {message}")
    }
    if c.execute(
        "INSERT OR REPLACE INTO resultados VALUES(?,?,?,?,?,?,?)",
        params![key(&dest), input, output, s.scale, s.fast, ow, oh],
    )
    .is_err()
    {
        message.push_str(" · Histórico não salvo")
    }
    Ok(Outcome::Done(dest, message))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn resume_and_repeat_defenses() {
        let mut b = Batch::default();
        b.ready(vec![PathBuf::from(r"C:\teste\foto.png")]);
        b.rows[0]["status"] = json!("done");
        b.overwrite = Some(false);
        assert!(start(
            &mut b,
            &[json!(3), json!(true), json!(false), json!(0)],
            false
        )["error"]
            .is_string());
        b.protected.insert(0, vec![1]);
        assert!(start(
            &mut b,
            &[
                json!(3),
                json!(true),
                json!(true),
                Value::Null,
                json!(false),
                json!(0)
            ],
            false
        )["error"]
            .is_string());
        assert!(!b.busy);
    }
    #[test]
    fn history_hashes_and_dimensions() {
        let tmp = tempfile::tempdir().unwrap();
        let src = tmp.path().join("test.png");
        let dest = tmp.path().join("out.png");
        image::RgbImage::new(2, 2).save(&src).unwrap();
        image::RgbImage::new(6, 6).save(&dest).unwrap();
        let c = Connection::open_in_memory().unwrap();
        c.execute_batch("CREATE TABLE resultados(destino BLOB PRIMARY KEY,entrada BLOB,saida BLOB,escala INTEGER,rapido INTEGER,largura INTEGER,altura INTEGER);").unwrap();
        let s = Settings {
            scale: 3,
            fast: true,
            overwrite: false,
            repair: false,
            flash: false,
        };
        let hash = digest(&src).unwrap();
        assert_eq!(
            check(&c, &src, &dest, &hash, s, (2, 2)).unwrap(),
            Some("Possível cópia")
        );
        let output = digest(&dest).unwrap();
        c.execute(
            "INSERT INTO resultados VALUES(?,?,?,3,1,6,6)",
            params![key(&dest), hash, output],
        )
        .unwrap();
        assert_eq!(
            check(&c, &src, &dest, &hash, s, (2, 2)).unwrap(),
            Some("Cópia pronta")
        );
        assert_eq!(
            check(&c, &dest, &dest, &output, s, (6, 6)).unwrap(),
            Some("Já ampliada")
        );
        fs::remove_file(&dest).unwrap();
        assert_eq!(check(&c, &src, &dest, &hash, s, (2, 2)).unwrap(), None);
    }
}
