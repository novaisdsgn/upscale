@echo off
if "%~1"=="" exit /b 1
start "" "%~dp0tucano.exe" --ampliar "%~f1"
