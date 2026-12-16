import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import ampliar
import upscale_interativo as motor
import temporarios as tmp


class TestProtecao(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.base = Path(pasta.name)
        self.src = self.base/'arte.png'
        Image.new('RGB',(12,16),'blue').save(self.src)
        cache = patch.object(motor.gpu,'pasta',return_value=self.base/'cache')
        cache.start()
        self.addCleanup(cache.stop)

    def test_alteracao_externa(self):
        def mudar(config, src, dest, size, informar):
            Image.new('RGB',(36,48),'green').save(dest)
            Image.new('RGB',(12,16),'red').save(src)
            os.utime(src, (1000,1000))
        with patch.object(motor.gpu,'processar',side_effect=mudar):
            ok,_=motor.upscale_one(self.src,self.src,3,fast=True)
        self.assertFalse(ok)
        with Image.open(self.src) as im:
            self.assertEqual(im.getpixel((0,0)),(255,0,0))

    def test_colisao_de_copia(self):
        destino=self.base/'copia.png'
        def concorrente(config,src,out,size,informar):
            self.assertFalse(destino.exists())
            destino.write_bytes(b'externo')
            Image.new('RGB',(36,48),'blue').save(out)
        with patch.object(motor.gpu,'processar',side_effect=concorrente):
            with self.assertRaises(FileExistsError):
                motor.upscale_one(self.src,destino,3,fast=True)
        self.assertEqual(destino.read_bytes(),b'externo')

    def test_animacao(self):
        original = self.base/'anim.webp'
        Image.new('RGB',(12,16),'red').save(original,save_all=True,append_images=[Image.new('RGB',(12,16),'blue')])
        with self.assertRaises(ValueError):
            motor.upscale_one(original,original,2,fast=True)

    def test_recupera_somente_temporarios_proprios(self):
        externo=self.base/'_up_usuario'
        externo.mkdir()
        with tmp.sessao(self.base,'motor') as ativo:
            (ativo/'previsao.png').write_bytes(b'ativo')
            tmp.recuperar(self.base,'motor')
            self.assertTrue((ativo/'previsao.png').is_file())
        self.assertFalse(ativo.exists())
        self.assertTrue(externo.is_dir())
        self.assertTrue(self.src.exists())

    def test_falha_remove_parcial(self):
        def falhar(config,src,out,size,informar):
            out.write_bytes(b'parcial')
            raise motor.gpu.Pausa('teste')
        with patch.object(motor.gpu,'processar',side_effect=falhar):
            with self.assertRaises(motor.gpu.Pausa):
                motor.upscale_one(self.src,self.base/'copia.png',3,fast=True)
        self.assertEqual({p.name for p in self.base.iterdir()},{'arte.png','cache'})

    def test_recuperacao_apos_queda(self):
        import subprocess, sys
        codigo = """
import os, sys
from pathlib import Path
import ampliar, temporarios
base = Path(sys.argv[1])
with temporarios.sessao(base, 'motor') as pasta:
    (pasta/'previsao.png').write_bytes(b'interrompido')
    os._exit(19)
"""
        filho = subprocess.run([sys.executable,'-B','-c',codigo,str(self.base)],
                               cwd=Path(__file__).parent, timeout=15,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        self.assertEqual(filho.returncode,19)
        self.assertEqual(len(list(self.base.glob('.designbr-motor-*'))),1)
        tmp.recuperar(self.base,'motor')
        self.assertEqual(list(self.base.iterdir()),[self.src])

    def test_arquivo_alheio(self):
        with tmp.sessao(self.base,'motor') as pasta:
            estranho = pasta/'meu-arquivo.txt'
            estranho.write_bytes(b'usuario')
        self.assertEqual(estranho.read_bytes(),b'usuario')

    def test_perfil_da_janela(self):
        with tmp.sessao(self.base,'webview') as pasta:
            dados=pasta/'EBWebView'/'Default'
            dados.mkdir(parents=True)
            (dados/'cache').write_bytes(b'anonimo')
        self.assertFalse(pasta.exists())

    def test_encerramento_forcado(self):
        import subprocess, sys, psutil
        codigo = """
import subprocess,sys,os
import ampliar
with subprocess.Popen([sys.executable,'-c','import time;time.sleep(15)'],stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
    with ampliar.gpu.vincular(proc):
        print(proc.pid,flush=True)
        os._exit(21)
"""
        pai = subprocess.run([sys.executable,'-B','-c',codigo],cwd=Path(__file__).parent,
                             creationflags=subprocess.CREATE_NO_WINDOW,
                             capture_output=True,timeout=20)
        self.assertEqual(pai.returncode,21,pai.stderr)
        try:
            psutil.Process(int(pai.stdout)).wait(timeout=3)
        except psutil.NoSuchProcess:
            pass

    def test_motor_alterado_nao_executa(self):
        gpu=motor.gpu
        pasta = self.base/'motor'
        (pasta/'models').mkdir(parents=True)
        exe=pasta/motor.REALESRGAN_EXE.name
        exe.write_bytes(b'invalido')
        for ext in ('.bin','.param'):
            (pasta/'models'/('realesr-animevideov3-x2'+ext)).touch()
        with self.assertRaisesRegex(gpu.Pausa, 'instalação'):
            gpu.Motor(exe,pasta/'models',True,2).assinatura('teste')
