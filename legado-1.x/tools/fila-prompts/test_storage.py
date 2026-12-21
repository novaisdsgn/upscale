import sqlite3
import unittest
from storage import Store


class TestHistory(unittest.TestCase):
    def setUp(self):
        self.s = Store(':memory:')
        self.addCleanup(self.s.close)
        self.db = self.s.db
        self.db.execute("INSERT INTO settings VALUES('imported_json','1')")
        self.db.commit()
        self.s.migrate()
        self.a = self.s.active()
        self.s.add('Teste', "Uma frase com 'aspas'")
        self.send()
        self.b = self.s.start_round('Segunda', [dict(title='2',body='texto')])
        self.send()
        self.current = self.s.start_round('Atual', [dict(title='3',body='novo')])
        self.send()
        self.before = self.s.snapshot()

    def send(self):
        self.s.sent(self.db.execute('SELECT * FROM prompts WHERE queued=1').fetchone(), 'teste')

    def test_single_and_all(self):
        self.s.delete_archived([self.a], False)
        self.assertEqual([self.b], [r['id'] for r in self.s.snapshot()['history']])
        self.assertTrue(self.s.details(self.b)[0]['sent_at'])
        self.s.delete_archived([self.b], True)
        self.assertEqual(self.s.snapshot(), dict(self.before, history=[]))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM history').fetchone()[0], 1)
        self.assertFalse(self.db.execute('PRAGMA foreign_key_check').fetchall())

    def test_reject_invalid_and_stale(self):
        for ids in ([], [0], [True], ['1 OR 1=1'], [self.current], [self.a,self.b], [self.a,self.a]):
            with self.assertRaises(ValueError):
                self.s.delete_archived(ids,False)
        self.assertEqual(self.before,self.s.snapshot())
        self.s.start_round('Chegou', [dict(title='4',body='outra')])
        with self.assertRaises(ValueError):
            self.s.delete_archived([self.a,self.b],True)
        self.assertEqual(len(self.s.snapshot()['history']),3)

    def test_rollback(self):
        self.db.execute("CREATE TRIGGER falha BEFORE DELETE ON rounds BEGIN SELECT RAISE(ABORT,'teste'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.s.delete_archived([self.a,self.b],True)
        self.assertEqual(self.before,self.s.snapshot())

    def test_migrate_twice(self):
        self.db.commit()
        self.s.migrate()
        self.assertEqual(self.before,self.s.snapshot())

