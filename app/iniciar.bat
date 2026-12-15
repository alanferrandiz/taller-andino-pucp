@echo off
cd /d "%~dp0"
python -m pip install --quiet flask
if exist configuracion.env python -m pip install --quiet pyodbc
start "" http://127.0.0.1:5000
python app.py
pause
