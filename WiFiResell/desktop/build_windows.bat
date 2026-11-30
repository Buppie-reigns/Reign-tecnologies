@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run install_and_launch.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --name WiFiResell --uac-admin --collect-all PySide6 --collect-all pythoncom --collect-all win32com app.py
if errorlevel 1 (
  echo Build failed. Copy the error above and send it to us.
  pause
  exit /b 1
)
echo.
echo Build complete: dist\WiFiResell\WiFiResell.exe
pause
