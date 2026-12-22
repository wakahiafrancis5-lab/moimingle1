@echo off
title MoiMingle
cd /d "%~dp0"
if not exist venv\Scripts\activate.bat (
  echo Please run setup.bat first.
  pause
  exit /b 1
)
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
python manage.py migrate --noinput
echo.
echo  MoiMingle is running at http://127.0.0.1:8000  (close this window to stop)
echo.
start "" http://127.0.0.1:8000
python manage.py runserver 127.0.0.1:8000
pause
