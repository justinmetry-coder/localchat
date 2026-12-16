# Lokaler Messenger

Ein leichtgewichtiger, Server-loser LAN-Messenger (Zero-Config) für Windows – entwickelt für Werkstätten, CNC-Maschinen, Büros und Produktionsumgebungen. Nachrichten, Screenshots, Ordnerpfade und Aufgaben werden direkt im lokalen Netzwerk von PC zu PC übertragen – ganz ohne zentralen Server oder Internetverbindung.

---

## Features

- **Plug & Play ohne Server**: Kommunikation läuft zu 100 % lokal im Netzwerk über UDP-Broadcast und TCP (Port `31415`).
- **Automatische PC-Erkennung**: Aktive Rechner im Netzwerk erscheinen automatisch in der Empfänger-Auswahl und werden bei Inaktivität automatisch bereinigt.
- **Einzel-, Gruppen- & Rundnachrichten**: Senden an `An Alle`, an einzelne PCs oder an selbst definierte `[Gruppe]`-Listen.
- **Bilder & Screenshots per `Strg+V`**: Screenshots oder Bilder direkt aus der Zwischenablage einfügen – inklusive automatischer Komprimierung, zuverlässigem TCP-Versand (mit UDP-Fallback), Inline-Vorschau und Großansicht (Windows-Fotoanzeige + integrierter Bildbetrachter mit „Speichern unter…“, auch für CNC-PCs / Windows 10 LTSC).
- **Ordner- & Dateipfade senden**: Verknüpfte Ordner direkt als klickbare Karte im Popup öffnen – inklusive automatischer OneDrive-Pfadauflösung zwischen verschiedenen Benutzerkonten.
- **Farbiger Emoji-Picker**: Integrierte Auswahl mit 32 farbigen Windows-Emojis im Eingabefeld und in Benachrichtigungs-Popups.
- **Weiterleiten & Nachrichtenverlauf**: Empfangene Nachrichten (inkl. Bild-/Ordner-Anhang) direkt aus dem Popup weiterleiten sowie die letzten 50 Nachrichten jederzeit über `🕒` im Verlauf einsehen.
- **Claude To-do-Integration**: Über den Button **`✓ To-do`** im Benachrichtigungs-Popup wird der Nachrichtentext (optional mit Absender und Ordnerpfad) als vorgefüllter Prompt direkt an Claude Desktop übergeben (mit Browser-Fallback), um ihn in die To-do-Liste einzutragen.
- **Visuelles & akustisches Feedback**: Sende-, Erfolgs- und Fehler-Animationen mit Empfangsbestätigung (ACK), auswählbare Windows- oder eigene Töne (`.wav` / `.mp3`), Stummschalten sowie optionales Bildschirm-Flackern bei neuen Nachrichten.
- **System-Tray & 4K-Skalierung**: Läuft unauffällig im Hintergrund (System Tray), passt sich automatisch an High-DPI-/4K-Bildschirme an und bewahrt bestehende Einstellungen unter `%APPDATA%\LokalerMessenger\config.json`.
- **Sauberer Windows-Installer (ohne PowerShell-Dropper)**: Installation nach `%LOCALAPPDATA%\Programs\LokalerMessenger` ohne Admin-Rechte, saubere Deinstallation über Windows-Einstellungen, automatische Migration alter Autostart-Verknüpfungen.

---

## Installation

1. Laden Sie aus den **[GitHub Releases](https://github.com/justinmetry-coder/localchat/releases)** die Datei `LokalerMessenger_Setup.exe` herunter (optional zusätzlich `Netzwerk_Reparieren.bat`).
2. Starten Sie `LokalerMessenger_Setup.exe` und folgen Sie dem Installationsassistenten (legt auf Wunsch Desktop-Icon und Autostart sauber an und migriert eine ältere `%APPDATA%`-Installation automatisch).
3. **Firewall-Hinweis:** Falls Nachrichten oder Bilder zwischen PCs nicht ankommen, führen Sie einmalig `Netzwerk_Reparieren.bat` **als Administrator** aus, um Port `31415` (UDP + TCP) und das Programm in der Windows-Firewall freizuschalten.

---

## Entwicklung & Selbst kompilieren

Voraussetzungen: Python 3.13 und [Inno Setup 6](https://jrsoftware.org/isinfo.php) unter Windows.

```powershell
pip install -r requirements.txt
python main.py
```

Zum Erstellen des `--onedir`-Bundles (ohne UPX, mit Windows-Versionsinfos aus `version_info.txt`) und des Installers (`installer.iss`):

```powershell
build.bat
```

Die fertigen Artefakte liegen anschließend unter `dist\LokalerMessenger\` und `dist_installer\LokalerMessenger_Setup.exe`.

---

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

- **Scope:** Only official release binaries (`LokalerMessenger.exe` and `LokalerMessenger_Setup.exe`) built from version tags (`v*`) via [`.github/workflows/release.yml`](.github/workflows/release.yml) on GitHub-hosted runners are signed.
- **Team roles:**
  - **Committers and reviewers:** `justinmetry-coder` (Justin Metry)
  - **Approvers:** `justinmetry-coder` (Justin Metry)
  - All maintainers enforce two-factor authentication (2FA).
- **Privacy:** This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it. See [SECURITY.md](SECURITY.md) for full details.

---

## Lizenz & Credits

Veröffentlicht unter der [MIT-Lizenz](LICENSE).

© 2026 Justin Metry  
Erstellt in Zusammenarbeit mit Google Antigravity und Gemini.
