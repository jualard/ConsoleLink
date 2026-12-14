@echo off
setlocal
cd /d "%~dp0"
title Compilando ConsoleLink

set "PY=py -3"
%PY% --version >nul 2>&1 || set "PY=python"
%PY% --version >nul 2>&1 || (
  echo No se encontro Python. Instalalo desde https://www.python.org
  echo y marca la casilla "Add Python to PATH".
  goto :error
)

if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv || goto :error
set "VPY=.venv\Scripts\python.exe"

echo Instalando dependencias...
"%VPY%" -m pip install --upgrade pip customtkinter pyinstaller || goto :error

set "ICONO="
if exist "build\icon.ico" set ICONO=--icon "build\icon.ico" --add-data "build\icon.ico;."
if exist "icon.ico" set ICONO=--icon "icon.ico" --add-data "icon.ico;."

echo Compilando...
"%VPY%" -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name ConsoleLink --collect-all customtkinter %ICONO% consolelink.py || goto :error

echo.
echo Listo: dist\ConsoleLink.exe
pause
exit /b 0

:error
echo.
echo La compilacion fallo. Revisa los mensajes de arriba.
pause
exit /b 1
