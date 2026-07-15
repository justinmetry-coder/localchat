# Lokaler Messenger

Ein leichtgewichtiger, lokaler Zero-Config LAN Messenger für Windows, optimiert für den Einsatz in Werkstätten und an CNC-Maschinen. Keine Server oder komplexen Setups erforderlich!

## Features

- **Zero-Config Netzwerk:** Findet andere Teilnehmer im lokalen Netzwerk vollkommen automatisch (UDP Broadcast).
- **Keine Abhängigkeiten:** Läuft als portable, eigenständige `.exe` auf Windows 11, 10 und sogar Windows 8.1 ohne Installation von Python oder Zusatzsoftware.
- **Modernes UI:** Sauberes Design mit abgerundeten Ecken, dynamischen Benachrichtigungen und System-Tray-Integration.
- **Permanent im Hintergrund:** Bleibt in der Taskleiste aktiv, um jederzeit schnell Nachrichten senden und empfangen zu können.
- **Einfache Installation:** Mitgeliefertes Batch-Skript (`Install.bat`) für vollautomatische Installation und Autostart-Einrichtung.

## Installation

1. Lade das Projekt herunter oder kopiere die Dateien auf den Ziel-PC.
2. Führe die **`Install.bat`** (idealerweise per Doppelklick) aus. 
3. Das Skript kopiert das Programm in das sichere Benutzerverzeichnis (`%APPDATA%`), richtet einen Desktop-Link ein und konfiguriert den Autostart.
4. Fertig! Gib beim ersten Start einen Namen für deinen PC (z. B. "Werkstatt" oder "CNC") ein.

## Problembehebung (Netzwerk)

Falls sich die PCs im Netzwerk nicht finden (Nachrichten kommen nicht an):
1. Führe die **`Netzwerk_Reparieren.bat`** mit einem **Rechtsklick -> "Als Administrator ausführen"** aus.
2. Dies fügt automatisch die nötigen Windows Firewall-Regeln für den Port `31415 (UDP)` hinzu.

## Entwickler

Das Programm ist in Python (Tkinter, Sockets) geschrieben. 
Um die `.exe` selbst aus dem Source Code (`src/main.py`) neu zu kompilieren, benötigst du Python und `PyInstaller`.
Führe dazu einfach die **`build.bat`** aus.

---
*Dieses Projekt wurde mit Hilfe von Google Antigravity und Gemini erstellt.*

© 2026 Justin Metry
