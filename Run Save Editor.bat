@echo off
title GoF2 Remake Save Editor
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 gof2_save_editor.py %*
    goto :eof
)
where python >nul 2>nul
if %errorlevel%==0 (
    python gof2_save_editor.py %*
    goto :eof
)
echo Python is not installed.
echo Get it free from https://www.python.org/downloads/
echo While installing, tick "Add python.exe to PATH". Then double-click this file again.
pause
