"""Seleções agrupadas em memória do Windows até o último processo sair."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import hashlib
import json
import mmap
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent
EXTENSOES = ('.png', '.jpg', '.jpeg', '.webp')
CABECALHO = struct.Struct('<dI')
CAPACIDADE = 8 * 1024 * 1024
INTERVALO = 0.8

kernel = ctypes.WinDLL('kernel32', use_last_error=True)
kernel.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
kernel.GetDriveTypeW.restype = wintypes.UINT
kernel.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
kernel.CreateMutexW.restype = wintypes.HANDLE
kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel.WaitForSingleObject.restype = wintypes.DWORD
kernel.ReleaseMutex.argtypes = kernel.CloseHandle.argtypes = [wintypes.HANDLE]


@contextmanager
def exclusivo(nome):
    handle = kernel.CreateMutexW(None, False, nome)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        # WAIT_ABANDONED também entrega a posse quando o dono anterior caiu.
        if kernel.WaitForSingleObject(handle, 15000) not in (0, 0x80):
            raise TimeoutError()
        try:
            yield
        finally:
            kernel.ReleaseMutex(handle)
    finally:
        kernel.CloseHandle(handle)


def abrir(files):
    payload = json.dumps([str(p) for p in files]).encode('ascii')
    proc = subprocess.Popen([sys.executable, '-E', '-B', str(BASE / 'fila_flow.pyw'), '--upscale'],
                            cwd=BASE, stdin=subprocess.PIPE)
    with proc.stdin:
        proc.stdin.write(payload)


def validar_nome(nome):
    item = Path(nome)
    return (item.name == nome and ':' not in nome and not item.is_reserved()
            and item.suffix.lower() in EXTENSOES)


def imagens_da_pasta(pasta):
    if (not pasta.is_absolute() or len(pasta.drive) != 2 or '..' in pasta.parts
            or kernel.GetDriveTypeW(pasta.anchor) == 4 or pasta.resolve(strict=True) != pasta):
        raise ValueError
    return sorted(p for p in pasta.iterdir() if validar_nome(p.name)
                  and not p.is_symlink() and p.is_file())


def agrupar(nome, chave):
    # Local restringe a sessão. O último fechamento descarta o mapeamento,
    # inclusive se o Windows tiver encerrado os processos abruptamente.
    dados = (nome + '\0').encode('utf-8')
    lock = chave + '.mutex'
    with mmap.mmap(-1, CAPACIDADE, tagname=chave) as memoria:
        with exclusivo(lock):
            _, n = CABECALHO.unpack_from(memoria)
            inicio = CABECALHO.size + n
            if inicio + len(dados) > len(memoria):
                raise ValueError('Seleção grande demais. Divida o lote.')
            memoria[inicio:inicio+len(dados)] = dados
            CABECALHO.pack_into(memoria, 0, time.monotonic()+INTERVALO, n+len(dados))
        espera = INTERVALO
        while True:
            time.sleep(espera)
            with exclusivo(lock):
                prazo, n = CABECALHO.unpack_from(memoria)
                if n == 0:
                    return []
                espera = prazo - time.monotonic()
                if not -30 <= espera <= INTERVALO or n > len(memoria)-CABECALHO.size:
                    raise ValueError('Seleção inválida. Selecione novamente.')
                if espera <= 0:
                    buf = memoria[CABECALHO.size:CABECALHO.size+n]
                    CABECALHO.pack_into(memoria, 0, 0, 0)
                    return buf.decode('utf-8').removesuffix('\0').split('\0')


def receber(p, perfil, *, entrega=None):
    if not p.is_absolute() or not validar_nome(p.name):
        return
    if len(p.drive) != 2 or kernel.GetDriveTypeW(p.anchor) == 4:
        raise ValueError('Escolha imagens em uma pasta local.')
    if p.is_symlink() or not p.is_file():
        return
    pasta = p.parent.resolve(strict=True)
    if len(pasta.drive) != 2 or kernel.GetDriveTypeW(str(pasta.anchor)) == 4:
        raise ValueError('Escolha imagens em uma pasta local.')
    grupo = os.path.normcase(str(perfil)) + '\0' + os.path.normcase(str(pasta))
    chave = 'Local\\DesignBRUpscale.' + hashlib.sha256(grupo.encode()).hexdigest()
    nomes = agrupar(p.name, chave)
    if not nomes:
        return
    if not all(validar_nome(n) for n in nomes):
        raise ValueError('Seleção inválida. Selecione novamente.')
    files = list(dict.fromkeys(pasta / n for n in nomes))
    if any(p.is_symlink() or not p.is_file() for p in files):
        raise ValueError('A seleção mudou. Selecione novamente.')
    (entrega or abrir)(files)


if __name__ == '__main__' and len(sys.argv) == 2:
    try:
        receber(Path(sys.argv[1]), Path(os.environ['LOCALAPPDATA']))
    except (OSError, ValueError) as erro:
        mensagem = (str(erro) if type(erro) is ValueError else
                    'Não foi possível abrir a seleção. Tente novamente.')
        ctypes.windll.user32.MessageBoxW(None, mensagem, 'Upscale', 48)
