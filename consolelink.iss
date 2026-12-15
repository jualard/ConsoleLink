[Setup]
AppId={{7C1E4A52-9B3D-4F68-A2C7-5E0D8B91F3A6}
AppName=ConsoleLink
AppVersion=2.1.0
AppPublisher=JualarD
AppPublisherURL=https://links.jualard.workers.dev/
DefaultDirName={autopf}\ConsoleLink
DefaultGroupName=ConsoleLink
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\ConsoleLink.exe
OutputDir=salida
OutputBaseFilename=ConsoleLink-Setup-2.1.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
#ifexist "icon.ico"
SetupIconFile=icon.ico
#endif

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "escritorio"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\ConsoleLink.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\ConsoleLink"; Filename: "{app}\ConsoleLink.exe"; AppUserModelID: "com.jualard.consolelink"
Name: "{autodesktop}\ConsoleLink"; Filename: "{app}\ConsoleLink.exe"; Tasks: escritorio; AppUserModelID: "com.jualard.consolelink"

[Run]
Filename: "{app}\ConsoleLink.exe"; Description: "{cm:LaunchProgram,ConsoleLink}"; Flags: nowait postinstall skipifsilent
