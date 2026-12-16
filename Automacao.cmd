@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Execute Preparar.cmd primeiro. 1>&2
  exit /b 4
)
.venv\Scripts\python.exe -E -B tools\fila-prompts\automacao.py %*
exit /b %errorlevel%
