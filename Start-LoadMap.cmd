@echo off
cd /d "%~dp0frontend" || exit /b 1
if not exist "node_modules\.bin\vite.cmd" (
  echo Install the frontend dependencies with npm ci in the frontend folder first.
  pause
  exit /b 1
)
echo LoadMap runs at http://127.0.0.1:5173/ . Use the same browser profile for your saved buildings.
echo Keep this window open while using the map.
call npm.cmd run dev -- --open
if errorlevel 1 pause
