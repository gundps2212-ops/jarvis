@echo off
cd /d "%~dp0"
py -3.11 -m pip install -r requirements.txt
if errorlevel 1 (
  echo Installation failed. Check the error above.
  pause
  exit /b 1
)
echo Setup complete. Run run_windows.bat
pause
