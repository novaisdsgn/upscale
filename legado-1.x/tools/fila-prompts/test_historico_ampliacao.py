import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from ampliar import Batch
import historico_ampliacao as hist


class Protecao(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / "arte.png"
        Image.new("RGB",(21,17),"green").save(self.src)
        self.out = self.base / "upscaled" / self.src.name
        self.calls = []

        def motor(src, dest, scale, **kwargs):
            self.calls.append(src)
            with Image.open(src) as img:
                result = img.resize((img.width*scale,img.height*scale))
            result.save(dest)
            return True, "ok"

        for p in [patch.dict(os.environ,LOCALAPPDATA=tmp.name),
                  patch('ampliar.REALESRGAN_EXE',self.src),patch('ampliar.MODELS_DIR'),
                  patch('ampliar.upscale_one', side_effect=motor),
                  patch('ampliar.threading.Thread.start',lambda t:t.run())]:
            p.start()
            self.addCleanup(p.stop)

    def start(self, path=None, scale=2, fast=True, overwrite=False):
        self.job = Batch()
        self.job.load([path or self.src])
        return self.job.start(scale,fast,overwrite)['rows'][0]

    def test_reabrir_e_repetir(self):
        self.start()
        before = self.out.read_bytes()
        self.assertEqual(self.start()['info'],'Cópia pronta')
        self.assertEqual(len(self.calls),1)
        self.assertIn('error', self.job.start(2,True,True,repeat=0))
        self.assertEqual(self.job.start(2,True,False,repeat=0)['rows'][0]['status'],'done')
        self.assertEqual(before,self.out.read_bytes())
        self.assertTrue(self.out.with_name("arte (2).png").is_file())

    def test_ampliar_de_novo_apos_renomear(self):
        self.start()
        renamed = self.out.rename(self.base/'outro.png')
        self.assertEqual(self.start(renamed)['info'],'Já ampliada')
        self.job.start(3,True,False,repeat=-1)
        with Image.open(self.out.parent / renamed.name) as final:
            self.assertEqual(final.size,(126,102))
        with Image.open(renamed) as original:
            self.assertEqual(original.size,(42,34))

    def test_conteudo_ou_parametros_diferentes(self):
        self.start()
        self.assertEqual(self.start(scale=3)['status'],'done')
        self.assertEqual(self.start(fast=False)['status'],'done')
        self.out.write_bytes(b'bad')
        self.assertEqual(self.start()['status'],'done')
        Image.new('RGB',(21,17),'red').save(self.src)
        self.assertEqual(self.start()['status'],'done')

    def test_lote_misto(self):
        self.start()
        other=self.base/'b.png'
        Image.new('RGB',(21,17),'blue').save(other)
        self.job.load([self.src,other])
        rows=self.job.start(2,True,False)['rows']
        self.assertEqual([r['status'] for r in rows],['protected','done'])
        self.job.start(2,True,False,repeat=-1)
        self.assertEqual(self.calls,[self.src,other,self.src])

    def test_copia_antiga_e_troca_antes_de_confirmar(self):
        self.out.parent.mkdir()
        Image.new('RGB',(42,34),'green').save(self.out)
        self.assertEqual(self.start()['info'],'Possível cópia')
        self.assertEqual(self.start(self.out)['info'],'Possível ampliação')
        Image.new('RGB',(42,34),'yellow').save(self.out)
        self.assertEqual(self.job.start(2,True,False,repeat=0)['rows'][0]['status'],'error')
        self.assertFalse(self.calls)

    def test_substituicao_e_retomada(self):
        self.start(overwrite=True)
        self.assertEqual(self.start(overwrite=True)['status'],'protected')
        self.job.start(2,True,False,repeat=0)
        with Image.open(self.src) as im:
            self.assertEqual(im.size,(42,34))
        with Image.open(self.out) as im:
            self.assertEqual(im.size,(84,68))
