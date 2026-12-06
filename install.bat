@echo off
cd /d "%~dp0"
py -3 -m pip install --upgrade yt-dlp
if errorlevel 1 (
  echo Installation failed. Install Python 3 first, then try again.
  pause
  exit /b 1
)
echo Installation completed.
pause
