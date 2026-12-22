@echo off
title MoiMingle - One-time setup
cd /d "%~dp0"
echo.
echo  ===== MoiMingle one-time setup =====
echo.
set PY=python
where python >nul 2>nul
if errorlevel 1 (
  where py >nul 2>nul
  if errorlevel 1 (
    echo Python was not found. Install Python 3.12 from https://www.python.org/downloads/
    echo IMPORTANT: tick "Add python.exe to PATH" during install, then run setup.bat again.
    pause
    exit /b 1
  )
  set PY=py
)
echo [1/4] Creating virtual environment...
%PY% -m venv venv
if errorlevel 1 ( echo Failed to create venv. & pause & exit /b 1 )
call venv\Scripts\activate.bat
echo [2/4] Installing packages (this takes a minute or two)...
python -m pip install --upgrade pip -q
pip install -r requirements.txt -q
if errorlevel 1 ( echo Package install failed. Check your internet and try again. & pause & exit /b 1 )
echo [3/4] Preparing the database...
python manage.py migrate
python manage.py bootstrap
echo [4/4] Starting MoiMingle...
echo.
echo  Open http://127.0.0.1:8000  (opening it for you now)
echo  Admin login: register with admission number CPE/3671/25 to set your password.
echo  Next time just run start.bat
echo.
start "" http://127.0.0.1:8000
python manage.py runserver 127.0.0.1:8000
pause
