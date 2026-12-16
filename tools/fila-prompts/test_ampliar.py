import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from ampliar import Batch


class TestBatch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.files = [self.folder / f'prévia {n}.png' for n in range(2)]
        for path in self.files:
            Image.new('RGB',(32,32),'orange').save(path)
        self.job = Batch()
        self.job.load(self.files)
        valid = patch('ampliar.REALESRGAN_EXE',self.files[0])
        models = patch('ampliar.MODELS_DIR')
        for item in [valid,models]:
            item.start()
            self.addCleanup(item.stop)

    def wait(self):
        for _ in range(200):
            if not self.job.status()['busy']:
                return
            time.sleep(.01)
        self.fail('Lote não finalizou.')

    def test_paths_and_options(self):
        with self.assertRaises(ValueError):
            self.job.load([__file__])
        for args in [(0,True,False),('2',True,False),(2,True,'False'), (3,1,True)]:
            self.assertIn('error',self.job.start(*args))

    def test_picker_cancel_failure_and_retry(self):
        before = self.job.status()
        def cancel():
            self.assertIn('error',self.job.select(lambda: self.files))
            self.assertIn('error',self.job.start(3,True,False))
            return None
        self.assertEqual(before,self.job.select(cancel))
        def fail():
            raise RuntimeError('dialog')
        with self.assertRaises(RuntimeError):
            self.job.select(fail)
        self.assertEqual(before,self.job.status())
        result=self.job.select(lambda: self.files[:1])
        self.assertEqual([self.files[0].name],[row['name'] for row in result['rows']])

    def test_cancel_and_duplicate(self):
        gate = threading.Event()
        entering = threading.Event()
        def mock(src,dest,scale,fast,informar):
            entering.set()
            gate.wait(1)
            dest.write_bytes(b'test')
            return True,'ok'
        with patch('ampliar.upscale_one',side_effect=mock):
            self.job.start(3,True,False)
            self.assertTrue(entering.wait(1))
            self.assertIn('error',self.job.start(3,True,False))
            self.job.stop()
            gate.set()
            self.wait()
        self.assertEqual(['done','skipped'],[x['status'] for x in self.job.rows])
        self.assertIn('elapsed',self.job.rows[0])
        self.assertNotIn('elapsed',self.job.rows[1])

    def test_elapsed_per_image_and_total(self):
        with patch('ampliar.perf_counter',side_effect=[10,11,13.5,14,20,20.5]), \
             patch('ampliar.upscale_one',side_effect=[(True,'ok'),(False,'error')]):
            self.job.start(2,True,False)
            self.wait()
        result=self.job.status()
        self.assertEqual([2.5,6],[row['elapsed'] for row in result['rows']])
        self.assertEqual(10.5,result['elapsed'])
        self.job.load(self.files)
        self.assertIsNone(self.job.status()['elapsed'])
        self.assertTrue(all('elapsed' not in row for row in self.job.rows))

    def test_result_lasts_until_another_selection_or_window_close(self):
        with patch('ampliar.upscale_one',return_value=(True,'ok')):
            self.job.start(3,True,False)
            self.wait()
        completed=self.job.status()
        self.assertEqual(['done','done'],[row['status'] for row in completed['rows']])
        self.assertEqual(completed,self.job.select(lambda: None))
        self.assertIn('error',self.job.select(lambda: [__file__]))
        self.assertEqual(completed,self.job.status())
        self.assertEqual([],Batch().status()['rows'])
        selected=self.job.select(lambda: self.files[:1])
        self.assertEqual(['ready'],[row['status'] for row in selected['rows']])
        self.assertIsNone(selected['elapsed'])
        self.assertFalse(selected['folder'])

    def test_proxima_durante_ampliacao(self):
        gate, entered = threading.Event(), threading.Event()
        self.job.load(self.files[:1])
        def motor(src, dest, scale, fast, informar):
            informar(43)
            entered.set()
            gate.wait(3)
            return True, 'ok'
        with patch('ampliar.upscale_one', side_effect=motor) as run:
            self.job.start(3,False,False)
            try:
                self.assertTrue(entered.wait(1))
                current = self.job.select(lambda: self.files[1:])
                self.assertEqual(current['next_count'],1)
                self.assertEqual(current['rows'][0]['progress'],43)
                self.assertGreaterEqual(current['rows'][0]['elapsed'],0)
                self.assertEqual(self.job.files,self.files[:1])
                self.assertIn('error',self.job.start(2,True,False))
                self.assertEqual(self.job.select(lambda: None)['next_count'],1)
                self.assertIn('error',self.job.select(lambda: [__file__]))
            finally:
                gate.set()
                self.wait()
            self.assertEqual(run.call_count,1)
            self.assertEqual(self.job.files,self.files[1:])
            self.assertEqual(self.job.rows[0]['status'],'ready')
            self.assertEqual(self.job.status()['previous']['done'],1)

    def test_failure_continues_and_existing_copy_survives(self):
        dest = self.folder/'upscaled'
        dest.mkdir()
        old = dest/self.files[0].name
        old.write_bytes(b'original')
        with patch('ampliar.upscale_one', side_effect=[OSError(),(False,'error')]) as fn:
            self.job.start(2,False,False)
            self.wait()
            self.assertEqual(2,fn.call_count)
        self.assertEqual([old],list(dest.iterdir()))
        self.assertEqual(b'original',old.read_bytes())

    def test_formato_pelo_conteudo(self):
        for name,fmt,extension in [('33.jpg','PNG','.png'),('foto.png','WEBP','.webp'),
                                   ('sem_nome','JPEG','.jpg'),('arte.dados','PNG','.png')]:
            with self.subTest(name=name):
                src=self.folder/name
                Image.new('RGB',(17,13),'blue').save(src,format=fmt)
                self.job.load([src])
                with patch('ampliar.upscale_one',return_value=(True,'ok')) as motor:
                    self.job.start(2,True,False)
                    self.wait()
                    self.assertEqual(motor.call_args.args[1].suffix,extension)
                    self.assertEqual(self.job.rows[0]['output'],src.with_suffix(extension).name)

    def test_troca_nao_sobrescreve(self):
        src=self.folder/'33.jpg'
        Image.new('RGBA',(8,8),'red').save(src,format='PNG')
        src.with_suffix('.png').write_bytes(b'original')
        self.job.load([src])
        with patch('ampliar.upscale_one',return_value=(True,'ok')) as motor:
            self.job.start(3,True,True)
            self.wait()
            self.assertEqual(motor.call_args.args[1],self.folder/'33 (2).png')

    def test_diagnostico_por_arquivo(self):
        paths=[]
        for i,data in enumerate([b'',b'GIF89a'+bytes(20),b'\xff\xd8\xff',b'nao identificado']):
            p=self.folder/f'erro{i}.jpg'
            p.write_bytes(data)
            paths.append(p)
        self.job.load(paths)
        self.job.start(2,True,False)
        self.wait()
        for row,cause in zip(self.job.rows,['vazio','GIF','JPEG','identificar']):
            self.assertIn(cause,row['info'])
            self.assertEqual(row['status'],'error')
        report=self.job.status()['report']
        self.assertNotIn(str(self.folder),report)
        self.assertNotIn('erro0.jpg',report)
        self.assertIn('Falhas registradas: 4',report)

    def test_erro_imprevisto_nao_expoe_caminho(self):
        with patch('ampliar.upscale_one',side_effect=RuntimeError(str(self.files[0]))):
            self.job.start(2,True,False)
            self.wait()
        report=self.job.status()['report']
        self.assertIn('RuntimeError',report)
        self.assertNotIn(str(self.files[0]),report)
