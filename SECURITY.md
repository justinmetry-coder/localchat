# Security, Privacy & Code Signing Policy

## Sicherheitslücken melden

Wenn Sie eine Sicherheitslücke in **Lokaler Messenger** (`justinmetry-coder/localchat`) entdecken, melden Sie diese bitte über ein [GitHub Issue](https://github.com/justinmetry-coder/localchat/issues) oder wenden Sie sich direkt an den Projekt-Maintainer (`justinmetry-coder`).

---

## Datenschutz / Privacy Policy

- **100 % lokaler Betrieb:** Lokaler Messenger kommuniziert ausschließlich direkt von PC zu PC im lokalen Netzwerk (LAN) über UDP-Broadcast und TCP auf Port `31415`.
- **Keine Telemetrie & keine Server:** Es werden keinerlei Nutzungsdaten, Telemetrie, Absturzberichte oder personenbezogene Daten an externe Server übertragen.
- **Lokale Konfiguration:** Einstellungen (PC-Name, Gruppen, gewählter Benachrichtigungston, Verlauf) werden ausschließlich lokal unter `%APPDATA%\LokalerMessenger\config.json` gespeichert.
- **Optionale Claude-Integration:** Eine externe Verbindung findet nur statt, wenn der Benutzer im Benachrichtigungs-Popup ausdrücklich auf **`✓ To-do`** klickt (öffnet Claude Desktop bzw. im Fallback den Browser mit dem Nachrichtentext als vorgefülltem Prompt).

---

## Code Signing Policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

- **Was wird signiert:** Ausschließlich offizielle Windows-Release-Artefakte (`LokalerMessenger.exe` und `LokalerMessenger_Setup.exe`), die vollautomatisch über unseren öffentlichen GitHub-Actions-Workflow (`.github/workflows/release.yml`) auf GitHub-gehosteten Runnern gebaut werden.
- **Ausgeschlossen:** Unkompilierte Python-Skripte, lokale Entwicklungsbuilds oder manuell kompilierte Dateien werden nicht signiert.
- **Herausgeber-Anzeige:** Windows zeigt bei signierten Releases **SignPath Foundation** als verifizierten Herausgeber an.
- **Build-Integrität:** Es werden keine lokal erstellten Binärdateien signiert. SignPath prüft die Build-Herkunft direkt gegen dieses öffentliche Repository.
- **Rollen & Kontosicherheit:** Alle Maintainer, Committer, Reviewer und Approver (`justinmetry-coder`) sind zur Zwei-Faktor-Authentifizierung (2FA) verpflichtet.
