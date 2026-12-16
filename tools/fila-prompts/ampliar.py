"""Adapter for the same local engine used by upscale_imagens.bat."""
import os
import sys
import threading
from pathlib import Path
from time import perf_counter, monotonic

from PIL import Image

if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from upscale_interativo import IMAGE_EXTS, MODELS_DIR, REALESRGAN_EXE, upscale_one, gpu, validar_local, pasta_copias


class Batch:
    def __init__(self):
        self.lock = threading.RLock()
        self.files = []
        self.rows = []
        self.busy = self.stopping = self.selecting = False
        self.folder = None
        self.elapsed = None
        self.pending = None
        self.previous = None

    def select(self, choose_files):
        with self.lock:
            if self.selecting:
                return {'error': 'Já há uma operação em andamento.'}
            self.selecting = True
        try:
            selected = choose_files()
            if selected:
                paths = self._validate(selected)
                with self.lock:
                    if self.busy:
                        self.pending = paths
                    else:
                        self._ready(paths)
            return self.status()
        except (ValueError, OSError):
            return {'error': 'Selecione imagens PNG, JPG ou WebP acessíveis na mesma pasta.'}
        finally:
            with self.lock:
                self.selecting = False

    @staticmethod
    def _validate(selected):
        paths = list(dict.fromkeys(Path(v).absolute() for v in selected))
        for p in paths:
            validar_local(p)
        if (not paths or len({p.parent for p in paths}) != 1
                or any(not p.is_file() or p.is_symlink() or p.suffix.lower() not in IMAGE_EXTS
                       for p in paths)):
            raise ValueError('Seleção inválida.')
        return paths

    def _ready(self, paths):
        self.files = paths
        self.rows = [dict(name=p.name, status='ready', info='') for p in paths]
        self.folder = self.elapsed = self.pending = self.previous = None

    def load(self, selected):
        paths = self._validate(selected)
        with self.lock:
            if self.busy or self.selecting:
                raise ValueError('Lote em andamento.')
            self._ready(paths)

    def status(self):
        with self.lock:
            rows = [r.copy() for r in self.rows]
            for row in rows:
                if row['status'] == 'running':
                    row['elapsed'] = monotonic() - row.pop('_started')
            state = dict(busy=self.busy, stopping=self.stopping, rows=rows,
                         folder=str(self.folder) if self.folder else '', elapsed=self.elapsed)
            if self.pending:
                state['next_count'] = len(self.pending)
            if self.previous:
                state['previous'] = self.previous.copy()
            return state

    def start(self, scale, fast, overwrite):
        with self.lock:
            if self.busy or self.selecting:
                return {'error': 'Já há uma operação em andamento.'}
            if not self.files:
                return {'error': 'Selecione as imagens.'}
            if type(scale) is not int or scale not in (2, 3) or type(fast) is not bool or type(overwrite) is not bool:
                return {'error': 'Opções de ampliação inválidas.'}
            model = f'realesr-animevideov3-x{scale}' if fast else 'realesrgan-x4plus'
            if not REALESRGAN_EXE.is_file() or not all((MODELS_DIR / (model+ext)).is_file()
                                                       for ext in ('.bin','.param')):
                return {'error': 'O programa de ampliação ou o modelo selecionado está ausente.'}
            folder = self.files[0].parent
            if not overwrite:
                try:
                    folder = pasta_copias(folder)
                except OSError:
                    return {'error': 'Não foi possível criar a pasta upscaled.'}
            self.folder = folder
            self.previous = None
            self.busy, self.stopping = True, False
            self.elapsed = None
            for row in self.rows:
                row.pop('elapsed',None)
                row.pop('output',None)
                row.pop('progress',None)
                row.update(status='waiting',info='')
            threading.Thread(target=self._run, args=(scale,fast,overwrite),daemon=False).start()
            return self.status()

    def stop(self):
        with self.lock:
            if self.busy:
                self.stopping = True
            return self.status()

    def open_folder(self):
        with self.lock:
            if self.folder and self.folder.is_dir():
                os.startfile(str(self.folder))
                return {'ok': True}
            return {'error': 'Pasta indisponível.'}

    def _run(self, scale, fast, overwrite):
        batch_start = perf_counter()
        try:
            for src,row in zip(self.files,self.rows):
                with self.lock:
                    if self.stopping:
                        row.update(status='skipped',info='Ignorada')
                        continue
                    row.update(status='running',info='Preparando…',_started=monotonic())
                started = perf_counter()
                dest = src if overwrite else self.folder / src.name
                ok = False
                try:
                    if src.is_symlink():
                        raise ValueError()
                    with Image.open(src,formats=('JPEG','WEBP','PNG')) as image:
                        width,height = image.size
                    if not overwrite:
                        index = 1
                        while os.path.lexists(dest):
                            index += 1
                            dest = self.folder / f'{src.stem} ({index}){src.suffix}'
                    def informar(texto):
                        with self.lock:
                            if type(texto) is int:
                                row.update(info='Ampliando…', progress=texto)
                            else:
                                row.update(info=texto)
                                if texto == 'Salvando…':
                                    row['progress'] = 99
                                else:
                                    row.pop('progress',None)
                    ok,detalhe = upscale_one(src,dest,scale,fast=fast,informar=informar)
                    result = f'{width*scale} × {height*scale}' if ok else detalhe
                except gpu.Pausa as erro:
                    result = str(erro)
                    with self.lock:
                        self.stopping = True
                except PermissionError:
                    result = 'Sem permissão'
                except Exception:
                    result = 'Falha no arquivo'
                with self.lock:
                    row.pop('_started',None)
                    row.pop('progress',None)
                    row.update(status='done' if ok else 'error', info=result,
                               elapsed=perf_counter()-started)
                    if ok:
                        row['output'] = dest.name
        finally:
            with self.lock:
                self.elapsed = perf_counter()-batch_start
                self.busy = self.stopping = False
                if self.pending:
                    previous = dict(done=sum(r['status']=='done' for r in self.rows),
                                    count=len(self.rows),
                                    error=next((r['info'] for r in self.rows if r['status']=='error'), ''))
                    folder = self.folder
                    self._ready(self.pending)
                    self.previous, self.folder = previous, folder
