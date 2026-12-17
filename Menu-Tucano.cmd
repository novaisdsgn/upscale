@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe exit /b 1
.venv\Scripts\python.exe -E -s -B tools\fila-prompts\menu_selecao.py --ativar
if errorlevel 1 exit /b 1
start "" ".venv\Scripts\pythonw.exe" -E -s -B "tools\fila-prompts\menu_selecao.py"
