[Setup]
AppId=LiveAusschnittV5
AppName=Live-Ausschnitt V5 Beta
AppVersion=5.1.1-beta
DefaultDirName={localappdata}\Programs\Live-Ausschnitt-V5
DefaultGroupName=Live-Ausschnitt V5 Beta
PrivilegesRequired=lowest
OutputDir=release
OutputBaseFilename=Live-Ausschnitt-Windows-5.1.1-beta-Setup
SetupIconFile=LiveAusschnitt.ico
UninstallDisplayIcon={app}\LiveAusschnitt.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
[Files]
Source: "dist\LiveAusschnitt.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "legal-bundle\*"; DestDir: "{app}\Lizenzen"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\Live-Ausschnitt V5 Beta"; Filename: "{app}\LiveAusschnitt.exe"
Name: "{autodesktop}\Live-Ausschnitt V5 Beta"; Filename: "{app}\LiveAusschnitt.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknüpfung erstellen"; Flags: unchecked
[Run]
Filename: "{app}\LiveAusschnitt.exe"; Description: "Live-Ausschnitt starten"; Flags: nowait postinstall skipifsilent

