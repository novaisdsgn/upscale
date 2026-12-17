"""Calibração local do Real-ESRGAN. Compartilhada pela fila e pelo console."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import msvcrt
import re
import os
import shutil
import subprocess
import time
import tempfile
import winreg

import psutil
import win32api
import win32job
from PIL import Image

MIB = 1024 ** 2
FLAGS = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS


class Pausa(Exception):
    """Recurso indisponível. Interromper o lote sem repetir a falha a cada imagem."""


@dataclass(frozen=True)
class Motor:
    exe: Path
    modelos: Path
    rapido: bool
    escala: int

    @property
    def nome(self):
        return 'realesr-animevideov3' if self.rapido else 'realesrgan-x4plus'

    def assinatura(self, placa):
        prefixo = self.nome + (f'-x{self.escala}' if self.rapido else '')
        arquivos = [self.exe] + [self.modelos/(prefixo+ext) for ext in ('.bin', '.param')]
        if not all(p.is_file() for p in arquivos):
            raise Pausa('Motor ou modelo ausente')
        # Conferir os componentes usados antes de carregar código nativo.
        try:
            manifesto = Path(__file__).with_name('realesrgan-0.2.5.0.sha256.json')
            esperado = json.loads(manifesto.read_text(encoding='utf8'))
            pasta_motor = self.exe.parent
            dlls = list(pasta_motor.glob('*.dll'))
            if {p.name for p in dlls} != {n for n in esperado if n.endswith('.dll')}:
                raise ValueError()
            for p in arquivos + dlls:
                if p.is_symlink() or not p.is_file():
                    raise ValueError()
                with p.open('rb') as f:
                    digest = hashlib.file_digest(f, 'sha256').hexdigest()
                if digest != esperado[p.relative_to(pasta_motor).as_posix()]:
                    raise ValueError()
        except (KeyError, ValueError, TypeError, OSError, AttributeError) as e:
            raise Pausa('Confira a instalação do motor') from e
        dados = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in arquivos]
        return hashlib.sha256(repr((1, placa, dados)).encode()).hexdigest()


def pasta():
    return Path(os.environ['LOCALAPPDATA']) / 'DesignBRUpscale' / 'gpu'


@contextmanager
def exclusivo(base):
    base.mkdir(parents=True, exist_ok=True)
    if (base/'motor.lock').is_symlink():
        raise Pausa('Trava redirecionada')
    # O Windows libera a trava ao encerrar o processo, mesmo após falha.
    def abrir_trava(nome, flags):
        return os.open(nome, flags | os.O_TEMPORARY)
    with open(base/'motor.lock','a+b', opener=abrir_trava) as handle:
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise Pausa('Upscale já em uso') from e
        yield


def hardware():
    placas = set()
    for i in range(32):
        try:
            dev = win32api.EnumDisplayDevices(None, i)
        except win32api.error:
            break
        try:
            key = dev.DeviceKey.removeprefix('\\Registry\\Machine\\')
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
                versao = winreg.QueryValueEx(k, 'DriverVersion')[0]
        except OSError:
            versao = '?'
        placas.add((dev.DeviceString, dev.DeviceID, versao))
    return sorted(placas), memoria_video(placas)


def memoria_video(placas):
    livre = None
    smi = Path(win32api.GetSystemDirectory()) / 'nvidia-smi.exe'
    if smi.is_file() and len(placas) == 1 and 'NVIDIA' in next(iter(placas))[0].upper():
        try:
            leitura = subprocess.run(
                [str(smi), '--query-gpu=memory.free,temperature.gpu', '--format=csv,noheader,nounits'],
                capture_output=True, timeout=3, creationflags=FLAGS, check=True)
            memoria, temperatura = leitura.stdout.strip().split(b',')
            if temperatura.strip().isdigit() and int(temperatura) >= 85:
                raise Pausa('Aguarde a GPU esfriar')
            livre = int(memoria)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return livre


def plano(livre, rapido):
    # 0 pede ao próprio ncnn o bloco adequado ao orçamento de memória Vulkan.
    if livre is None:
        return [0, 64, 32]
    if livre < 192:
        raise Pausa('Pouca memória de vídeo')
    if livre < 320:
        return [32]
    if livre < 640:
        return [96, 64, 32] if rapido else [64, 32]
    if livre < 1100:
        return [128, 64, 32]
    return [0, 128, 64, 32]


def verificar(w, h, escala, ram, disco):
    # Pico estimado inclui a saída intermediária 4x, conversões e correção de tons.
    pixels = w*h*escala**2
    if ram < 1024 + 16*pixels/MIB:
        raise Pausa('Pouca memória RAM')
    if disco < 128 + 9*pixels/MIB:
        raise Pausa('Pouco espaço em disco')


def recursos(tamanho, escala, diretorio):
    verificar(*tamanho, escala, psutil.virtual_memory().available/MIB,
              shutil.disk_usage(diretorio).free/MIB)


@contextmanager
def vincular(proc):
    """O Windows encerra somente este filho se o processo pai cair."""
    job = None
    try:
        try:
            job = win32job.CreateJobObject(None, '')
            info = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
            info['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, info)
            # O handle do próprio Popen não sofre reutilização de PID.
            win32job.AssignProcessToJobObject(job, int(proc._handle))
        except (win32api.error, OSError, TypeError, AttributeError) as erro:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
                raise Pausa('Proteção do motor indisponível') from erro
        yield
    finally:
        if job is not None:
            job.Close()


def percentual(trecho):
    # O Real-ESRGAN usa o separador decimal do Windows. Só aceitar linhas de progresso.
    valores = re.findall(rb'(?m)^[ \t]*(\d{1,3})(?:[.,]\d+)?%[ \t]*\r?$', trecho)
    for valor in reversed(valores):
        if int(valor) <= 100:
            return min(99, int(valor))
    return None


def vigiar(proc, progresso, limite, leitura=None, informar=None):
    inicio = ultimo = ultima_leitura = time.monotonic()
    tamanho = 0
    try:
        while proc.poll() is None:
            try:
                proc.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                agora = time.monotonic()
                if psutil.virtual_memory().available < 512*MIB:
                    raise Pausa('Pouca memória RAM')
                novo = os.fstat(progresso.fileno()).st_size
                if novo > tamanho:
                    tamanho, ultimo = novo, agora
                    if leitura is not None and informar is not None:
                        # Descritor independente, sem alterar a posição de escrita do motor.
                        try:
                            leitura.seek(max(0, novo-512))
                            trecho = leitura.read(512)
                        except OSError:
                            leitura = None
                        else:
                            n = percentual(trecho)
                            if n is not None:
                                informar(n)
                if agora-inicio > limite or agora-ultimo > 90:
                    raise Pausa('Tempo limite da GPU')
                if agora-ultima_leitura > 15:
                    hardware()  # Reavalia o limite térmico durante trabalhos longos.
                    ultima_leitura = agora
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def executar(config, origem, destino, bloco, limite, informar=None):
    destino.unlink(missing_ok=True)
    cmd = [str(config.exe), '-i', str(origem), '-o', str(destino), '-n', config.nome,
           '-s', str(config.escala), '-m', str(config.modelos), '-t', str(bloco),
           '-j', '1:1:1', '-f', 'png']
    # O motor escreve progresso em stderr. O arquivo desaparece ao fechar.
    with tempfile.NamedTemporaryFile(dir=destino.parent) as progresso:
        leitura = None
        if informar is not None:
            try:
                leitura = open(progresso.name, 'rb', buffering=0,
                               opener=lambda nome, flags: os.open(nome, flags | os.O_TEMPORARY))
            except OSError:
                pass  # Ainda monitorar tempo, memória e temperatura.
        try:
            with subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=progresso,
                                  creationflags=FLAGS, cwd=config.exe.parent) as proc:
                with vincular(proc):
                    vigiar(proc, progresso, limite, leitura, informar)
                if proc.returncode or not destino.is_file():
                    return False
        finally:
            if leitura is not None:
                leitura.close()
    try:
        with Image.open(origem) as src, Image.open(destino, formats=('PNG',)) as out:
            if out.size != tuple(n*config.escala for n in src.size):
                return False
            out.verify()
    except (OSError, ValueError, SyntaxError):
        return False
    return True


def salvar(arquivo, perfil):
    tmp = arquivo.with_suffix('.tmp')
    try:
        if tmp.is_symlink():
            return
        tmp.unlink(missing_ok=True)
        with tmp.open('x',encoding='utf8') as f:
            json.dump(perfil,f)
        os.replace(tmp, arquivo)
    except OSError:
        tmp.unlink(missing_ok=True)


def preparar_recursos(config, tamanho, pasta_saida, informar, economico):
    # Um pico passageiro não deve interromper todo o lote. A correção manual
    # já tem sua própria espera e nunca ignora os limites abaixo.
    for tentativa in range(2):
        try:
            placa, livre = hardware()
            opcoes = plano(livre, config.rapido)
            recursos(tamanho, config.escala, pasta_saida)
        except Pausa as exc:
            if economico or tentativa or str(exc) not in (
                    'Pouca memória de vídeo', 'Pouca memória RAM', 'Aguarde a GPU esfriar'):
                raise
            informar('Aguardando recursos…')
            time.sleep(2)
            continue
        pixels = tamanho[0]*tamanho[1]*config.escala**2
        if economico or tentativa or pixels >= 50_000_000:
            opcoes = [32]
        elif pixels >= 25_000_000:
            opcoes = [b for b in opcoes if 0 < b <= 64]
        return placa, opcoes, bool(tentativa or economico or pixels >= 25_000_000)


def processar(config, origem, destino, tamanho, informar, *, economico=False):
    base = pasta()
    informar("Verificando a GPU…")
    placa, opcoes, limitado = preparar_recursos(config, tamanho, destino.parent, informar, economico)
    arquivo = base / (config.assinatura(placa) + '.json')
    try:
        if arquivo.is_symlink() or arquivo.stat().st_size > 2048:
            raise ValueError()
        perfil = json.loads(arquivo.read_text(encoding='utf8'))
        anterior = perfil['bloco']
        tempo = float(perfil['segundos'])
        if type(anterior) is not int or anterior not in (0, 128, 96, 64, 32) or not 0 < tempo <= 45:
            raise ValueError()
    except (OSError, ValueError, TypeError, KeyError):
        anterior = None
    if anterior is None:
        informar('Testando a GPU…')
        teste = destino.parent / 'teste_gpu.png'
        saida = destino.parent / 'resposta_gpu.png'
        with Image.linear_gradient('L').resize((96,96)).convert('RGB') as imagem:
            imagem.save(teste)
        for bloco in opcoes:
            inicio = time.monotonic()
            if not executar(config, teste, saida, bloco, 45):
                continue
            with Image.open(saida) as amostra:
                minimo, maximo = amostra.convert('L').getextrema()
                if maximo-minimo < 80:
                    continue
            tempo = max(0.01, time.monotonic()-inicio)
            anterior = bloco
            # Memorizar falhas reais, sem fixar um limite causado pela carga transitória.
            perfil = dict(bloco=bloco, segundos=tempo, reduzido=bloco != opcoes[0])
            if not limitado:
                salvar(arquivo, perfil)
            break
        else:
            raise Pausa('Falha no teste Vulkan')
    # Uma amostra muito lenta limita o bloco mesmo quando há VRAM sobrando.
    if tempo > 12:
        opcoes = [b for b in opcoes if 0 < b <= 64]
    if perfil.get('reduzido') and anterior:
        opcoes = [b for b in opcoes if 0 < b <= anterior]
    limite = min(3600, max(90, 30 + tempo * tamanho[0]*tamanho[1]/(96*96)*3))
    # O binário de terceiros só recebe pixels regravados, nunca o arquivo do usuário.
    entrada = destino.parent / 'entrada.png'
    informar('Leitura')
    with Image.open(origem, formats=('PNG','JPEG','WEBP')) as imagem:
        if imagem.size != tamanho or getattr(imagem,'is_animated',False):
            raise ValueError('Imagem alterada')
        alpha = 'A' in imagem.getbands() or 'transparency' in imagem.info
        with imagem.convert('RGBA' if alpha else 'RGB') as pixels:
            pixels.info.clear()
            pixels.save(entrada, compress_level=1)
    for i, bloco in enumerate(opcoes):
        informar('Ampliando…' if not i else 'Reduzindo a carga…')
        if executar(config, entrada, destino, bloco, limite, None if informar is print else informar):
            if i and not limitado:
                salvar(arquivo, dict(bloco=bloco, segundos=tempo, reduzido=True))
            return
    raise Pausa('Falha na ampliação')
