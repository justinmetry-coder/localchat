@echo off
echo ==========================================
echo Lokaler Messenger - Build Script
echo ==========================================
echo.
echo Stelle sicher, dass PyInstaller installiert ist...
pip install pyinstaller

echo.
echo Kompiliere main.py zu Messenger.exe...
echo.
pyinstaller --noconfirm --onedir --windowed --name "LokalerMessenger" --clean main.py

echo.
echo ==========================================
echo Build abgeschlossen!
echo Die fertige Datei befindet sich im Ordner "dist\LokalerMessenger"
echo Kopiere den GESAMTEN Ordner "LokalerMessenger" auf die anderen Computer.
echo (Tipp: Alternativ kannst du --onefile verwenden, aber --onedir startet oft schneller auf alten PCs)
echo ==========================================
pause
