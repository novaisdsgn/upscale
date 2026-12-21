import json
import sqlite3
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent


def valid_id(value):
    return type(value) is int and 0 < value <= 2**53 - 1


class Store:
    def __init__(self, path):
        self._legacy = None if str(path) == ':memory:' else Path(path).resolve().with_name('fila.json')
        self.db = sqlite3.connect(path, timeout=10, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA trusted_schema=OFF")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS rounds(
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS prompts(
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, queued INTEGER NOT NULL DEFAULT 1,
            round_id INTEGER REFERENCES rounds(id));
        CREATE TABLE IF NOT EXISTS history(
            id INTEGER PRIMARY KEY, prompt_id INTEGER REFERENCES prompts(id),
            title TEXT NOT NULL, body TEXT NOT NULL, sent_at TEXT NOT NULL, destination TEXT NOT NULL,
            round_id INTEGER REFERENCES rounds(id));
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS imports(
            key TEXT PRIMARY KEY, digest TEXT NOT NULL,
            round_id INTEGER NOT NULL REFERENCES rounds(id) ON DELETE CASCADE);
        """)

    def active(self):
        row = self.db.execute("SELECT value FROM settings WHERE key='active_round'").fetchone()
        return int(row[0]) if row else None

    def migrate(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            # Legacy installs predate grouping by round.
            if 'round_id' not in {x[1] for x in self.db.execute('PRAGMA table_info(prompts)')}:
                self.db.execute("ALTER TABLE prompts ADD COLUMN round_id INTEGER REFERENCES rounds(id)")
            if 'round_id' not in {x[1] for x in self.db.execute('PRAGMA table_info(history)')}:
                self.db.execute("ALTER TABLE history ADD COLUMN round_id INTEGER REFERENCES rounds(id)")
            if self.active() is None:
                rid = self.db.execute("INSERT INTO rounds(title) VALUES('Meus prompts')").lastrowid
                self.db.execute("INSERT INTO settings VALUES('active_round',?)", (str(rid),))
            if not self.db.execute("SELECT 1 FROM settings WHERE key='imported_json'").fetchone():
                path = self._legacy
                if path and path.is_file() and not self.db.execute('SELECT 1 FROM prompts LIMIT 1').fetchone():
                    for item in json.loads(path.read_text(encoding='utf-8-sig')):
                        self.db.execute("INSERT INTO prompts(title,body) VALUES(?,?)", (item['title'],item['prompt']))
                self.db.execute("INSERT INTO settings VALUES('imported_json','1')")
            self.db.execute("UPDATE prompts SET round_id=? WHERE round_id IS NULL", (self.active(),))
            self.db.execute("""UPDATE history SET round_id=COALESCE(
                (SELECT round_id FROM prompts p WHERE p.id=history.prompt_id),?)
                WHERE round_id IS NULL""", (self.active(),))

    def add(self, title, body):
        with self.db:
            return self.db.execute("INSERT INTO prompts(title,body,round_id) VALUES(?,?,?)",
                                   (title,body,self.active())).lastrowid

    def revision(self):
        # data_version observa outras conexões, total_changes observa a própria.
        return f"{self.db.execute('PRAGMA data_version').fetchone()[0]}-{self.db.total_changes}"

    def start_round(self, title, items, *, within_transaction=False):
        if not items:
            raise ValueError('A rodada precisa de prompts.')
        with nullcontext() if within_transaction else self.db:
            self.db.execute('UPDATE prompts SET queued=0')
            rid = self.db.execute('INSERT INTO rounds(title) VALUES(?)',(title,)).lastrowid
            self.db.executemany('INSERT INTO prompts(title,body,round_id) VALUES(?,?,?)',
                                [(a['title'],a['body'],rid) for a in items])
            self.db.execute("INSERT OR REPLACE INTO settings VALUES('active_round',?)",(str(rid),))
        return rid

    def snapshot(self, *, with_revision=False):
        # Only fetch archived bodies when a round is opened.
        with self.db:
            self.db.execute("BEGIN")
            active = self.active()
            title = self.db.execute("SELECT title FROM rounds WHERE id=?", (active,)).fetchone()[0]
            queue = [dict(x) for x in self.db.execute("""
                SELECT p.id,p.title,p.body,COUNT(h.id) sends FROM prompts p
                LEFT JOIN history h ON h.prompt_id=p.id
                WHERE p.queued=1 AND p.round_id=? GROUP BY p.id ORDER BY p.id""", (active,))]
            history = [dict(x) for x in self.db.execute("""
                SELECT r.id,r.title,r.created_at,COUNT(DISTINCT p.id) total,
                       COUNT(DISTINCT h.prompt_id) sent FROM rounds r
                LEFT JOIN prompts p ON r.id=p.round_id
                LEFT JOIN history h ON h.prompt_id=p.id
                WHERE r.id<>? GROUP BY r.id ORDER BY r.id DESC""", (active,))]
            state = dict(queue=queue,history=history,title=title,active=active)
            if with_revision:
                state['revision'] = self.revision()
            return state

    def details(self, rid):
        if not valid_id(rid) or rid == self.active():
            raise ValueError('Rodada indisponível.')
        items = [dict(x) for x in self.db.execute("""
            SELECT p.title,COALESCE(h.body,p.body) body,h.sent_at
            FROM prompts p LEFT JOIN history h ON h.id=(
                SELECT MAX(id) FROM history WHERE prompt_id=p.id)
            WHERE p.round_id=? ORDER BY p.id""", (rid,))]
        if not items:
            raise ValueError('Esta rodada não tem prompts disponíveis.')
        return items

    def delete_archived(self, ids, clear_all):
        if (type(clear_all) is not bool or not isinstance(ids, list) or not ids
                or not all(valid_id(i) for i in ids) or len(set(ids)) != len(ids)
                or (not clear_all and len(ids) != 1)):
            raise ValueError('Seleção inválida.')
        with self.db:
            # Recheck under the write lock, including changes from a second instance.
            self.db.execute("BEGIN IMMEDIATE")
            active = self.active()
            existing = {r[0] for r in self.db.execute('SELECT id FROM rounds')}
            archived = existing - {active}
            if (active not in existing or not set(ids) <= archived
                    or (clear_all and set(ids) != archived)):
                raise ValueError('A lista mudou. Confira o histórico novamente.')
            targets = [(i,) for i in ids]
            self.db.executemany("DELETE FROM history WHERE round_id=?", targets)
            self.db.executemany("DELETE FROM prompts WHERE round_id=? AND queued=0", targets)
            self.db.executemany("DELETE FROM rounds WHERE id=?", targets)

    def sent(self, item, destination):
        with self.db:
            self.db.execute("""INSERT INTO history(prompt_id,title,body,sent_at,destination,round_id)
                            VALUES(?,?,?,?,?,?)""",
                            (item['id'],item['title'],item['body'],datetime.now().astimezone().isoformat(timespec='seconds'),destination,item['round_id']))

    def close(self):
        self.db.close()
