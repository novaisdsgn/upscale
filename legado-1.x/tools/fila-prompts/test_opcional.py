import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

M=runpy.run_path(str(Path(__file__).with_name('fila_flow.pyw')))


class TestOpcional(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)

    def criar(self):
        api=M['Api'](perfil=self.base)
        self.addCleanup(api._encerrar)
        return api

    def test_desativado_sem_abrir_dados(self):
        api=self.criar()
        self.assertFalse(api.prompts_ativos())
        self.assertIsNone(api._store)
        for nome,args in [('data',()),('save',(None,'x','y')),('connect',()),('send',(1,)),
                          ('delete_history',([1],True)),('remove',(1,)),('reuse',(1,)),('details',(1,))]:
            self.assertIn('error',getattr(api,nome)(*args))
        self.assertFalse(list(self.base.iterdir()))
        self.assertFalse(api.batch_status()['busy'])

    def test_arrastar_origem_nativa_e_uso_unico(self):
        api=self.criar()
        paths=[self.base/'arte 1.jpg',self.base/'ilustração.png']
        for p in paths: p.write_bytes(b'arquivo')
        self.assertIn('error',api.accept_drop(str(paths[0])))
        token=api._receber_arquivos([str(p) for p in paths])
        self.assertNotIn(str(self.base),token)
        selection=api.accept_drop(token)
        self.assertEqual([r['name'] for r in selection['rows']],[p.name for p in paths])
        self.assertFalse(selection['busy'])
        self.assertIn('error',api.accept_drop(token))
        for bad in (['relativa.png'],[str(paths[0]),str(self.base/'arquivo.txt')],[],[str(paths[0])]*1001):
            self.assertIn('error',api.accept_drop(api._receber_arquivos(bad)))
            self.assertEqual(selection,api.batch_status())

    def test_arrastar_enquanto_amplia(self):
        api=self.criar()
        item=self.base/'próximo.png'
        item.touch()
        api._batch.busy=True
        token=api._receber_arquivos([str(item)])
        self.assertEqual(api.accept_drop(token)['next_count'],1)
        self.assertEqual(api._batch.pending,[item])
        api._batch.busy=False

    def test_lembrar_sem_perder_fila_ou_resultado(self):
        api=self.criar()
        api._batch.rows=[dict(name='a',status='done')]
        self.assertIn('error',api.definir_prompts('true'))
        self.assertTrue(api.definir_prompts(True)['ok'])
        self.assertEqual(api.data()['queue'],[])
        self.assertTrue(api.save(None,'Teste','texto')['ok'])
        outra=self.criar()
        self.assertTrue(outra.prompts_ativos())
        self.assertEqual(outra.data()['queue'][0]['body'],'texto')
        self.assertTrue(api.definir_prompts(False)['ok'])
        self.assertIsNone(api._store)
        self.assertIn('error',outra.data())
        self.assertFalse(self.criar().prompts_ativos())
        self.assertTrue(api.definir_prompts(True)['ok'])
        self.assertEqual(api.data()['queue'][0]['body'],'texto')
        self.assertEqual(api.batch_status()['rows'][0]['status'],'done')

    def test_perfis_separados(self):
        api=self.criar()
        api.definir_prompts(True)
        api.save(None,'Dono','pessoal')
        amigo=M['Api'](perfil=self.base/'amigo')
        self.addCleanup(amigo._encerrar)
        self.assertFalse(amigo.prompts_ativos())
        amigo.definir_prompts(True)
        self.assertFalse(amigo.data()['queue'])
        self.assertFalse(amigo.data()['history'])
