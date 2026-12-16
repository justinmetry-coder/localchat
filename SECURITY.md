# Security, Privacy & Code Signing Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **Lokaler Messenger** (`justinmetry-coder/localchat`), please report it via [GitHub Issues](https://github.com/justinmetry-coder/localchat/issues) or contact the project maintainer (`justinmetry-coder`) directly.

---

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

- **Scope:** Only official release binaries (`LokalerMessenger.exe` and `LokalerMessenger_Setup.exe`) built automatically from version tags (`refs/tags/v*`) via [`.github/workflows/release.yml`](.github/workflows/release.yml) on GitHub-hosted runners are signed. Uncompiled scripts and local builds are not signed.
- **Publisher:** Windows displays **SignPath Foundation** as the verified publisher for signed releases.
- **Build Integrity:** No locally compiled binaries are signed. SignPath verifies the build provenance directly against this public repository.
- **Team roles:**
  - **Committers and reviewers:** `justinmetry-coder` (Justin Metry)
  - **Approvers:** `justinmetry-coder` (Justin Metry)
  - All committers, reviewers, and approvers enforce two-factor authentication (2FA).

---

## Privacy policy

This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.

- **Local LAN operation only:** Lokaler Messenger exchanges messages, clipboard screenshots, and folder paths exclusively inside the local area network (LAN) via UDP broadcast and TCP (port `31415`), and only when explicitly sent by the user.
- **No telemetry or tracking:** The application collects zero telemetry, analytics, crash reports, or personal data and does not contact external servers in the background.
- **Local configuration:** User preferences (display name, peer groups, notification sound, and local message history) are stored strictly locally in `%APPDATA%\LokalerMessenger\config.json`.
- **Optional Claude integration:** An external handoff occurs only when the user explicitly clicks **`✓ To-do`** in a notification popup to open Claude Desktop (or the browser fallback) with the selected message text as a prefilled prompt.
