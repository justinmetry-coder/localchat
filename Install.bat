@echo off
echo ==========================================
echo Lokaler Messenger - Installation
echo ==========================================
echo.
set "targetDir=%APPDATA%\LokalerMessenger"

echo Erstelle Installationsverzeichnis...
if not exist "%targetDir%" mkdir "%targetDir%"

echo Kopiere Dateien...
copy /Y "LokalerMessenger.exe" "%targetDir%\LokalerMessenger.exe"

echo Erstelle Desktop-Verknuepfung...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Lokaler Messenger.lnk'); $Shortcut.TargetPath = '%targetDir%\LokalerMessenger.exe'; $Shortcut.Save()"

echo Erstelle Autostart-Verknuepfung...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut([Environment]::GetFolderPath('Startup') + '\Lokaler Messenger.lnk'); $Shortcut.TargetPath = '%targetDir%\LokalerMessenger.exe'; $Shortcut.Arguments = '--autostart'; $Shortcut.Save()"

echo.
echo ==========================================
echo Installation erfolgreich abgeschlossen!
echo ==========================================
echo.
echo Der Messenger startet jetzt (minimiert im Hintergrund).
echo Sie finden das Symbol ab sofort unten rechts in der Taskleiste!
echo.
start "" "%targetDir%\LokalerMessenger.exe" --autostart
pause
