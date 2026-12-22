@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python manage.py remove_demo
pause
