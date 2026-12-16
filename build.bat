@echo off
echo ==========================================
echo Lokaler Messenger - Build Script
echo ==========================================
echo.
echo Stelle sicher, dass PyInstaller installiert ist...
pip install pyinstaller

echo.
echo Kompiliere main.py zu LokalerMessenger.exe...
echo.
python -m PyInstaller --noconfirm --onefile --windowed --name "LokalerMessenger" --icon=app.ico --add-data "app.ico;." --add-data "Animationen;Animationen" main.py

echo.
echo ==========================================
echo Build abgeschlossen!
echo Die fertige Datei befindet sich unter "dist\LokalerMessenger.exe".
echo ==========================================
pause
