@echo off
title QUANT EDGE - Shutting Down
echo.
echo  Stopping QUANT EDGE Dashboard...
echo.
taskkill /FI "WINDOWTITLE eq QUANT EDGE Backend*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq QUANT EDGE Frontend*" /F >nul 2>&1
taskkill /F /IM uvicorn.exe >nul 2>&1

echo  Done. All processes stopped.
timeout /t 2 /nobreak > nul
