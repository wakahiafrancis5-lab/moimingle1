@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python -c "import secrets; print(); print(secrets.token_urlsafe(60)); print()"
echo Copy the long text above into the DJANGO_SECRET_KEY variable.
pause
