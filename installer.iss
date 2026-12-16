#ifndef MyAppVersion
  #define MyAppVersion "2.1.0"
#endif

[Setup]
AppId={{8F6A4E2B-7B1C-4D3E-9A5F-2C1B8E4D6F90}}
AppName=Lokaler Messenger
AppVersion={#MyAppVersion}
AppPublisher=Justin Metry
AppPublisherURL=https://github.com/justinmetry-coder/localchat
AppSupportURL=https://github.com/justinmetry-coder/localchat/issues
AppUpdatesURL=https://github.com/justinmetry-coder/localchat/releases
DefaultDirName={localappdata}\Programs\LokalerMessenger
DefaultGroupName=Lokaler Messenger
PrivilegesRequired=lowest
AppMutex=LokalerMessengerMutex
CloseApplications=yes
RestartApplications=no
SetupIconFile=app.ico
UninstallDisplayIcon={app}\LokalerMessenger.exe
OutputDir=dist_installer
OutputBaseFilename=LokalerMessenger_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion={#MyAppVersion}.0
VersionInfoCompany=Justin Metry
VersionInfoProductName=Lokaler Messenger
VersionInfoDescription=Lokaler Messenger Installer

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "autostart"; Description: "Mit Windows starten (empfohlen)"; GroupDescription: "Zusätzliche Aufgaben:"
Name: "desktopicon"; Description: "Desktop-Verknüpfung erstellen"; GroupDescription: "Zusätzliche Aufgaben:"

[Files]
Source: "dist\LokalerMessenger\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "Netzwerk_Reparieren.bat"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
Type: files; Name: "{userstartup}\Lokaler Messenger.lnk"

[Icons]
Name: "{autoprograms}\Lokaler Messenger\Lokaler Messenger"; Filename: "{app}\LokalerMessenger.exe"
Name: "{autoprograms}\Lokaler Messenger\Lokaler Messenger deinstallieren"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Lokaler Messenger"; Filename: "{app}\LokalerMessenger.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "LokalerMessenger"; ValueData: """{app}\LokalerMessenger.exe"" --autostart"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\LokalerMessenger.exe"; Description: "Lokaler Messenger jetzt starten"; Flags: nowait postinstall skipifsilent
