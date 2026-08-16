@echo off
title POSTER - Model Management
cd /d "%~dp0"
echo ============================================
echo   POSTER - starting up
echo ============================================
echo.
where py >nul 2>&1
if %errorlevel%==0 ( set PY=py ) else ( set PY=python )
echo Installing Flask if needed...
%PY% -m pip install flask --quiet
echo.
echo   Site  : http://127.0.0.1:5000
echo   Admin : http://127.0.0.1:5000/admin   (password: POSTERBOYX)
echo.
echo Leave this window OPEN while using the site.
echo Press Ctrl+C here to stop.
echo.
start "" http://127.0.0.1:5000
%PY% app.py
pause
