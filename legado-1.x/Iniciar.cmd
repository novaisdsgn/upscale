@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe call Preparar.cmd
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -E -B tools\fila-prompts\fila_flow.pyw
if errorlevel 1 pause
