# Lokaler Messenger

Ein leichtgewichtiger, Server-loser LAN-Messenger (Zero-Config) für Windows – entwickelt für Werkstätten, CNC-Maschinen, Büros und Produktionsumgebungen. Nachrichten, Screenshots, Ordnerpfade und Aufgaben werden direkt im lokalen Netzwerk von PC zu PC übertragen – ganz ohne zentralen Server oder Internetverbindung.

---

## Features (v2.0)

- **Plug & Play ohne Server**: Kommunikation läuft zu 100 % lokal im Netzwerk über UDP-Broadcast und TCP (Port `31415`).
- **Automatische PC-Erkennung**: Aktive Rechner im Netzwerk erscheinen automatisch in der Empfänger-Auswahl und werden bei Inaktivität automatisch bereinigt.
- **Einzel-, Gruppen- & Rundnachrichten**: Senden an `An Alle`, an einzelne PCs oder an selbst definierte `[Gruppe]`-Listen.
- **Bilder & Screenshots per `Strg+V`**: Screenshots oder Bilder direkt aus der Zwischenablage einfügen – inklusive automatischer Komprimierung, zuverlässigem TCP-Versand (mit UDP-Fallback), Inline-Vorschau und Großansicht (Windows-Fotoanzeige + integrierter Bildbetrachter mit „Speichern unter…“, auch für CNC-PCs / Windows 10 LTSC).
- **Ordner- & Dateipfade senden**: Verknüpfte Ordner direkt als klickbare Karte im Popup öffnen – inklusive automatischer OneDrive-Pfadauflösung zwischen verschiedenen Benutzerkonten.
- **Farbiger Emoji-Picker**: Integrierte Auswahl mit 32 farbigen Windows-Emojis im Eingabefeld und in Benachrichtigungs-Popups.
- **Weiterleiten & Nachrichtenverlauf**: Empfangene Nachrichten (inkl. Bild-/Ordner-Anhang) direkt aus dem Popup weiterleiten sowie die letzten 50 Nachrichten jederzeit über `🕒` im Verlauf einsehen.
- **Claude To-do-Integration**: Über den Button **`✓ To-do`** im Benachrichtigungs-Popup wird der Nachrichtentext (optional mit Absender und Ordnerpfad) als vorgefüllter Prompt direkt an Claude Desktop übergeben (mit Browser-Fallback), um ihn in die To-do-Liste einzutragen.
- **Visuelles & akustisches Feedback**: Sende-, Erfolgs- und Fehler-Animationen mit Empfangsbestätigung (ACK), auswählbare Windows- oder eigene Töne (`.wav` / `.mp3`), Stummschalten sowie optionales Bildschirm-Flackern bei neuen Nachrichten.
- **System-Tray & 4K-Skalierung**: Läuft unauffällig im Hintergrund (System Tray), passt sich automatisch an High-DPI-/4K-Bildschirme an und bringt einen integrierten Auto-Installer/Updater (`%APPDATA%\LokalerMessenger` + Autostart) mit.

---

## Installation

1. Laden Sie aus den **[GitHub Releases](https://github.com/justinmetry-coder/localchat/releases)** die Datei `LokalerMessenger.exe` herunter (optional zusätzlich `Install.bat` und `Netzwerk_Reparieren.bat`).
2. **Option A (Empfohlen mit Installer):** Legen Sie `LokalerMessenger.exe` und `Install.bat` in denselben Ordner und führen Sie `Install.bat` aus. Das Skript kopiert das Programm nach `%APPDATA%\LokalerMessenger`, erstellt Desktop- und Autostart-Verknüpfungen und startet den Messenger minimiert im System Tray.
3. **Option B (Direktstart):** Starten Sie `LokalerMessenger.exe` direkt – beim ersten Start bietet die App an, sich automatisch zu installieren und in den Autostart einzutragen.
4. **Firewall-Hinweis:** Falls Nachrichten zwischen PCs nicht ankommen, führen Sie einmalig `Netzwerk_Reparieren.bat` **als Administrator** aus, um Port `31415` (UDP) und das Programm in der Windows-Firewall freizuschalten.

---

## Entwicklung & Selbst kompilieren

Voraussetzungen: Python 3 unter Windows.

```powershell
pip install pystray pillow opencv-python pyinstaller
python main.py
```

Zum Erstellen der eigenständigen `.exe` (inkl. `app.ico` und `Animationen/`):

```powershell
build.bat
```

Die fertige Datei liegt anschließend unter `dist\LokalerMessenger.exe`.

---

## Lizenz & Credits

Veröffentlicht unter der [MIT-Lizenz](LICENSE).

© 2026 Justin Metry  
Erstellt in Zusammenarbeit mit Google Antigravity und Gemini.
