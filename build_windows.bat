@echo off
REM Build SKY ASSAULT as a Windows executable.
cd /d "%~dp0"

py -3.12 -m pip install --upgrade pip
py -3.12 -m pip install -r requirements.txt pyinstaller
if errorlevel 1 exit /b 1

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

py -3.12 -m PyInstaller --noconfirm --clean --windowed ^
  --name SkyAssault ^
  --icon "assets\images\sky_assault_icon.ico" ^
  --add-data "assets;assets" ^
  --add-data "saves;saves" ^
  --collect-all pygame ^
  main.py
if errorlevel 1 exit /b 1

echo Build complete: dist\SkyAssault\SkyAssault.exe
