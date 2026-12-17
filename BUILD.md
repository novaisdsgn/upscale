# Reproduzir o aplicativo Windows x64

Use uma cópia nova das fontes. Trabalhe em uma pasta curta, com acesso de escrita. Use uv e execute Preparar.cmd na raiz. O coletor de licenças confere o Python 3.11.16 gerenciado pelo uv. Uma versão distinta exige nova conferência dos avisos. Para verificar JavaScript, use Node.js.

## Verificações e pacote

No PowerShell, na raiz do projeto, execute as linhas abaixo em ordem. Interrompa se uma etapa falhar. O diretório de trabalho deve estar vazio para evitar o reaproveitamento de módulos.

```powershell
$raiz = (Get-Location).Path
$t = Join-Path $raiz '_TRABALHO_DesignBR\entrega'
if (Test-Path -LiteralPath $t) { throw 'Use uma pasta de compilação nova.' }
New-Item -ItemType Directory -Path "$t\setup" | Out-Null
$env:TEMP = $t
$env:TMP = $t
$env:PYINSTALLER_CONFIG_DIR = "$t\cache"
$py = "$raiz\.venv\Scripts\python.exe"
Set-Location tools\fila-prompts
& $py -B -m unittest discover
node --check ui\fila.js
node --check ui\upscale.js
& $py -B release\collect_licenses.py
& $py -B -m PyInstaller --distpath "$t\dist" --workpath "$t\build" release\upscale.spec
Copy-Item -LiteralPath release\licenses -Destination "$t\dist\Upscale" -Recurse
Copy-Item -LiteralPath release\Automacao.md -Destination "$t\dist\Upscale"
& "$t\dist\Upscale\UpscaleCLI.exe" status
```

O status antes da instalação deve informar engine_present falso. Não inclua motor, modelos, Python de desenvolvimento, perfis, bancos, segredos ou arquivos de trabalho. A interface precisa das três pastas de arquitetura do WebView2Loader, inclusive em x64. O instalador verifica os componentes do Windows.

## Instalador

Baixe o [NSIS 3.13 ZIP oficial](https://sourceforge.net/projects/nsis/files/NSIS%203/3.13/nsis-3.13.zip/download) e salve como `_TRABALHO_DesignBR\entrega\setup\nsis-official.zip`. O script compara o hash esperado. Ainda em tools/fila-prompts, execute primeiro a prova isolada.

```powershell
& $py -I -B release\setup_build.py --prova
if ($LASTEXITCODE -ne 0) { throw 'Falha na prova do instalador.' }
& $py -I -B release\setup_build.py
Copy-Item -LiteralPath "$t\Upscale-Setup.exe" -Destination "$t\Tucano-Setup.exe"
Get-FileHash "$t\Tucano-Setup.exe"
```

A prova usa uma pasta temporária, sem registrar atalhos nem o menu do Windows. Ela requer internet para baixar o motor oficial. A instalação real oferece os atalhos e o menu opcionais. Antes de distribuir uma nova versão, confira o aplicativo em um perfil Windows limpo e verifique termos, compatibilidade, créditos, versões e hashes. Não publique o diretório de trabalho.

## Página de download

O site está em docs e pode ser servido pelo GitHub Pages a partir do branch principal. Para a versão 1.0.6, o script do site usa o repositório da URL do Pages, a tag v1.0.6 e os anexos Tucano-Setup.exe, Tucano-Fontes.zip, Tucano-Automacao.md e SHA256SUMS.txt. Localmente, o site espera os quatro arquivos ao lado da pasta do projeto, dois níveis acima de docs/index.html. Ajuste os nomes e a tag para versões futuras.
