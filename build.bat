@echo off
rem Builds dist\LoreLens.exe (a single file, no Python needed to run it).
cd /d "%~dp0"
.venv\Scripts\python.exe -c "from tray import make_icon; make_icon(256).save('icon.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(256,256)])"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --name LoreLens --icon icon.ico ^
  --collect-all winrt --collect-data tzdata --hidden-import pystray._win32 main.py
if errorlevel 1 exit /b 1
if exist config.json if not exist dist\config.json copy config.json dist\config.json >nul
echo.
echo Built dist\LoreLens.exe
