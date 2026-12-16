import io
import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

Api = runpy.run_path(str(Path(__file__).with_name('fila_flow.pyw')))['Api']


class TestImport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        env = patch.dict(os.environ, LOCALAPPDATA=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.api = Api()
        self.addCleanup(self.api._encerrar)

    def cli(self, args, text=''):
        import automacao
        return automacao.execute(args, io.BytesIO(text.encode()))

    def test_off(self):
        self.assertEqual(self.api.queue_revision(), '')
        self.assertIn('error', self.api.preview_prompts('teste', False))
        self.assertIn('error', self.api.import_prompts('a', False, '', ''))
        self.assertFalse(self.cli(['status'])['prompts_enabled'])
        with self.assertRaises(PermissionError):
            self.cli(['prompts','add','--file','-'], 'não gravar')
        self.assertFalse(list(self.base.iterdir()))

    def test_lote(self):
        self.api.definir_prompts(True)
        raw = '# Ação\r\nCorpo\n\nSegundo parágrafo\n# B\nOutro\n# C\nOutro  '
        p = self.api.preview_prompts(raw, False)
        self.assertEqual((p['count'],p['duplicates']), (2,1))
        self.assertEqual(self.api.data()['queue'], [])
        result = self.api.import_prompts(raw, False, '', p['revision'])
        self.assertEqual(result['count'], 2)
        self.assertEqual(self.api.data()['queue'][0]['body'], 'Corpo\n\nSegundo parágrafo')
        self.assertEqual(self.api.preview_prompts(raw, False)['count'], 0)
        self.assertIn('error', self.api.import_prompts(raw,True,'X',p['revision']))
        self.assertEqual(self.api.preview_prompts(raw, True)['count'], 2)

    def test_concorrencia(self):
        self.api.definir_prompts(True)
        rev = self.api.data()['revision']
        self.cli(['prompts','add','--file','-'], 'Único\n# subtítulo interno')
        self.assertNotEqual(self.api.queue_revision(),rev)
        self.assertIn('error',self.api.import_prompts('texto',True,'',rev))
        self.assertEqual(self.api.data()['queue'][0]['title'],'Único')

    def test_json(self):
        self.api.definir_prompts(True)
        self.api.save(None,'A','Anterior')
        args=['prompts','add','--file','-','--format','json','--new-round','Rodada B','--request-id','abc']
        raw=json.dumps([{'title':'Título','prompt':'# manter este texto'}, {'body':'Parágrafo'}])
        self.assertEqual(self.cli(args+['--dry-run'], raw)['count'],2)
        self.assertEqual(len(self.api.data()['queue']),1)
        self.assertEqual(self.cli(args,raw)['count'],2)
        self.assertTrue(self.cli(args,raw)['replayed'])
        self.assertEqual(len(self.api.data()['history']),1)
        self.assertEqual(self.api.data()['title'],'Rodada B')
        with self.assertRaises(ValueError):
            self.cli(args, '[{"body":"modificado"}]')
        self.assertNotIn('body',self.cli(['prompts','list'])['items'][0])

    def test_invalido(self):
        self.api.definir_prompts(True)
        for raw in ['# A\nok\n# B\n', '   ', 'x\0', 'x'*200001, '#   \ntexto', '# a\nx\n'*501]:
            self.assertIn('error', self.api.preview_prompts(raw,False))
        with self.assertRaises(ValueError):
            self.cli(['prompts','add','--file','-','--format','json'], '[{"body":"a"},{"body":8}]')
        self.assertFalse(self.api.data()['queue'])
