use rusqlite::{params_from_iter, types::Value, Connection, OpenFlags};
use std::{
    fs,
    os::windows::fs::MetadataExt,
    path::{Path, PathBuf},
};
type R<T> = Result<T, Box<dyn std::error::Error>>;
fn exists(p: &Path) -> R<bool> {
    match fs::symlink_metadata(p) {
        Ok(m) if m.file_attributes() & 1024 != 0 => Err("Redirecionamento".into()),
        Ok(_) => Ok(true),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(false),
        Err(e) => Err(e.into()),
    }
}
fn read(path: &Path) -> R<Connection> {
    for suffix in ["-wal", "-shm", "-journal"] {
        let mut p = path.as_os_str().to_owned();
        p.push(suffix);
        exists(Path::new(&p))?;
    }
    let c = Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)?;
    c.execute_batch("PRAGMA trusted_schema=OFF; BEGIN;")?;
    if c.query_row("PRAGMA quick_check", [], |r| r.get::<_, String>(0))? != "ok" {
        return Err("Banco inválido".into());
    }
    Ok(c)
}
fn copy_rows(
    src: &Connection,
    dst: &Connection,
    table: &str,
    columns: &str,
    insert: &str,
) -> R<()> {
    let kind: String = src.query_row(
        "SELECT type FROM sqlite_master WHERE name=?",
        [table],
        |r| r.get(0),
    )?;
    if kind != "table" {
        return Err("Tipo inválido".into());
    }
    let mut q = src.prepare(&format!("SELECT {columns} FROM {table}"))?;
    let mut out = dst.prepare(insert)?;
    let n = q.column_count();
    let mut rows = q.query([])?;
    while let Some(row) = rows.next()? {
        let v = (0..n)
            .map(|i| row.get::<_, Value>(i))
            .collect::<Result<Vec<_>, _>>()?;
        out.execute(params_from_iter(v))?;
    }
    Ok(())
}
pub fn run(light: bool) -> R<()> {
    migrate(
        &PathBuf::from(std::env::var_os("LOCALAPPDATA").ok_or("Perfil")?),
        light,
    )
}
fn migrate(root: &Path, light: bool) -> R<()> {
    let old = root.join("TucanoUpscale");
    let new = root.join("TucanoPrincipal");
    exists(root)?;
    if exists(&new)? {
        if exists(&new.join("migrado"))? && fs::read(new.join("migrado"))? == b"1" {
            return Ok(());
        }
        return Err("Perfil já existe".into());
    }
    for sub in ["", "prompts", "prompts/app", "ampliacao"] {
        exists(&old.join(sub))?;
    }
    let temp = tempfile::Builder::new()
        .prefix(".tucano-migracao-")
        .tempdir_in(root)?;
    let stage = temp.path();
    let folder = old.join("prompts/app");
    let queue = folder.join("prompts.sqlite3");
    let d = stage.join("prompts");
    fs::create_dir(&d)?;
    if exists(&queue)? {
        let src = read(&queue)?;
        let db = crate::prompts::open_in(&d)?;
        db.execute_batch("BEGIN; DELETE FROM rounds;")?;
        copy_rows(
            &src,
            &db,
            "rounds",
            "id,title,created_at",
            "INSERT INTO rounds VALUES(?,?,?)",
        )?;
        copy_rows(
            &src,
            &db,
            "prompts",
            "id,title,body,round_id,queued",
            "INSERT INTO prompts VALUES(?,?,?,?,?)",
        )?;
        copy_rows(
            &src,
            &db,
            "history",
            "id,prompt_id,body,sent_at",
            "INSERT INTO history VALUES(?,?,?,?)",
        )?;
        copy_rows(
            &src,
            &db,
            "imports",
            "key,digest,round_id",
            "INSERT INTO imports VALUES(?,?,?)",
        )?;
        let active: String = src.query_row(
            "SELECT value FROM settings WHERE key='active_round'",
            [],
            |r| r.get(0),
        )?;
        if db.execute(
            "INSERT INTO active_import SELECT id FROM rounds WHERE id=?",
            [active.parse::<i64>()?],
        )? != 1
        {
            return Err("Fila inválida".into());
        }
        db.execute_batch("COMMIT;")?;
    } else if exists(&folder.join("fila.json"))? {
        return Err("Fila antiga".into());
    }
    if exists(&folder.join("ativo"))? {
        fs::write(d.join("ativo"), b"1")?;
    }
    let history = old.join("ampliacao/resultados.sqlite3");
    if exists(&history)? {
        let source = read(&history)?;
        fs::create_dir(stage.join("ampliacao"))?;
        let dest = Connection::open(stage.join("ampliacao/resultados.sqlite3"))?;
        dest.execute_batch("BEGIN; CREATE TABLE resultados(destino BLOB PRIMARY KEY,entrada BLOB,saida BLOB,escala INTEGER,rapido INTEGER,largura INTEGER,altura INTEGER);")?;
        copy_rows(
            &source,
            &dest,
            "resultados",
            "destino,entrada,saida,escala,rapido,largura,altura",
            "INSERT INTO resultados VALUES(?,?,?,?,?,?,?)",
        )?;
        dest.execute_batch("COMMIT;")?;
    }
    fs::write(stage.join("tema"), if light { "light" } else { "dark" })?;
    fs::write(stage.join("migrado"), b"1")?;
    fs::rename(stage, new)?;
    Ok(())
}
