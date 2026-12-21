"""Recolhe só licenças de dependências conhecidas no ambiente isolado do build."""
from importlib.metadata import distribution, version
from pathlib import Path
import sys

OUT = Path(__file__).resolve().with_name("licenses")
# Pacotes sem LICENSE no wheel ou com SDK externo exigem rever os avisos na troca.
EXTERNAL = {
    "pythonnet": "3.0.5",
    "clr-loader": "0.2.10",
    "pywebview": "4.4.1",
    "proxy-tools": "0.1.0",
}
SOURCES = {
    "bottle": "licenses/LICENSE",
    "cffi": "licenses/LICENSE",
    "pillow": "licenses/LICENSE",
    "psutil": "LICENSE",
    "pycparser": "licenses/LICENSE",
    "pyinstaller": "licenses/COPYING.txt",
    "pywebview": "LICENSE",
    "typing_extensions": "licenses/LICENSE",
    "packaging": "licenses/LICENSE",
    "setuptools": "licenses/LICENSE",
}
SUPPLEMENTS = {
    "pywin32": ["licenses/win32/License.txt", "licenses/com/License.txt"],
    "packaging": ["licenses/LICENSE.APACHE", "licenses/LICENSE.BSD"],
}
STATIC = (
    "clr-loader expat glslang libffi libwebp-PATENTS libwebp ncnn NSIS OpenSSL "
    "proxy-tools pythonnet Real-ESRGAN-ncnn-vulkan Real-ESRGAN SPIRV-Headers "
    "SPIRV-Tools stb TERMS WebView2-LICENSE WebView2-NOTICE zlib CREDITOS"
).split()


def collect():
    for name in STATIC:
        if not (OUT / (name + ".txt")).is_file():
            raise SystemExit(f"Aviso de terceiro ausente: {name}")
    for name, expected in EXTERNAL.items():
        if version(name) != expected:
            raise SystemExit(f"Revisar licença externa de {name} antes de mudar a versão.")
    if sys.version_info[:3] != (3, 11, 16):
        raise SystemExit("Conferir licença do interpretador e de suas DLLs antes da troca.")
    python = (Path(sys.base_prefix) / "LICENSE.txt").read_bytes()
    if b"Additional Conditions for this Windows binary build" not in python:
        raise SystemExit("Verificar os termos da distribuição Python para Windows.")
    files = {"Python.txt": python}
    for package in sorted(set(SOURCES) | set(SUPPLEMENTS)):
        dist = distribution(package)
        parts = []
        paths = ([SOURCES[package]] if package in SOURCES else []) + SUPPLEMENTS.get(package, [])
        for source in paths:
            found = [f for f in dist.files or []
                     if f.parts[0].endswith(".dist-info") and "/".join(f.parts[1:]) == source]
            if len(found) != 1:
                raise SystemExit(f"Licença ausente ou ambígua em {package} / {source}")
            parts.append(found[0].read_binary())
        files[package + ".txt"] = b"\n\n".join(parts)
    versions = sorted(set(EXTERNAL) | set(SOURCES) | set(SUPPLEMENTS))
    index = [f"CPython {sys.version.split()[0]}"]
    index += [f"{name} {version(name)}" for name in versions]
    files["VERSOES.txt"] = ("\n".join(index) + "\n").encode("utf8")
    for filename, data in files.items():
        (OUT / filename).write_bytes(data)
    print(f"Licenças verificadas no build: {len(files)} geradas, {len(STATIC)} externas.")


if __name__ == "__main__":
    collect()
