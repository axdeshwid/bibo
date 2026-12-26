@echo off
rem Bibo launcher.
rem Double-click this file to open the interactive shell (REPL).
rem To run a program:  bibo run examples\hello.bibo
setlocal
set "BIBO_HOME=%~dp0"
if defined PYTHONPATH (
    set "PYTHONPATH=%BIBO_HOME%;%PYTHONPATH%"
) else (
    set "PYTHONPATH=%BIBO_HOME%"
)
rem Find python.exe (or the py launcher) on PATH with cmd's own lookup instead
rem of starting another process. -S skips Python's site module: Bibo needs only
rem the standard library, so this saves startup time.
set "BIBO_PY="
for %%I in (python.exe) do if not defined BIBO_PY if exist "%%~$PATH:I" set "BIBO_PY=%%~$PATH:I"
if defined BIBO_PY goto run_python
for %%I in (py.exe) do if exist "%%~$PATH:I" set "BIBO_PY=%%~$PATH:I"
if not defined BIBO_PY goto no_python
"%BIBO_PY%" -3 -S "%BIBO_HOME%bibo\launcher.py" %*
exit /b %errorlevel%
:run_python
"%BIBO_PY%" -S "%BIBO_HOME%bibo\launcher.py" %*
exit /b %errorlevel%
:no_python
echo Bibo needs Python 3.10 or newer. Install it from https://www.python.org/downloads/
echo During setup, tick "Add python.exe to PATH".
exit /b 1
