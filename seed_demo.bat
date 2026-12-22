@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python manage.py seed_demo
echo.
echo Done. Refresh the Discover page.
pause
