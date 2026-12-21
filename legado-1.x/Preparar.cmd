@echo off
setlocal
cd /d "%~dp0"
set "PYTHONNOUSERSITE=1"
set "PYTHONDONTWRITEBYTECODE=1"
if exist .venv\Scripts\python.exe goto packages
where uv.exe >nul 2>nul
if errorlevel 1 goto usepy
uv venv --python 3.11.16 --managed-python .venv
if errorlevel 1 goto fail
goto packages
:usepy
where py.exe >nul 2>nul
if errorlevel 1 goto missing
py -3.11 -I -B -c "import sys; assert sys.maxsize>2**32"
if errorlevel 1 goto missing
py -3.11 -I -B -m venv .venv
if errorlevel 1 goto fail
:packages
where uv.exe >nul 2>nul
if errorlevel 1 goto pip
uv pip install --python .venv\Scripts\python.exe -r tools\fila-prompts\release\requirements.txt
if errorlevel 1 goto fail
goto engine
:pip
.venv\Scripts\python.exe -I -B -m pip install -r tools\fila-prompts\release\requirements.txt
if errorlevel 1 goto fail
:engine
.venv\Scripts\python.exe -I -B tools\preparar_motor.py
if errorlevel 1 goto fail
echo Pronto. Abra Iniciar.cmd para usar o Tucano.
exit /b 0
:missing
echo Instale uv ou Python 3.11 x64 com o iniciador py. Consulte README.md.
:fail
echo Falha na preparacao. Confira a mensagem acima.
pause
exit /b 1
