# Lokaler Messenger

Ein leichtgewichtiger, Server-loser lokaler Messenger für das Firmennetzwerk. Dieser Messenger benötigt keinen zentralen Server, sondern funktioniert direkt von PC zu PC (Peer-to-Peer über UDP-Broadcast). Er eignet sich perfekt für Werkstätten, Büros oder Produktionsumgebungen, um kurze Nachrichten schnell und unkompliziert an alle Kollegen oder gezielt an einen einzelnen PC zu senden.

## Features
- **Kein Server erforderlich**: Funktioniert sofort (Plug & Play) im lokalen Netzwerk
- **Automatische PC-Erkennung**: Alle aktiven PCs im Netzwerk werden automatisch in der Dropdown-Liste angezeigt
- **Einzel- und Gruppen-Chat**: Nachrichten können an "An Alle" oder gezielt an einzelne Rechner gesendet werden
- **Immer im Hintergrund**: Die App läuft unauffällig im System Tray (unten rechts bei der Uhr) weiter
- **Dynamische 4K-Skalierung**: Perfekt scharf auf hochauflösenden Bildschirmen
- **Anpassbare Töne**: Wählen Sie zwischen verschiedenen Windows-Standardtönen (ohne zusätzliche Dateien) oder laden Sie Ihre eigene Benachrichtigungsdatei (.wav / .mp3) hoch
- **Netzwerk-Reparatur-Tool**: Ein-Klick-Tool (`Netzwerk_Reparieren.bat`) zum automatischen Freischalten der Windows Firewall-Regeln

## Installation
1. Laden Sie den Release-Ordner herunter.
2. Führen Sie die Datei `Install.bat` aus, um den Messenger zu starten und automatisch in den Windows-Autostart einzutragen.
3. Falls Nachrichten nicht ankommen, führen Sie einmalig die `Netzwerk_Reparieren.bat` (als Administrator) aus, um die Firewall zu konfigurieren.

## Copyright und Credits
© Justin Metry
Diese Software wurde in Zusammenarbeit mit Google Antigravity und Gemini erstellt.
