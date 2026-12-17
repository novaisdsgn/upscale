import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from ampliar import Batch
from menu_selecao import selecionar


class TestSelecao(unittest.TestCase):
    def test_menu_instalado_tem_prioridade(self):
        import menu_selecao as menu
        with patch.object(menu, 'get_value', side_effect=lambda k,n='': 'instalado' if n=='InstallLocation' else None), patch.object(menu, 'set_value') as gravar:
            with self.assertRaisesRegex(RuntimeError,'instalado'):
                menu.registrar()
            gravar.assert_not_called()

    def test_ampliar_direto(self):
        import runpy
        direto = runpy.run_path(str(Path(__file__).with_name('fila_flow.pyw')))['ampliar_direto']
        imagem = str(Path(__file__).with_name('ação & espaço.jpg'))
        with patch('ampliar.Batch') as classe:
            for arquivos in ([], [imagem, imagem], ['relativa.png'], [imagem+'.psd']):
                with self.assertRaises(ValueError):
                    direto(arquivos)
            classe.assert_not_called()
            lote = classe.return_value
            lote.start.return_value = {'busy':True}
            lote.status.return_value = {'busy':False,'rows':[{'status':'done'}]}
            direto([imagem])
            classe.assert_called_once_with(direto=True)
            lote.load.assert_called_once_with([imagem])
            lote.start.assert_called_once_with(3,True,False)
            lote.start.return_value = {'busy':False,'rows':[{'status':'protected','info':'Já ampliada'}]}
            with self.assertRaisesRegex(ValueError,'Já ampliada'):
                direto([imagem])

    def test_direto_preserva_destino(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/'arte.png'
            Image.new('RGB',(12,14)).save(src)
            original = src.read_bytes()
            dest = src.with_name('arte_3x.png')
            dest.write_bytes(b'preservar')
            lote = Batch(direto=True)
            lote.load([src])
            with patch('ampliar.REALESRGAN_EXE',src), patch('ampliar.MODELS_DIR'), patch('ampliar.threading.Thread.start',lambda t:t.run()), patch('ampliar.upscale_one') as motor:
                estado = lote.start(3,True,False)
                self.assertEqual(estado['rows'][0]['status'],'error')
                motor.assert_not_called()
            self.assertEqual(dest.read_bytes(),b'preservar')
            self.assertEqual(src.read_bytes(),original)
            self.assertEqual(len(list(src.parent.iterdir())),2)

    def test_menu_pasta(self):
        from menu_upscale import imagens_da_pasta
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/'upscaled').mkdir()
            (root/'upscaled'/'copia.png').touch()
            (root/'arquivo.psd').touch()
            fotos = [root/f'ação {i:03}.JPG' for i in range(183)]
            for foto in fotos:
                foto.touch()
            self.assertEqual(imagens_da_pasta(root), fotos)
            with self.assertRaises(ValueError):
                imagens_da_pasta(Path('relativa'))

    def test_lote_inteiro_e_sequencial(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            files = [folder / f"ação & teste {i}.jpg" for i in range(183)]
            image = Image.new("RGB", (8, 8))
            for f in files:
                image.save(f)
            batch = Batch()
            batch.load(selecionar(files + files[:10]))
            self.assertEqual(files, batch.files)
            self.assertEqual(len(batch.status()['rows']), 183)
            seen = []
            def motor(src, dest, scale, fast, informar):
                seen.append(src)
                self.assertEqual(1, sum(r['status']=='running' for r in batch.rows))
                return True, 'ok'
            with patch('ampliar.upscale_one', side_effect=motor), \
                    patch('ampliar.REALESRGAN_EXE', files[0]), \
                    patch('ampliar.MODELS_DIR'), \
                    patch('ampliar.threading.Thread.start', lambda t: t.run()):
                batch.start(2, True, False)
            self.assertEqual(files, seen)
            self.assertTrue(all(r['status']=='done' for r in batch.rows))

    def test_nao_carregar_parte_da_selecao(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/'1.png'
            f.touch()
            for paths in ([], [f, f.parent / 'ausente.jpg'], [f, f.parent / 'x.psd'],
                          [f, f.parent.parent/'2.png'], [Path('relativo.png')]):
                with self.assertRaises(ValueError):
                    selecionar(paths)

    def test_retomar_sem_repetir_seis_e_respeitar_memoria(self):
        import ampliar
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp)/f"{i}.png" for i in range(183)]
            for f in files:
                Image.new("RGB",(8,8)).save(f)
            job = Batch()
            job.load(files)
            calls=[]
            def motor(src,dest,scale,fast,informar,economico=False):
                calls.append((src,economico))
                if src==files[6] and not economico:
                    raise ampliar.gpu.Pausa("Pouca memória de vídeo")
                return True, "ok"
            with patch('ampliar.upscale_one',side_effect=motor), \
                    patch('ampliar.REALESRGAN_EXE',files[0]),patch('ampliar.MODELS_DIR'), \
                    patch('ampliar.threading.Thread.start',lambda t:t.run()):
                state=job.start(3,True,False)
                self.assertEqual(7,len(calls))
                self.assertEqual(176,sum(r['status']=='skipped' for r in state['rows']))
                self.assertIn('blocos menores',state['report'])
                self.assertIn('error',job.start(3,True,False,0))
                self.assertIn('error',job.start(3,True,True,6))
                self.assertIn('error',job.start(3,True,False,183))
                job.start(3,True,False,6)
                self.assertEqual(calls[-1],(files[6],False))
                with patch('ampliar.upscale_one',side_effect=ampliar.gpu.Pausa('Pouca memória de vídeo')), \
                        patch('ampliar.monotonic',side_effect=[0,0,31]):
                    state=job.start(3,True,False,-1,True)
                    self.assertEqual(state['rows'][6]['status'],'error')
                state=job.start(3,True,False,-1,True)
                self.assertEqual(calls[8:],[(f,True) for f in files[6:]])
                self.assertTrue(all(r['status']=='done' for r in state['rows']))
                self.assertNotIn('report',state)

    def test_falha_individual_preserva_outros_erros(self):
        with tempfile.TemporaryDirectory() as tmp:
            files=[Path(tmp)/f"{i}.png" for i in range(3)]
            for f in files:
                f.write_bytes(b'')
            job=Batch()
            job.load(files)
            with patch('ampliar.REALESRGAN_EXE',files[0]),patch('ampliar.MODELS_DIR'), \
                    patch('ampliar.threading.Thread.start',lambda t:t.run()), \
                    patch('ampliar.upscale_one',return_value=(True,'ok')) as motor:
                job.start(2,True,False)
                self.assertIn('error',job.start(2,True,False,-1,True))
                Image.new("RGB",(8,8)).save(files[1])
                state=job.start(2,True,False,1)
                self.assertEqual([r['status'] for r in state['rows']],['error','done','error'])
                self.assertEqual(motor.call_count,1)
                self.assertNotIn('Item 2 |',state['report'])
                self.assertIn('Item 3 |',state['report'])
