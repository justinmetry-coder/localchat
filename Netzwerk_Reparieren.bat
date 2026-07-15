@echo off
echo ==========================================
echo Lokaler Messenger - Netzwerk Reparatur
echo ==========================================
echo.
echo Dieses Skript konfiguriert die Windows Firewall,
echo damit der Messenger (Port 31415 UDP) Nachrichten empfangen darf.
echo.
echo HINWEIS: Sie muessen dieses Skript als Administrator ausfuehren!
echo (Rechtsklick -^> "Als Administrator ausfuehren")
echo.
pause

set "targetDir=%APPDATA%\LokalerMessenger"

echo.
echo Fuege Firewall-Regel fuer eingehende Nachrichten hinzu...
netsh advfirewall firewall add rule name="Lokaler Messenger UDP" dir=in action=allow protocol=UDP localport=31415 enable=yes profile=any
netsh advfirewall firewall add rule name="Lokaler Messenger" dir=in action=allow program="%targetDir%\LokalerMessenger.exe" enable=yes profile=any

echo.
echo ==========================================
echo Vorgang abgeschlossen! 
echo Starten Sie die beiden Computer am besten einmal neu 
echo oder beenden und starten Sie den Messenger erneut.
echo ==========================================
pause
