@echo off
setlocal
cd /d "%~dp0"
REM Genera dist\MagicDescriptor.exe (un solo archivo, sin consola).
REM Requisito: Python 3.9+ de python.org (marcando "Add Python to PATH").

set PY=py
where py >nul 2>nul || set PY=python
where %PY% >nul 2>nul || (
  echo No se encontro Python. Instalalo desde https://www.python.org/downloads/
  pause & exit /b 1
)

%PY% -m venv .venv || (pause & exit /b 1)
call .venv\Scripts\activate.bat
python -m pip install --quiet --upgrade pip pyinstaller || (pause & exit /b 1)
python -m PyInstaller --onefile --windowed --clean --noconfirm --name MagicDescriptor magic_descriptor.py || (pause & exit /b 1)

echo.
echo Listo: %cd%\dist\MagicDescriptor.exe
pause
