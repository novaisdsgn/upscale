//! Explorer can start one process per image. Collect file names in a local
//! transaction scoped to this directory. Never accept executable parameters.
use rusqlite::{params, Connection, TransactionBehavior};
use sha2::{Digest, Sha256};
use std::{
    path::{Path, PathBuf},
    thread,
    time::{Duration, SystemTime},
};
fn now() -> i64 {
    SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as i64
}
pub fn collect(path: &Path) -> Result<Vec<PathBuf>, String> {
    if !path.is_absolute() || !path.is_file() {
        return Err("Selecione uma imagem local.".into());
    }
    let folder = path.parent().ok_or("Pasta inválida")?;
    let name = path
        .file_name()
        .and_then(|s| s.to_str())
        .ok_or("Nome inválido")?;
    let key = format!(
        "{:x}",
        Sha256::digest(folder.as_os_str().as_encoded_bytes())
    );
    let task = || -> rusqlite::Result<Vec<PathBuf>> {
        let mut db = Connection::open(tucano::profile().join("menu.sqlite"))?;
        db.busy_timeout(Duration::from_secs(15))?;
        db.execute_batch("PRAGMA secure_delete=ON;CREATE TABLE IF NOT EXISTS pending (dir TEXT,name TEXT,t INTEGER,UNIQUE(dir,name))")?;
        db.execute(
            "DELETE FROM pending WHERE t<? OR t>?",
            params![now() - 30000, now() + 30000],
        )?;
        db.execute(
            "INSERT OR REPLACE INTO pending VALUES(?,?,?)",
            params![key, name, now()],
        )?;
        loop {
            thread::sleep(Duration::from_millis(650));
            let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
            let last: Option<i64> =
                tx.query_row("SELECT MAX(t) FROM pending WHERE dir=?", [&key], |r| {
                    r.get(0)
                })?;
            let Some(last) = last else { return Ok(vec![]) };
            if (0..600).contains(&(now() - last)) {
                continue;
            }
            let names = tx
                .prepare("SELECT name FROM pending WHERE dir=? ORDER BY rowid")?
                .query_map([&key], |r| r.get::<_, String>(0))?
                .collect::<Result<Vec<_>, _>>()?;
            tx.execute("DELETE FROM pending WHERE dir=?", [&key])?;
            tx.commit()?;
            return Ok(names
                .into_iter()
                .filter(|s| Path::new(s).file_name() == Some(s.as_ref()))
                .map(|s| folder.join(s))
                .collect());
        }
    };
    task().map_err(|_| "Não foi possível juntar a seleção.".into())
}
