import inspect
import tempfile
import runpy
from pathlib import Path
from unittest import TestCase, mock
import envio_windows

M = runpy.run_path(str(Path(__file__).with_name('fila_flow.pyw')))


class TestFilaSegura(TestCase):
    def setUp(self):
        perfil = tempfile.TemporaryDirectory()
        self.addCleanup(perfil.cleanup)
        self.api = M['Api'](':memory:',perfil=perfil.name)
        self.assertTrue(self.api.definir_prompts(True)['ok'])
        self.addCleanup(self.api._encerrar)

    def test_limpar_imagens_sem_apagar_arquivos_ou_prompts(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'original.jpg'
            p.write_bytes(b'original')
            out=Path(d)/'upscaled'
            out.mkdir()
            (out/p.name).write_bytes(b'pronta')
            batch=self.api._batch
            batch.load([p])
            batch.pending=[p]
            batch.report='Falha'
            batch.folder=out
            token=self.api._receber_arquivos([p])
            for field in ('busy','selecting'):
                setattr(batch,field,True)
                self.assertIn('error',self.api.clear_batch())
                self.assertEqual(batch.files,[p])
                setattr(batch,field,False)
            state=self.api.clear_batch()
            self.assertEqual(state['rows'],[])
            self.assertFalse(state['folder'])
            self.assertNotIn('report',state)
            self.assertNotIn('next_count',state)
            self.assertIn('error',self.api.accept_drop(token))
            self.assertTrue(self.api.prompts_ativos())
            self.assertEqual(p.read_bytes(),b'original')
            self.assertEqual((out/p.name).read_bytes(),b'pronta')
            batch.load([p])
            self.assertEqual(len(batch.status()['rows']),1)

    def test_tema_local(self):
        self.assertIn('data-theme="light"',M['_pagina'](True))
        self.assertNotIn('<html lang="pt-BR" data-theme="light">',M['_pagina']())
        reg=M['winreg']
        with mock.patch.object(reg,'CreateKey') as create, mock.patch.object(reg,'SetValueEx') as write:
            self.assertFalse(self.api.definir_tema("false"))
            create.assert_not_called()
            self.assertTrue(self.api.definir_tema(True))
            self.assertEqual(write.call_args.args[-1],1)
            self.assertTrue(self.api.definir_tema(False))
            self.assertEqual(write.call_args.args[-1],0)
            write.side_effect=PermissionError()
            self.assertFalse(self.api.definir_tema(True))
        with mock.patch.object(reg,'OpenKey'),mock.patch.object(reg,'QueryValueEx') as read:
            read.return_value=(1,reg.REG_DWORD)
            self.assertTrue(M['_tema_claro']())
            read.side_effect=FileNotFoundError()
            self.assertFalse(M['_tema_claro']())

    def test_ponte_local(self):
        html = M['_pagina']()
        self.assertNotIn('defer src=', html)
        self.assertNotIn('href="fila.css"', html)
        self.assertIn("default-src 'none'", html)
        self.assertLess(html.index('id="utab"'), html.index('function selectTab'))
        self.assertLess(html.index('function selectTab'), html.index('function updateBatch'))
        funcoes = {f.__name__: f for f in M['_funcoes'](self.api)}
        self.assertEqual(list(inspect.getfullargspec(funcoes['save']).args),['id','title','body'])
        self.assertNotIn('_restore_target',funcoes)
        self.assertEqual(len(funcoes),25)
        self.assertEqual(list(inspect.signature(funcoes['definir_tema']).parameters),['claro'])
        self.assertEqual(list(inspect.signature(funcoes['clear_batch']).parameters),[])
        self.assertNotIn('_receber_arquivos',funcoes)
        self.assertEqual(list(inspect.signature(funcoes['accept_drop']).parameters),['token'])
        self.assertEqual(list(inspect.signature(funcoes['open_licenses']).parameters),[])
        self.assertIn('Sobre e licenças',html)
        self.assertTrue({'queue_revision','preview_prompts','import_prompts'} <= set(funcoes))
        self.assertTrue(funcoes['save'](None,"Teste","<b>texto</b>")['ok'])
        self.assertEqual(funcoes['data']()['queue'][-1]['body'], '<b>texto</b>')

    def test_fechar_durante_lote(self):
        self.api._batch.busy=True
        self.api._fechar()
        self.assertTrue(self.api._batch.stopping)
        self.api._batch.busy=False
        with mock.patch.object(self.api._batch,'start') as start:
            self.assertIn('error',self.api.start_batch(3,True,True))
            start.assert_not_called()

    def test_fluxo_alvo(self):
        with mock.patch.object(envio_windows.win,'GetWindowText',return_value='Stack Overflow - Firefox'), \
                mock.patch.object(envio_windows.win,'IsWindow',return_value=True), \
                mock.patch.object(envio_windows.win32process,'GetWindowThreadProcessId',return_value=(1,2)), \
                mock.patch.object(envio_windows.psutil,'Process') as processo:
            processo.return_value.name.return_value='firefox.exe'
            self.assertFalse(envio_windows.browser(1))
            envio_windows.win.GetWindowText.return_value='Flow - Projeto - Firefox'
            self.assertTrue(envio_windows.browser(1))

    def test_selecao_inativa(self):
        self.api._store.add('antes','prompt antigo')
        self.api._store.start_round('nova',[dict(title='depois',body='prompt atual')])
        self.api._store.db.execute('UPDATE prompts SET queued=1 WHERE id=1')
        self.api.target=(1,0,0)
        with mock.patch.dict(self.api.send.__globals__,browser=lambda h:True,paste=mock.Mock()) :
            self.assertIn('error',self.api.send(1))
            self.api.send.__globals__['paste'].assert_not_called()
