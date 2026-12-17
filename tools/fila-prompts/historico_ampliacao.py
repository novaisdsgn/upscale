"""Índice local de conteúdo. Não grava nomes, caminhos nem imagens."""
from contextlib import closing, contextmanager
import hashlib
import os
from pathlib import Path
import sqlite3

from PIL import Image

from temporarios import redirecionado
from upscale_interativo import identidade


def assinatura(path):
    before = identidade(path)
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").digest()
    if identidade(path) != before:
        raise OSError("Arquivo alterado durante a leitura")
    return digest


def chave(path):
    return hashlib.sha256(os.path.normcase(str(path)).encode("utf-8")).digest()


@contextmanager
def banco():
    base = Path(os.environ["LOCALAPPDATA"]) / "DesignBRUpscale" / "ampliacao"
    base.mkdir(parents=True, exist_ok=True)
    db = base / "resultados.sqlite3"
    if redirecionado(base.parent) or redirecionado(base) or (
            os.path.lexists(db) and redirecionado(db)):
        raise OSError("Histórico redirecionado")
    with closing(sqlite3.connect(db, timeout=2)) as con:
        con.execute("PRAGMA trusted_schema=OFF")
        con.execute("""CREATE TABLE IF NOT EXISTS resultados(
            destino BLOB PRIMARY KEY, entrada BLOB, saida BLOB,
            escala INTEGER, rapido INTEGER, largura INTEGER, altura INTEGER)""")
        con.execute("CREATE INDEX IF NOT EXISTS por_saida ON resultados(saida)")
        con.execute("CREATE INDEX IF NOT EXISTS por_entrada ON resultados(entrada)")
        yield con


def registrar(entrada, dest, escala, rapido, width, height):
    digest = assinatura(dest)
    with banco() as con, con:
        con.execute("INSERT OR REPLACE INTO resultados VALUES(?,?,?,?,?,?,?)",
                    (chave(dest), entrada, digest, escala, rapido, width, height))


def registrado(con, path):
    return con.execute("SELECT 1 FROM resultados WHERE destino=?", (chave(path),)).fetchone()


def dimensoes(path):
    try:
        with Image.open(path, formats=("JPEG","PNG","WEBP")) as im:
            return im.size
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def conferir(src, dest, escala, rapido, width, height):
    digest = assinatura(src)
    with banco() as con:
        if con.execute("SELECT 1 FROM resultados WHERE saida=? LIMIT 1", (digest,)).fetchone():
            return digest, "Já ampliada"
        if src.parent.name.casefold() == "upscaled":
            original = src.parent.parent / src.name
            if original.is_file() and not redirecionado(original) and not registrado(con, src):
                base = dimensoes(original)
                if base and any((width,height)==(base[0]*n,base[1]*n) for n in (2,3)):
                    return digest, "Possível ampliação"
        if dest == src:
            return digest, None
        if (dest.is_file() and not redirecionado(dest) and not registrado(con,dest)
                and dimensoes(dest) == (width*escala,height*escala)):
            return digest, "Possível cópia"
        copies = dict(con.execute(
            "SELECT destino,saida FROM resultados WHERE entrada=? AND escala=? AND rapido=? "
            "AND largura=? AND altura=?",
            (digest, escala, rapido, width*escala, height*escala)))
        if copies:
            # Os nomes vêm do diretório validado, nunca de um caminho lido do banco.
            for candidate in dest.parent.iterdir():
                output = copies.get(chave(candidate))
                if (output and candidate.is_file() and not redirecionado(candidate)
                        and assinatura(candidate) == output):
                    return digest, "Cópia pronta"
    return digest, None
