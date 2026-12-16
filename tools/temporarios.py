"""Temporários próprios no Windows, sem varrer o TEMP geral do usuário."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import stat
import time
import uuid

import psutil


def redirecionado(path):
    return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _remover(pasta, tipo):
    # Não seguir junções nem apagar material estranho à execução.
    if redirecionado(pasta) or not pasta.is_dir():
        return
    if tipo == 'motor':
        arquivos = list(pasta.iterdir())
        for p in arquivos:
            if (redirecionado(p) or not p.is_file() or not re.fullmatch(
                    r'entrada\.png|previsao\.png|teste_gpu\.png|resposta_gpu\.png|out\.(png|jpe?g|webp)',p.name,re.I)):
                return
        for p in arquivos:
            p.unlink()
        pasta.rmdir()
    elif tipo == 'webview':
        if any(p.name != 'EBWebView' for p in pasta.iterdir()):
            return
        # Não remover arquivos novos que apareçam depois da verificação.
        lista = []
        for root, dirs, files in os.walk(pasta):
            if any(redirecionado(Path(root)/n) for n in dirs+files):
                return
            lista.append((Path(root),files))
        for folder, files in reversed(lista):
            for n in files:
                (folder/n).unlink(missing_ok=True)
            folder.rmdir()


def recuperar(base, tipo):
    prefixo = f'.designbr-{tipo}-'
    for pasta in base.glob(prefixo+'*'):
        m = re.fullmatch(re.escape(prefixo)+r'([0-9]{1,10})-([0-9]{1,15})-[a-f0-9]{32}', pasta.name)
        if not m:
            continue
        try:
            pid = int(m[1])
            if not 0 < pid < 2**31:
                continue
            try:
                if int(psutil.Process(pid).create_time()*1000) == int(m[2]):
                    continue
            except psutil.NoSuchProcess:
                pass
            _remover(pasta,tipo)
        except (OSError, psutil.Error):
            continue


@contextmanager
def sessao(base, tipo):
    if tipo not in ('webview','motor'):
        raise ValueError('Tipo inválido')
    base.mkdir(parents=True,exist_ok=True)
    if redirecionado(base):
        raise OSError('Pasta temporária redirecionada')
    recuperar(base,tipo)
    criado = int(psutil.Process().create_time()*1000)
    pasta = base/f'.designbr-{tipo}-{os.getpid()}-{criado}-{uuid.uuid4().hex}'
    pasta.mkdir()
    try:
        yield pasta
    finally:
        if tipo == 'webview':
            # O runtime pode manter o cache ativo por instantes após fechar a janela.
            filhos = []
            for proc in psutil.Process().children():
                try:
                    if proc.name().lower() == 'msedgewebview2.exe':
                        filhos.append(proc)
                except psutil.Error:
                    pass
            if filhos:
                psutil.wait_procs(filhos, timeout=3)
        for atraso in (0, .12, .3, .65, 1.2):
            time.sleep(atraso)
            try:
                _remover(pasta,tipo)
                break
            except FileNotFoundError:
                if not pasta.exists():
                    break
            except OSError:
                continue


def perfil_web():
    return sessao(Path(os.environ['LOCALAPPDATA'])/'DesignBRUpscale'/'webview','webview')
