@echo off
echo ==========================================
echo Lokaler Messenger - Netzwerk Reparatur
echo ==========================================
echo.
echo Dieses Skript konfiguriert die Windows Firewall,
echo damit der Messenger (Port 31415 UDP/TCP) Nachrichten und Bilder empfangen darf.
echo.
echo HINWEIS: Sie muessen dieses Skript als Administrator ausfuehren!
echo (Rechtsklick -^> "Als Administrator ausfuehren")
echo.
pause

set "newAppExe=%LOCALAPPDATA%\Programs\LokalerMessenger\LokalerMessenger.exe"
set "legacyAppExe=%APPDATA%\LokalerMessenger\LokalerMessenger.exe"

echo.
echo Fuege Firewall-Regeln fuer Port 31415 (UDP + TCP) hinzu...
netsh advfirewall firewall add rule name="Lokaler Messenger UDP" dir=in action=allow protocol=UDP localport=31415 enable=yes profile=any
netsh advfirewall firewall add rule name="Lokaler Messenger TCP" dir=in action=allow protocol=TCP localport=31415 enable=yes profile=any
netsh advfirewall firewall add rule name="Lokaler Messenger" dir=in action=allow program="%newAppExe%" enable=yes profile=any
if exist "%legacyAppExe%" (
    netsh advfirewall firewall add rule name="Lokaler Messenger (Legacy)" dir=in action=allow program="%legacyAppExe%" enable=yes profile=any
)

echo.
echo ==========================================
echo Vorgang abgeschlossen!
echo Starten Sie bei Bedarf den Messenger erneut.
echo ==========================================
pause
