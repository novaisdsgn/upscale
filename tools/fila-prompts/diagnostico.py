"""Diagnóstico local. Nunca serializar caminhos, metadados ou mensagens de exceção livres."""
import errno
import platform
import re
import traceback
from pathlib import Path
from PIL import Image, UnidentifiedImageError

VERSION = '1.0.8'
EXT = {'JPEG':'.jpg', 'PNG':'.png', 'WEBP':'.webp'}


class Problema(ValueError):
    """Somente mensagens fixas do aplicativo podem entrar no relatório."""


def assinatura(path):
    with path.open('rb') as stream:
        h = stream.read(32)
    if not h:
        return 'vazio'
    if h[:4]==b'RIFF' and h[8:12]==b'WEBP':
        return 'WEBP'
    if h[4:8]==b'ftyp':
        return 'AVIF' if h[8:12] in (b'avif',b'avis') else 'HEIF/ISO BMFF'
    for prefix,fmt in [(b'\x89PNG\r\n\x1a\n','PNG'),(b'\xff\xd8\xff','JPEG'),
                       (b'GIF87a','GIF'),(b'GIF89a','GIF'),(b'%PDF','PDF'),
                       (b'8BPS','PSD'),(b'BM','BMP'),(b'II*\0','TIFF'),(b'MM\0*','TIFF')]:
        if h.startswith(prefix):
            return fmt
    return 'desconhecido'


def conferir(fmt):
    if fmt=='vazio':
        raise Problema('Arquivo vazio. Baixe outra cópia.')
    if fmt=='desconhecido':
        raise Problema('Não foi possível identificar a imagem. Confira o arquivo ou baixe outra cópia.')
    if fmt not in EXT:
        raise Problema(f'{fmt} sem suporte. Exporte como PNG, JPEG ou WebP.')


def sufixo(path,fmt):
    return path.suffix if (path.suffix.lower()==EXT[fmt] or
                           fmt=='JPEG' and path.suffix.lower()=='.jpeg') else EXT[fmt]


def explicar(exc,fmt,etapa):
    if isinstance(exc,Problema):
        return str(exc)
    if isinstance(exc,Image.DecompressionBombError):
        return 'Imagem acima do limite seguro de pixels. Reduza o tamanho.'
    if isinstance(exc,MemoryError):
        return 'Memória insuficiente. Feche outros aplicativos.'
    if isinstance(exc,FileNotFoundError):
        return 'Arquivo ou pasta não encontrado. Confira se foi movido.'
    if isinstance(exc,FileExistsError):
        return 'O destino já existe. Nenhum arquivo foi substituído.'
    if getattr(exc,'winerror',0) in (32,33):
        return 'Arquivo bloqueado. Feche o programa que o está usando.'
    if getattr(exc,'winerror',0)==206:
        return 'Caminho longo demais. Use uma pasta mais curta.'
    if isinstance(exc,PermissionError):
        return 'Acesso negado. Confira as permissões da pasta e do arquivo.'
    if getattr(exc,'errno',None)==errno.ENOSPC or getattr(exc,'winerror',0)==112:
        return 'Sem espaço em disco para salvar a imagem.'
    if isinstance(exc,(OSError,SyntaxError,EOFError)) and isinstance(exc.__cause__,UnidentifiedImageError):
        return 'Não foi possível reconhecer os dados da imagem.'
    if isinstance(exc,UnidentifiedImageError) or (isinstance(exc,(OSError,SyntaxError,EOFError))
            and not getattr(exc,'errno',None) and etapa=='Leitura'):
        return f'Não foi possível ler o {fmt}. Pode estar incompleto ou danificado.'
    if isinstance(exc,ValueError) and str(exc) in ('Imagem alterada','Imagem grande demais','Imagem animada'):
        return str(exc)
    return f'Falha na etapa {etapa}. Consulte o relatório.'


def detalhe(exc):
    if exc is None:
        return 'Validação do resultado'
    frames = traceback.extract_tb(exc.__traceback__)
    site = ' > '.join(f'{Path(f.filename).name}:{f.lineno}' for f in frames[-5:]
                      if re.fullmatch(r'[\w.-]+\.pyw?',Path(f.filename).name))
    code = getattr(exc,'winerror',None) or getattr(exc,'errno',None)
    return type(exc).__name__ + (f' ({code})' if isinstance(code,int) else '') + ' '+site


def relatorio(opcoes,erros):
    return '\n'.join([f'Tucano {VERSION} | Windows {platform.version()} | Pillow {Image.__version__}',
                      opcoes, f'Falhas registradas: {len(erros)}', *erros])
