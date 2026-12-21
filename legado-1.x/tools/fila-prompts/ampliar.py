"""Adapter for the same local engine used by upscale_imagens.bat."""
import os
import sys
import threading
import sqlite3
from pathlib import Path
from time import perf_counter, monotonic

from PIL import Image
import diagnostico as diag

if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from upscale_interativo import IMAGE_EXTS, MODELS_DIR, REALESRGAN_EXE, upscale_one, gpu, validar_local, pasta_copias


import historico_ampliacao as historico


REPAROS = {
    'Pouca memória de vídeo': 'Aguardar memória de vídeo e usar blocos menores.',
    'Pouca memória RAM': 'Aguardar memória livre e usar blocos menores.',
    'Aguarde a GPU esfriar': 'Aguardar o resfriamento da placa e reduzir a carga.',
    'Falha no teste Vulkan': 'Repetir o teste da placa com blocos menores.',
    'Tempo limite da GPU': 'Repetir a ampliação com blocos menores.',
    'Falha na ampliação': 'Repetir a ampliação com blocos menores.',
    'Upscale já em uso': 'Esperar o outro processo liberar o motor.',
    'Arquivo bloqueado. Feche o programa que o está usando.': 'Esperar o arquivo ser liberado.',
}
ORIENTACAO = {
    'Pouco espaço em disco': 'Libere espaço na unidade de destino e retome a fila.',
    'Motor ou modelo ausente': 'Prepare o motor novamente antes de retomar.',
    'Confira a instalação do motor': 'Verifique os arquivos do motor antes de retomar.',
    'Proteção do motor indisponível': 'Reabra o Tucano. A proteção do Windows precisa estar disponível.',
    'Trava redirecionada': 'Confira a pasta de dados local. Não use um link para o arquivo de controle.',
}


class Batch:
    def __init__(self, *, direto=False):
        self._direto = direto
        self.lock = threading.RLock()
        self.files = []
        self.rows = []
        self.busy = self.stopping = self.selecting = False
        self.folder = None
        self.elapsed = None
        self.pending = None
        self.previous = None
        self.report = ''
        self._errors = {}
        self._protected = {}
        self._last = None
        self._options = ''

    def failure(self, message, exc=None):
        report = diag.relatorio('Seleção ou início do lote',[message+' | '+diag.detalhe(exc)])
        return {'error':message,'report':report}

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
        except (ValueError, OSError) as exc:
            message=diag.explicar(exc,'arquivo','Leitura') if isinstance(exc,(diag.Problema,OSError)) else 'Selecione arquivos locais da mesma pasta.'
            return self.failure(message,exc)
        finally:
            with self.lock:
                self.selecting = False

    @staticmethod
    def _validate(selected):
        paths = list(dict.fromkeys(Path(v).absolute() for v in selected))
        for p in paths:
            validar_local(p,entrada=True)
            if not p.is_file():
                raise diag.Problema('Arquivo indisponível. Selecione arquivos locais, sem pastas.')
            if p.suffix.lower() not in IMAGE_EXTS:
                diag.conferir(diag.assinatura(p))
        if (not paths or len({p.parent for p in paths}) != 1
                or any(not p.is_file() or p.is_symlink()
                       for p in paths)):
            raise ValueError('Seleção inválida.')
        return paths

    def _ready(self, paths):
        self._last = None
        self._errors = {}
        self.report = ''
        self._protected.clear()
        self.files = paths
        self.rows = [dict(name=p.name, status='ready', info='') for p in paths]
        self.folder = self.elapsed = self.pending = self.previous = None

    def clear(self):
        with self.lock:
            if self.busy or self.selecting:
                return {'error':'Aguarde o fim da operação para limpar a fila.'}
            self._ready([])
            self._options = ''
            self.stopping = False
            return self.status()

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
            if self.report:
                state['report'] = self.report
            return state

    def start(self, scale, fast, overwrite, retry=None, repair=False, repeat=None):
        with self.lock:
            if self.busy or self.selecting:
                return {'error': 'Já há uma operação em andamento.'}
            if not self.files:
                return {'error': 'Selecione as imagens.'}
            if type(scale) is not int or scale not in (2, 3) or type(fast) is not bool or type(overwrite) is not bool:
                return {'error': 'Opções de ampliação inválidas.'}
            if type(repair) is not bool:
                return {'error': 'Opção inválida.'}
            if repeat is not None:
                if (type(repeat) is not int or repeat < -1 or retry is not None or repair
                        or not self._protected or (repeat != -1 and repeat not in self._protected)):
                    return {'error':'Confira a seleção antes de repetir.'}
                if overwrite:
                    return {'error':'Ative as cópias para ampliar de novo e preservar a imagem anterior.'}
            if retry is not None:
                if (self._last is None or type(retry) is not int or retry < -1
                        or retry >= len(self.rows)
                        or (retry >= 0 and self.rows[retry]['status'] != 'error')):
                    return {'error':'A fila mudou. Confira a seleção.'}
                if overwrite != self._last[2]:
                    return {'error':'Para retomar, mantenha o destino do lote anterior.'}
                if repair and not any(r.get('repair') for r in self.rows):
                    return {'error':'O modo leve não se aplica a esta falha.'}
            elif repair:
                return {'error':'Selecione uma falha para tentar de novo.'}
            model = f'realesr-animevideov3-x{scale}' if fast else 'realesrgan-x4plus'
            if not REALESRGAN_EXE.is_file() or not all((MODELS_DIR / (model+ext)).is_file()
                                                       for ext in ('.bin','.param')):
                return self.failure('Motor ou modelo ausente. Reinstale o Tucano.')
            folder = self.files[0].parent
            if self._direto and (overwrite or len(self.files) != 1 or scale != 3 or not fast):
                return self.failure("Escolha uma imagem para ampliar em 3× rápido.")
            if not overwrite and not self._direto:
                try:
                    folder = pasta_copias(folder)
                except OSError as exc:
                    return self.failure('Pasta upscaled indisponível. '+diag.explicar(exc,'pasta','Gravação'),exc)
            self.folder = folder
            self.previous = None
            self.report = ''
            self._last = (scale,fast,overwrite)
            if retry is None and repeat is None:
                self._errors = {}
            self._options = f"{scale}× | {'Rápido' if fast else 'Normal'} | {'Substituir' if overwrite else 'Cópias'} | {len(self.files)} arquivo(s)"
            if repair:
                self._options += ' | Nova tentativa em modo leve (blocos de 32 px)'
            self.busy, self.stopping = True, False
            self.elapsed = (self.elapsed or 0) if retry is not None else 0
            allowed = {}
            for i,row in enumerate(self.rows):
                if repeat is not None:
                    if i not in self._protected or repeat not in (-1,i):
                        continue
                    allowed[i] = self._protected[i]
                if retry is not None:
                    if row['status'] in ('done','protected') or (row['status']=='error' and
                            (retry not in (-1,i) or (repair and not row.get('repair')))):
                        continue
                self._protected.pop(i,None)
                self._errors.pop(i+1,None)
                row.pop('repair',None)
                row.pop('elapsed',None)
                row.pop('output',None)
                row.pop('progress',None)
                row.update(status='waiting',info='')
            threading.Thread(target=self._run, args=(scale,fast,overwrite,repair,allowed),daemon=False).start()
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

    def _run(self, scale, fast, overwrite, repair=False, allowed=None):
        batch_start = perf_counter()
        try:
            for num,(src,row) in enumerate(zip(self.files,self.rows),1):
                with self.lock:
                    if row['status'] != 'waiting':
                        continue
                    if self.stopping:
                        row.update(status='skipped',info='Pendente')
                        continue
                    row.update(status='running',info='Preparando…',_started=monotonic())
                started = perf_counter()
                dest = src if overwrite else self.folder / src.name
                ok = False
                fmt,etapa,dim,technical = 'desconhecido','Leitura','?',None
                corrected=False
                try:
                    validar_local(src,entrada=True)
                    fmt=diag.assinatura(src)
                    diag.conferir(fmt)
                    with Image.open(src,formats=('JPEG','WEBP','PNG')) as image:
                        width,height = image.size
                        dim=f'{width}×{height}'
                        fmt=image.format
                        if getattr(image,'is_animated',False):
                            raise diag.Problema('Imagem animada. Exporte um único quadro.')
                    suffix=diag.sufixo(src,fmt)
                    corrected=suffix!=src.suffix
                    if self._direto:
                        dest = src.with_name(f'{src.stem}_3x{suffix}')
                        if os.path.lexists(dest):
                            raise diag.Problema('A cópia com sufixo _3x já existe. Nenhum arquivo foi substituído.')
                    elif corrected:
                        dest=dest.with_suffix(suffix)
                    etapa='Verificação de cópias'
                    try:
                        digest, reason = historico.conferir(src,dest,scale,fast,width,height)
                    except (OSError,sqlite3.Error) as exc:
                        raise diag.Problema('Não foi possível conferir o histórico local. Confira o arquivo e a pasta de dados.') from exc
                    if allowed and num-1 in allowed and allowed[num-1] != digest:
                        raise diag.Problema('A imagem mudou. Selecione o arquivo novamente.')
                    if reason and (allowed or {}).get(num-1) != digest:
                        with self.lock:
                            self._protected[num-1] = digest
                            row.pop('_started',None)
                            row.update(status='protected',info=reason)
                        continue
                    if dest!=src and not self._direto:
                        index = 1
                        while os.path.lexists(dest):
                            index += 1
                            dest = self.folder / f'{src.stem} ({index}){suffix}'
                    def informar(texto):
                        nonlocal etapa
                        with self.lock:
                            if type(texto) is int:
                                row.update(info='Ampliando…', progress=texto)
                            else:
                                etapa=texto.rstrip('…')
                                row.update(info=texto)
                                if texto == 'Salvando…':
                                    row['progress'] = 99
                                else:
                                    row.pop('progress',None)
                    options = {'economico':True} if repair else {}
                    deadline = monotonic()+30
                    while True:
                        try:
                            ok,detalhe = upscale_one(src,dest,scale,fast=fast,informar=informar,**options)
                            break
                        except (gpu.Pausa,OSError) as exc:
                            transient = str(exc) in ('Pouca memória RAM','Pouca memória de vídeo',
                                'Aguarde a GPU esfriar','Upscale já em uso') or getattr(exc,'winerror',0) in (32,33)
                            if not repair or not transient or monotonic() >= deadline or self.stopping:
                                raise
                            informar('Aguardando recursos…')
                            threading.Event().wait(2)
                            if self.stopping:
                                raise
                    result = f'{width*scale} × {height*scale}' if ok else detalhe
                    if ok and corrected:
                        result=f'{fmt} · {result}'
                    if ok:
                        try:
                            historico.registrar(digest, dest, scale, fast, width*scale, height*scale)
                        except (OSError,sqlite3.Error):
                            result += ' · Histórico não salvo'
                except gpu.Pausa as erro:
                    result = str(erro)
                    technical=diag.detalhe(erro)
                    with self.lock:
                        self.stopping = True
                except Exception as erro:
                    result=diag.explicar(erro,fmt,etapa)
                    technical=diag.detalhe(erro)
                with self.lock:
                    row.pop('_started',None)
                    row.pop('progress',None)
                    row.update(status='done' if ok else 'error', info=result,
                               elapsed=perf_counter()-started)
                    if ok:
                        row['output'] = dest.name
                    else:
                        ext=src.suffix.lower() if src.suffix.lower() in IMAGE_EXTS else 'outra/ausente'
                        if result in REPAROS:
                            row['repair']=REPAROS[result]
                        tip=REPAROS.get(result) or ORIENTACAO.get(result)
                        self._errors[num]=f"Item {num} | {ext} → {fmt} | {dim} | {etapa} | {row['elapsed']:.2f}s | {result} | {technical or 'Validação'}" + (f"\n{tip}" if tip else '')
        finally:
            with self.lock:
                self.elapsed += perf_counter()-batch_start
                self.busy = self.stopping = False
                if self._errors:
                    self.report=diag.relatorio(self._options,[self._errors[k] for k in sorted(self._errors)])
                if self.pending and all(r['status'] in ('done','protected') for r in self.rows):
                    previous = dict(done=sum(r['status']=='done' for r in self.rows),
                                    count=len(self.rows),
                                    error=next((r['info'] for r in self.rows if r['status']=='error'), ''))
                    folder = self.folder
                    self._ready(self.pending)
                    self.previous, self.folder = previous, folder
