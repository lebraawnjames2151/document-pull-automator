@echo off
setlocal
cd /d "%~dp0"
title Document Puller

if exist ".venv\Scripts\docpull-web.exe" goto start

echo First-time setup. This takes a few minutes and only happens once.
echo.
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopython
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul || goto nopython

%PY% -m venv .venv || goto fail
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -e . || goto fail
".venv\Scripts\python.exe" -m playwright install chromium || goto fail
echo.
echo Setup finished.

:start
echo.
echo Starting Document Puller. A browser tab will open.
echo Keep this window open while you use it. Close it to stop.
echo.
".venv\Scripts\docpull-web.exe"
pause
exit /b 0

:nopython
echo Python 3.10 or newer is not installed.
echo Install it from https://www.python.org/downloads/ and tick
echo "Add python.exe to PATH" on the first installer screen. Then run this file again.
pause
exit /b 1

:fail
echo.
echo Setup failed. The messages above say why.
echo Delete the .venv folder in this folder before trying again.
pause
exit /b 1
