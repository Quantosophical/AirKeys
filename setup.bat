@echo off
echo ===================================================
echo AIRKEYS Setup - Hand-tracked Piano Synthesizer
echo ===================================================

echo Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH.
    echo Please install Python 3.8 to 3.11 and try again.
    pause
    exit /b
)

echo.
echo Installing requirements via pip...
python -m pip install --upgrade pip
python -m pip install opencv-python mediapipe pygame-ce midiutil pedalboard soundfile numpy scipy

echo.
echo Setup complete. You can now run AIRKEYS!
echo Command: python airkeys.py
pause
