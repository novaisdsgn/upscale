import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from menu_upscale import receber


class TestMenu(unittest.TestCase):
    def test_selecao_windows(self):
        raiz = Path(__file__).resolve().parents[2] / '_TRABALHO_DesignBR'
        if not raiz.exists():
            raiz.mkdir()
            self.addCleanup(raiz.rmdir)
        raiz = raiz / 'rev_menu'
        if not raiz.exists():
            raiz.mkdir()
            self.addCleanup(raiz.rmdir)
        with tempfile.TemporaryDirectory(dir=raiz) as pasta:
            tmp = Path(pasta)
            outro = tmp / 'outra'
            outro.mkdir()
            files = [tmp / nome for nome in ('Arte & céu.jpg', 'Foto 2.PNG', 'A.webp', 'B.jpeg')]
            files.append(outro / 'Nova.jpg')
            for p in files:
                p.touch()
            with patch('menu_upscale.abrir') as abrir:
                with ThreadPoolExecutor(8) as pool:
                    list(pool.map(lambda p: receber(p, tmp/'test.db'), files + [files[0], tmp/'a.psd']))
                lotes = [set(call.args[0]) for call in abrir.call_args_list]
                self.assertCountEqual(lotes, [set(files[:4]), {files[4]}])

                self.assertFalse((tmp/'test.db').exists())

    def test_nomes_injetados(self):
        from menu_upscale import validar_nome
        for nome in ['../../fora.jpg', r'D:\fora.png', r'..\ataque.jpg',
                     'nome:fluxo.png', 'outro.psd', 'NUL.jpg', '', r'\\pc\pasta\a.jpg']:
            self.assertFalse(validar_nome(nome))
        self.assertTrue(validar_nome('Arte 2 (3) & 50%.PNG'))

    def test_limite_explicito_e_sessoes(self):
        import menu_upscale as m
        import uuid
        chave = 'Local' + chr(92) + 'DesignBRTeste.' + uuid.uuid4().hex
        with patch.object(m, 'CAPACIDADE', 32):
            with self.assertRaisesRegex(ValueError, 'Divida o lote'):
                m.agrupar('a'*50 + '.jpg', chave)
        with ThreadPoolExecutor(2) as pool:
            grupos = list(pool.map(m.agrupar, ['A.png','B.jpg'], [chave, chave+'.outro']))
        self.assertEqual(grupos, [['A.png'], ['B.jpg']])
        self.assertEqual(m.agrupar('C.jpg', chave), ['C.jpg'])
