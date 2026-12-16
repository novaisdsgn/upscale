# Empacotar somente a interface, dependências importadas e componentes verificados.
import hashlib
import json
from pathlib import Path
import os
import sys

release = Path(SPECPATH)
base = release.parent
tools = base.parent
motor = tools / 'motor'
manifest = tools/'realesrgan-0.2.5.0.sha256.json'
expected = json.loads(manifest.read_text('utf8'))
selected = ['realesrgan-ncnn-vulkan.exe'] + [
    'models/'+model+ext for model in ('realesr-animevideov3-x2','realesr-animevideov3-x3','realesrgan-x4plus')
    for ext in ('.bin','.param')]
for filename in selected:
    with (motor/filename).open('rb') as src:
        if hashlib.file_digest(src,'sha256').hexdigest() != expected[filename]:
            raise ValueError('Componente divergente: '+filename)
generated = Path(workpath)/'verified'
generated.mkdir(exist_ok=True)
(generated/manifest.name).write_text(json.dumps({k:expected[k] for k in selected}),encoding='utf8')
# Somente o manifesto. O instalador obtém o motor do autor.
files = [(str(generated/manifest.name),'.')]
files.extend((str(base/'ui'/f),'ui') for f in ['fila.js','upscale.js','fila.css','interface.html'])

def analyse(script, gui):
    return Analysis([str(base/script)],pathex=[str(base),str(tools)],
        datas=files if gui else [],hiddenimports=['webview.platforms.edgechromium','webview.platforms.winforms'] if gui else [],
        excludes=['tkinter','PyQt5','PyQt6','PySide2','PySide6','wx','gi','pytest','IPython','numpy','matplotlib'],
        noarchive=False)

gui = analyse('fila_flow.pyw', True)
cli = analyse('automacao.py', False)
def exe(a, name, console):
    return EXE(PYZ(a.pure), a.scripts, [], exclude_binaries=True, name=name, console=console,
               upx=False, icon=str(release/'upscale.ico'), version=str(release/'version.txt'))
def ship(toc):
    for dest, source, typ in toc:
        name = Path(dest).name.lower()
        # Windows 10/11 fornece o UCRT. O instalador confere o VC++ do sistema.
        # O pywebview 4.4.1 confere os três diretórios do loader até em máquinas x64.
        if name.startswith(('vcomp','vcruntime','msvcp','api-ms-win-','ucrtbase')) and name.endswith('.dll'):
            continue
        if name in ('fila.json','origem.txt','ativo') or name.endswith(('.db','.sqlite3','.pyw','.lnk')):
            raise ValueError('Arquivo privado no pacote')
        yield (dest, source, typ)

bundle = COLLECT(exe(gui,'Upscale',False),exe(cli,'UpscaleCLI',True),
                 list(ship(gui.binaries+gui.datas+cli.binaries+cli.datas)),upx=False,name='Upscale')

# Impedir lançamento com o editor e o armazenamento de compilações diferentes.
from PyInstaller.archive.readers import CArchiveReader
import marshal
for name in ['Upscale','UpscaleCLI']:
    archive = CArchiveReader(str(Path(DISTPATH)/'Upscale'/(name+'.exe')))
    pyz = archive.open_embedded_archive('PYZ.pyz')
    if b'with_revision' not in marshal.dumps(pyz.extract('storage')):
        raise ValueError('Armazenamento antigo. Use um diretório de build novo.')
    if name == 'Upscale' and b'with_revision' not in archive.extract('fila_flow'):
        raise ValueError('Interface antiga. Use um diretório de build novo.')
