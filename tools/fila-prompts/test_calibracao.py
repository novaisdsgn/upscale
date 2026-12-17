import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import ampliar
import upscale_adaptativo as gpu


class Protecao(unittest.TestCase):
    def test_ajuste(self):
        self.assertEqual(gpu.plano(4096, False), [0,128,64,32])
        self.assertEqual(gpu.plano(410, False), [64,32])
        self.assertEqual(gpu.plano(410, True), [96,64,32])
        self.assertEqual(gpu.plano(None, False), [0,64,32])
        with self.assertRaises(gpu.Pausa):
            gpu.plano(75, True)

    def test_recursos(self):
        for ram, disco in [(500, 5000), (6000, 20)]:
            with self.assertRaises(gpu.Pausa):
                gpu.verificar(2000, 2500, 4, ram, disco)
        gpu.verificar(2000, 2500, 4, 6000, 5000)

    def test_bloqueio(self):
        with tempfile.TemporaryDirectory() as td:
            with gpu.exclusivo(Path(td)):
                with self.assertRaises(gpu.Pausa):
                    with gpu.exclusivo(Path(td)):
                        self.fail()

    def test_queda_e_cache(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = base / 'entrada.png'
            Image.new('RGB', (12,15), 'green').save(src)
            out = base / 'saida.png'
            calls = []
            def run(config, origem, destino, bloco, limite, informar=None):
                calls.append(bloco)
                if bloco == 0:
                    return False
                with Image.open(origem) as img:
                    img.resize((img.width*3,img.height*3)).save(destino)
                return True
            with patch.object(gpu, 'pasta', return_value=base), patch.object(gpu, 'hardware', return_value=('gpu1', 4096)), patch.object(gpu, 'executar', side_effect=run):
                for i in range(2):
                    ampliar.upscale_one(src,base/f'saida{i}.png',3,fast=True)
                self.assertEqual(calls, [0,128,128,128])
                with patch.object(gpu,'hardware',return_value=('gpu2',4096)):
                    ampliar.upscale_one(src,out,3,fast=True)
                self.assertEqual(calls[-3:], [0,128,128])

    def test_original_intacto(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            src=base/'arte.png'
            Image.new('RGB',(13,12),'purple').save(src)
            antes=src.read_bytes()
            with patch.object(gpu,'pasta',return_value=base), patch.object(gpu,'hardware',return_value=('placa',4096)), patch.object(gpu,'executar',return_value=False):
                with self.assertRaises(gpu.Pausa):
                    ampliar.upscale_one(src,src,2,fast=True)
            self.assertEqual(antes,src.read_bytes())
            self.assertFalse(list(base.glob('_up_*')))

    def test_excesso_de_temperatura(self):
        leitura = gpu.subprocess.CompletedProcess([],0,stdout=b'5000, 89')
        with patch.object(Path,'is_file',return_value=True), patch.object(gpu.subprocess,'run',return_value=leitura):
            with self.assertRaisesRegex(gpu.Pausa,'esfriar'):
                gpu.memoria_video([('NVIDIA', 'abc','driver')])

    def test_percentual_motor(self):
        for trecho,n in [(b'placa\r\n1,39%\r\n46,10%\r\n',46),
                         (b'21.09%\n23.',21),(b'100.00%\r\n',99),
                         (b'erros 64% gpu\n',None),(b'GPU 1030',None)]:
            self.assertEqual(gpu.percentual(trecho),n)

    def test_motor_sem_progresso(self):
        from unittest.mock import Mock
        proc = Mock()
        proc.poll.return_value = None
        proc.wait.side_effect = [gpu.subprocess.TimeoutExpired([],0.5),0]
        with tempfile.TemporaryFile() as log, patch.object(gpu.time,'monotonic',side_effect=[0,91]), patch.object(gpu.psutil,'virtual_memory',return_value=Mock(available=2048*gpu.MIB)):
            with self.assertRaisesRegex(gpu.Pausa,'Tempo limite'):
                gpu.vigiar(proc,log,600)
        proc.kill.assert_called_once()

    def test_erro_de_recursos_interrompe_o_lote(self):
        import time
        with tempfile.TemporaryDirectory() as td:
            arquivos = [Path(td)/f'{i}.jpg' for i in range(3)]
            for p in arquivos:
                Image.new('RGB',(20,20),'blue').save(p)
            b = ampliar.Batch()
            b.load(arquivos)
            with patch.object(ampliar,'REALESRGAN_EXE',arquivos[0]), patch.object(ampliar,'MODELS_DIR'), patch.object(ampliar,'upscale_one',side_effect=gpu.Pausa('Pouca memória RAM')) as motor:
                b.start(3,True,False)
                for _ in range(100):
                    if not b.status()['busy']:
                        break
                    time.sleep(.01)
                self.assertEqual(motor.call_count,1)
            self.assertEqual([r['status'] for r in b.rows],['error','skipped','skipped'])
            self.assertEqual(b.rows[0]['info'],'Pouca memória RAM')
            self.assertFalse(list((Path(td)/'upscaled').iterdir()))

    def test_reparo_bloco_minimo_sem_alterar_perfil(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = base/'arte.png'
            Image.new('RGB',(13,12),'purple').save(src)
            def run(config, origem, destino, bloco, limite, informar=None):
                self.assertEqual(bloco,32)
                with Image.open(origem) as img:
                    img.resize((img.width*3,img.height*3)).save(destino)
                return True
            with patch.object(gpu,'pasta',return_value=base), patch.object(gpu,'hardware',return_value=('placa',4096)), patch.object(gpu,'executar',side_effect=run) as motor:
                ampliar.upscale_one(src,base/'saida.png',3,fast=True,economico=True)
                self.assertEqual(motor.call_count,2)
                self.assertFalse(list(base.glob('*.json')))
                with patch.object(gpu,'hardware',return_value=('placa',50)):
                    with self.assertRaisesRegex(gpu.Pausa,'Pouca memória de vídeo'):
                        ampliar.upscale_one(src,base/'sem.png',3,fast=True,economico=True)
                self.assertEqual(motor.call_count,2)

    def test_carga_adaptativa_e_pico_de_memoria(self):
        motor = gpu.Motor(None,None,True,3)
        def plano(tamanho):
            return gpu.preparar_recursos(motor,tamanho,Path.cwd(),lambda _:None,False)[1]
        with patch.object(gpu,'recursos'),patch.object(gpu.time,'sleep') as sleep:
            with patch.object(gpu,'hardware',side_effect=[('gpu',90),('gpu',2048)]):
                self.assertEqual(plano((832,1248)),[32])
                sleep.assert_called_once_with(2)
            with patch.object(gpu,'hardware',return_value=('gpu',87)) as ler:
                with self.assertRaises(gpu.Pausa):
                    plano((832,1248))
                self.assertEqual(ler.call_count,2)
            with patch.object(gpu,'hardware',return_value=('gpu',2048)):
                self.assertEqual(plano((832,1248)),[0,128,64,32])
                self.assertEqual(plano((2000,2000)),[64,32])
                self.assertEqual(plano((3000,3000)),[32])
