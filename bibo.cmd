@echo off
rem Bibo launcher.
rem Double-click this file to open the interactive shell (REPL).
rem To run a program:  bibo.cmd examples\hello.bibo
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel% equ 0 (
    python -m bibo %*
) else (
    py -m bibo %*
)
