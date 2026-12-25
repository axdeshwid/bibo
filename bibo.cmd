@echo off
rem Bibo baslatici.
rem Cift tiklayinca etkilesimli kabuk (REPL) acilir.
rem Dosya calistirmak icin:  bibo.cmd examples\hello.bibo
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel% equ 0 (
    python -m bibo %*
) else (
    py -m bibo %*
)
