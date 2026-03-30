@echo off
echo ===================================================
echo AIRKEYS V3 - Production Build Script
echo ===================================================

echo Installing PyInstaller...
python -m pip install pyinstaller

echo.
echo Building executable (One-Dir mode for MediaPipe stability)...
pyinstaller --noconfirm --log-level=WARN ^
    --onedir ^
    --windowed ^
    --add-data="hand_landmarker.task;." ^
    --collect-all mediapipe ^
    --hidden-import="mediapipe.tasks.c" ^
    --hidden-import="mediapipe.tasks.python.core.mediapipe_c_bindings" ^
    --icon=NONE ^
    --name="AIRKEYS" ^
    airkeys.py

echo.
echo Build complete. 
echo You can run the application directly from: dist\AIRKEYS\AIRKEYS.exe
pause
