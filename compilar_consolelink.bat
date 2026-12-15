@echo off
cd /d "%~dp0"
set PY=
py -c "" >nul 2>nul && set PY=py
if not defined PY python -c "" >nul 2>nul && set PY=python
if not defined PY (
  echo No encontre Python. Instalalo desde https://www.python.org/downloads/
  echo y marca la casilla "Add python.exe to PATH".
  pause
  exit /b 1
)
if not exist consolelink.py (
  echo Falta consolelink.py en esta carpeta.
  pause
  exit /b 1
)
%PY% -m pip install --upgrade pyinstaller customtkinter || goto error
set ICONO=
if exist icon.ico set ICONO=--icon icon.ico --add-data "icon.ico;."
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all customtkinter %ICONO% --name ConsoleLink consolelink.py || goto error
echo.
echo Portable listo: dist\ConsoleLink.exe
set "ISCC="
for %%D in ("%ProgramFiles%" "%ProgramFiles(x86)%" "%LOCALAPPDATA%\Programs") do for %%V in (6 7) do if exist "%%~D\Inno Setup %%V\ISCC.exe" set "ISCC=%%~D\Inno Setup %%V\ISCC.exe"
if not defined ISCC (
  echo Para crear el instalador, instala Inno Setup desde https://jrsoftware.org/isdl.php
  pause
  exit /b 0
)
"%ISCC%" consolelink.iss || goto error
echo.
echo Instalador listo: salida\ConsoleLink-Setup-2.1.0.exe
pause
exit /b 0
:error
echo.
echo Fallo la compilacion. Toma una captura de las lineas de arriba.
pause
exit /b 1
