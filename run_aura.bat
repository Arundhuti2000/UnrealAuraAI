@echo off
TITLE Unreal Aura AI Launcher
echo ==================================================
echo       Unreal Aura AI - Auto Installer
echo ==================================================
echo.

:: 1. Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ from python.org
    pause
    exit /b
)

:: 2. Create Virtual Environment if missing
if not exist "venv" (
    echo [INFO] Creating Python virtual environment (venv)...
    python -m venv venv
)

:: 3. Activate Virtual Environment
echo [INFO] Activating virtual environment...
call venv\Scripts\activate

:: 4. Install Dependencies
echo [INFO] Checking/Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b
)

:: 5. Run the App
echo.
echo [SUCCESS] Setup complete! Launching Aura AI...
echo.
echo NOTE: Browser will open automatically.
echo Press Ctrl+C in this window to stop the server.
echo.
streamlit run aura_ui.py

pause
