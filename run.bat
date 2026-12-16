@echo off
title Barangay Connect - Local Server
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found at "%~dp0venv".
    echo Please create it first:
    echo   python -m venv venv
    echo   venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

echo ============================================
echo   Barangay Connect - Starting Server...
echo   URL: http://127.0.0.1:8000/
echo   Browser will open automatically once ready.
echo   Press Ctrl+C to stop the server.
echo ============================================
echo.

start "" /b "venv\Scripts\python.exe" -c "import socket, time, webbrowser; exec('''\nfor _ in range(150):\n    try:\n        with socket.create_connection(('127.0.0.1', 8000), timeout=0.5):\n            webbrowser.open('http://127.0.0.1:8000/')\n            break\n    except OSError:\n        time.sleep(0.2)\n''')"

"venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000 --noreload

echo.
pause
