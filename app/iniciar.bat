@echo off
cd /d "%~dp0"
python -m pip install --quiet flask "pyjwt[crypto]"
if exist configuracion.env python -m pip install --quiet pyodbc
start "" http://localhost:5000
python app.py
pause
