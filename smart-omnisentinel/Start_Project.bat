@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set OLLAMA_MODELS=%~dp0models\ollama
set "PATH=%~dp0..\.venv\Scripts;%PATH%"
set "PYTHONUTF8=1"
set "YOLO_CONFIG_DIR=%~dp0data\ultralytics"
color 0A
title SmartOmniSentinel Project Launcher

echo ========================================================
echo         SMART OMNI SENTINEL - PROJECT LAUNCHER
echo ========================================================
echo.
docker compose up -d --wait postgres || exit /b 1
python -m alembic upgrade head || exit /b 1
python create_admin.py || exit /b 1

echo Starting SmartOmniSentinel at http://127.0.0.1:8765/dashboard/
powershell -NoProfile -Command "try { if ((Invoke-RestMethod 'http://127.0.0.1:8765/openapi.json' -TimeoutSec 2).info.title -eq 'SmartOmniSentinel') {exit 0} } catch {}; exit 1"
if errorlevel 1 start "SmartOmniSentinel Backend" python -m uvicorn api.main:app --host 127.0.0.1 --port 8765
powershell -NoProfile -Command "for ($i=0;$i -lt 30;$i++) { try { $spec=Invoke-RestMethod 'http://127.0.0.1:8765/openapi.json' -TimeoutSec 2; if ($spec.info.title -eq 'SmartOmniSentinel' -and (Invoke-RestMethod 'http://127.0.0.1:8765/api/v1/health/ready').status -eq 'ready') {exit 0} } catch {} Start-Sleep 1 }; exit 1" || exit /b 1
start "" http://127.0.0.1:8765/dashboard/

if /I "%~1"=="replay" goto demo
if /I "%~1"=="class" goto sourceMenu
echo Starting laptop webcam on CAM-01...
powershell -NoProfile -Command "if ((Test-Path 'dashboard/cam_laptop.jpg') -and ((Get-Date) - (Get-Item 'dashboard/cam_laptop.jpg').LastWriteTime).TotalSeconds -lt 5) {exit 0}; exit 1"
if errorlevel 1 start "SmartOmniSentinel Webcam" python scripts/demo_ingest.py --video 0 --camera "Laptop Webcam" --live_frame dashboard/cam_laptop.jpg --engine pose --no-llm
:sourceMenu
echo Optional second source for CAM-02:
echo [0] No second source
echo [1] Recorded fight detection sample
echo [2] Local video file
echo [3] DroidCam mobile phone
choice /C 0123 /N /T 10 /D 0 /M "Select second source [0-3] (default 0): "
if errorlevel 4 goto mobile
if errorlevel 3 goto file
if errorlevel 2 goto demo
exit /b 0

:demo
set "VIDEO=data/class_demo/file_003771.mp4"
set "CAMERA=Recorded Sample"
goto ingest

:file
set /p "VIDEO=Enter video file path: "
if not exist "%VIDEO%" exit /b 1
set "CAMERA=Local Video"
goto ingest

:mobile
set /p "DROID_IP=Enter the DroidCam IP address: "
set "VIDEO=http://%DROID_IP%:4747/video"
set "CAMERA=Main Entrance"

:ingest
python scripts/demo_ingest.py --video "%VIDEO%" --camera "%CAMERA%" --live_frame dashboard/cam_mobile.jpg --engine pose --no-llm
