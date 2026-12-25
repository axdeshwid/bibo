@echo off
rem Bibo launcher.
rem Double-click this file to open the interactive shell (REPL).
rem To run a program:  bibo examples\hello.bibo
setlocal
set "BIBO_HOME=%~dp0"
set "BIBO_PY="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 set "BIBO_PY=py -3"
if not defined BIBO_PY (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if not errorlevel 1 set "BIBO_PY=python"
)
if not defined BIBO_PY (
    echo Bibo needs Python 3.10 or newer. Install it from https://www.python.org/downloads/
    echo During setup, tick "Add python.exe to PATH".
    exit /b 1
)
if defined PYTHONPATH (
    set "PYTHONPATH=%BIBO_HOME%;%PYTHONPATH%"
) else (
    set "PYTHONPATH=%BIBO_HOME%"
)
%BIBO_PY% -m bibo %*
exit /b %errorlevel%
