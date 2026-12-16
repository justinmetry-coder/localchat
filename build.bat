@echo off
echo ==========================================
echo Lokaler Messenger - Build Script
echo ==========================================
echo.
echo Stelle sicher, dass alle Abhaengigkeiten installiert sind...
pip install -r requirements.txt

echo.
echo Kompiliere main.py mit PyInstaller (--onedir --noupx)...
echo.
python -m PyInstaller --noconfirm --onedir --windowed --noupx --name "LokalerMessenger" --icon=app.ico --version-file=version_info.txt --add-data "app.ico;." --add-data "Animationen;Animationen" main.py
if errorlevel 1 (
    echo PyInstaller-Build fehlgeschlagen!
    pause
    exit /b 1
)

set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"

if not defined ISCC (
    echo HINWEIS: Inno Setup 6 (ISCC.exe) nicht gefunden.
    echo Das Programm liegt unter "dist\LokalerMessenger\LokalerMessenger.exe".
    pause
    exit /b 0
)

echo.
echo Erstelle Windows-Installer (LokalerMessenger_Setup.exe)...
"%ISCC%" installer.iss
if errorlevel 1 (
    echo Inno Setup-Build fehlgeschlagen!
    pause
    exit /b 1
)

echo.
echo ==========================================
echo Build abgeschlossen!
echo App-Bundle: "dist\LokalerMessenger"
echo Installer:  "dist_installer\LokalerMessenger_Setup.exe"
echo ==========================================
pause
