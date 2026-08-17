@echo off
title QUANT EDGE - Options Dashboard
echo.
echo  ======================================
echo   QUANT EDGE - Starting Dashboard...
echo  ======================================
echo.

cd /d "%~dp0"

echo  [1/3] Starting Backend...
start "QUANT EDGE Backend" /min cmd /k "cd /d "%~dp0" && python -m uvicorn main:app --port 8000"

echo  Waiting 6 seconds for backend to boot...
ping 127.0.0.1 -n 7 > nul

echo  [2/3] Starting Frontend...
start "QUANT EDGE Frontend" /min cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo  Waiting 8 seconds for frontend to boot...
ping 127.0.0.1 -n 9 > nul

echo  [3/3] Opening browser...
start "" http://localhost:3000

echo.
echo  ======================================
echo   Dashboard is LIVE!
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:3000
echo  ======================================
echo.
echo  Keep the two minimized windows open.
echo  To stop everything, run stop.bat
echo.
pause
