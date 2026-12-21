"""Valida o motor local ou baixa somente o arquivo fixado do lançamento oficial."""
from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import sys
from urllib.request import urlopen
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
MOTOR = BASE / "motor"
URL = ("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/"
       "realesrgan-ncnn-vulkan-20220424-windows.zip")
SHA = "abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d"
HASHES = json.loads((BASE/"realesrgan-0.2.5.0.sha256.json").read_text("utf-8"))


def verify(folder):
    if folder.is_symlink() or folder.resolve() != folder:
        raise ValueError("Use uma pasta local sem redirecionamento.")
    if any(p.is_symlink() for p in folder.rglob('*')):
        raise ValueError("Link inesperado no motor.")
    if {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()} != set(HASHES):
        raise ValueError("Conjunto inesperado de arquivos em tools/motor. Verifique a pasta.")
    for name, expected in HASHES.items():
        with (folder/name).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest() != expected:
                raise ValueError("Arquivo do motor divergente: "+name)


def main():
    if MOTOR.exists():
        verify(MOTOR)
    else:
        print("Baixando Real-ESRGAN do projeto oficial...", file=sys.stderr, flush=True)
        with tempfile.TemporaryDirectory(dir=BASE) as temp:
            zip_path = Path(temp)/"motor.zip"
            with urlopen(URL,timeout=60) as response, zip_path.open('xb') as f:
                while data := response.read(1024*256):
                    if f.tell()+len(data)>45474481:
                        raise ValueError("Tamanho do download inesperado.")
                    f.write(data)
            with zip_path.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=SHA:
                    raise ValueError("O download não corresponde ao pacote oficial esperado.")
            stage=Path(temp)/'motor'
            with ZipFile(zip_path) as archive:
                for name in HASHES:
                    entries=[n for n in archive.namelist() if n==name or n.endswith('/'+name)]
                    if len(entries)!=1 or '..' in Path(name).parts or Path(name).anchor:
                        raise ValueError("Estrutura do motor inesperada.")
                    target=stage/name
                    target.parent.mkdir(parents=True,exist_ok=True)
                    with archive.open(entries[0]) as src, target.open('xb') as dst:
                        shutil.copyfileobj(src,dst)
            verify(stage)
            stage.rename(MOTOR)
    print("Motor e modelos conferidos.", file=sys.stderr)


if __name__=='__main__':
    main()
