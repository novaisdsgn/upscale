"""Gera o instalador do Upscale. --prova testa o conteúdo sem alterar a instalação do usuário."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import zipfile

RELEASE = Path(__file__).resolve().parent
BASE = RELEASE.parents[2] / '_TRABALHO_Tucano' / 'entrega'
SETUP = BASE / 'setup'
PACOTE = BASE / 'dist' / 'Upscale'
# https://sourceforge.net/projects/nsis/files/NSIS%203/3.13/nsis-3.13.zip/download
NSIS_SHA256 = 'ba63dffc4410ee89193e1cb5a41989991bd77c61068da17e3156d136b7b0b3d8'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def conferir_nome(path):
    if not re.fullmatch(r"[\w .()+\-,@=~\\:]+", str(path)):
        raise ValueError(f'Caminho não permitido no instalador: {path}')


def inventario(pacote):
    arquivos, pastas = [], []
    if pacote.resolve() != pacote or not pacote.is_dir():
        raise ValueError('Verifique o caminho da pasta do pacote.')
    def fail(exc):
        raise exc

    for raiz, dirs, files in os.walk(pacote, onerror=fail):
        for item in dirs + files:
            caminho = Path(raiz) / item
            nome = caminho.relative_to(pacote)
            conferir_nome(nome)
            if caminho.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError(f'Link ou pasta redirecionada: {nome}')
            if (item.lower() in ('fila.json', 'origem.txt', 'ativo', 'vcomp140d.dll', 'prompts.sqlite3',
                                 'desinstalar.exe', '.env', 'memory.md', 'validacao.md')
                    or re.search(r'\.(sqlite3?|db|log|pem|key|pfx)(-.*)?$', item, re.I)):
                raise ValueError(f'Arquivo não distribuível: {nome}')
            (pastas if item in dirs else arquivos).append(nome)
    for exe in ('Upscale.exe', 'UpscaleCLI.exe'):
        if Path(exe) not in arquivos:
            raise ValueError(f'Não encontrei {exe}.')
    if Path('_internal') not in pastas:
        raise ValueError('Pacote sem as dependências internas.')
    return sorted(arquivos), sorted(pastas)


def compilar(pacote, saida, prova=False):
    arquivos, pastas = inventario(pacote)
    motor = Path('_internal/motor')
    if (pacote/motor).exists() or any(a.suffix.lower() in ('.bin','.param') for a in arquivos):
        raise ValueError('Distribua apenas o manifesto do motor.')
    modelos = json.loads((pacote/'_internal/realesrgan-0.2.5.0.sha256.json').read_text('utf8'))
    if len(modelos)!=7 or any(Path(n).anchor or '..' in Path(n).parts for n in modelos):
        raise ValueError('Manifesto inesperado.')
    baixados = [motor/n for n in modelos]
    for nome in baixados:
        conferir_nome(nome)
    pastas = sorted(pastas+[motor,motor/'models'])
    conferir_nome(pacote)
    conferir_nome(saida)
    zip_nsis = SETUP / 'nsis-official.zip'
    if not zip_nsis.is_file() or digest(zip_nsis) != NSIS_SHA256:
        raise ValueError(f'Coloque o arquivo oficial nsis-3.13.zip conferido em {zip_nsis}')
    with tempfile.TemporaryDirectory(dir=SETUP) as tmp:
        tmp = Path(tmp)
        with zipfile.ZipFile(zip_nsis) as zipfile_nsis:
            zipfile_nsis.extractall(tmp)
        makensis = tmp / 'nsis-3.13' / 'Bin' / 'makensis.exe'
        args = [str(makensis), '/V2', '/WX', '/NOCONFIG', '/INPUTCHARSET', 'UTF8',
                f'/DDESTINO={tmp / "Upscale-Setup.exe"}',
                f'/DMAIOR_CAMINHO={max(len(str(a)) for a in arquivos)}']
        if prova:
            args.append(f'/DPROVA={saida.parent}')
        instalar = []
        atual = None
        for arq in arquivos:
            if atual != arq.parent:
                atual = arq.parent
                sub = '' if atual == Path('.') else '\\' + str(atual)
                instalar.append(f'SetOutPath "$INSTDIR{sub}"')
            instalar.append(f'File "{pacote / arq}"')
        listas = {
            'ARQUIVOS': instalar,
            'CONFERIR': [f'!insertmacro ConferirPasta "$INSTDIR\\{p}"' for p in pastas],
            'REMOVER': [f'Delete "$INSTDIR\\{a}"' for a in arquivos+baixados],
            'PASTAS': [f'RMDir "$INSTDIR\\{p}"' for p in reversed(pastas)],
        }
        for chave, linhas in listas.items():
            arquivo = tmp / (chave + '.nsh')
            arquivo.write_text('\n'.join(linhas) + '\n', encoding='utf-8-sig')
            args.append(f'/D{chave}={arquivo}')
        args.append(str(RELEASE / 'setup.nsi'))
        env = dict(os.environ, TMP=str(tmp), TEMP=str(tmp))
        env.pop('NSISDIR', None)
        subprocess.run(args, cwd=RELEASE, check=True, timeout=600, env=env)
        (tmp / 'Upscale-Setup.exe').replace(saida)
    print(f'{saida} | {len(arquivos)} arquivos | SHA256 {digest(saida)}')
    return arquivos


def verificar(pacote):
    with tempfile.TemporaryDirectory(dir=SETUP, prefix='prova_') as pasta:
        # O desinstalador usa uma cópia temporária por padrão. _?= torna o teste síncrono.
        raiz = Path(pasta)
        exe = raiz / 'Teste.exe'
        destino = raiz / 'programa'
        arquivos = compilar(pacote, exe, prova=True)
        destino.mkdir()
        if not subprocess.run([str(exe), '/S'], timeout=30, cwd=raiz).returncode:
            raise ValueError('Pasta desconhecida aceita.')
        destino.rmdir()
        env = dict(os.environ, TMP=str(raiz), TEMP=str(raiz))
        subprocess.run([str(exe), '/S'], check=True, timeout=240, cwd=raiz, env=env)
        modelos=json.loads((pacote/'_internal/realesrgan-0.2.5.0.sha256.json').read_text('utf8'))
        for n, esperado in modelos.items():
            if digest(destino/'_internal/motor'/n) != esperado:
                raise ValueError('Componente divergente: '+n)
        for caminho in arquivos:
            if digest(destino / caminho) != digest(pacote / caminho):
                raise ValueError(f'Arquivo divergente: {caminho}')
        extra = destino / '_internal' / 'manter.sentinela'
        extra.write_bytes(b'preservar')
        subprocess.run([str(exe), '/S'], check=True, timeout=240, cwd=raiz, env=env)
        extra = raiz / 'programa.preservado' / '_internal' / 'manter.sentinela'
        if extra.read_bytes() != b'preservar' or any(digest(destino / c) != digest(pacote / c) for c in arquivos):
            raise ValueError('Atualização incompleta.')
        uninstaller = destino / 'Desinstalar.exe'
        remover = f'"{uninstaller}" /S _?={destino}'
        exe_bloqueado = destino / 'Upscale.exe'
        exe_bloqueado.chmod(stat.S_IREAD)
        try:
            ocupado = subprocess.run(remover, timeout=30, cwd=raiz, env=env)
            if ocupado.returncode == 0 or not all((destino / c).is_file() for c in arquivos):
                raise ValueError('A desinstalação não respeitou o bloqueio do aplicativo.')
        finally:
            exe_bloqueado.chmod(stat.S_IWRITE)
        subprocess.run(remover, check=True, timeout=120, cwd=raiz, env=env)
        if extra.read_bytes() != b'preservar' or any((destino / c).exists() for c in arquivos) or (destino/'_internal/motor').exists():
            raise ValueError('A desinstalação isolada não preservou os arquivos esperados.')
        print('Prova isolada concluída. Conteúdo idêntico, destino protegido e arquivo extra preservado.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prova', action='store_true')
    args = parser.parse_args()
    SETUP.mkdir(parents=True, exist_ok=True)
    if args.prova:
        verificar(PACOTE)
    else:
        compilar(PACOTE, BASE / 'Upscale-Setup.exe')
