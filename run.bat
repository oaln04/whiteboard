@echo off
cd /d "%~dp0"

if not exist venv\Scripts\python.exe (
    echo Virtual environment not found.
    echo Run setup first:
    echo python -m venv venv
    echo venv\Scripts\activate
    echo python -m pip install -r requirements.txt
    pause
    exit /b
)

venv\Scripts\python.exe app.py
pause