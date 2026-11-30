#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

#define AppName "Tech Cursos"

[Setup]
AppId={{B5B6DA56-7F7D-41CF-A9F7-83D4B4D9A265}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Tech Cursos
DefaultDirName={autopf}\Tech Cursos
DefaultGroupName=Tech Cursos
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=admin
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\..\artifacts
OutputBaseFilename=TechCursos-Setup-{#AppVersion}-x64
UninstallDisplayIcon={app}\TechCursos.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "brazilianPortuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "..\..\dist\TechCursos\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Tech Cursos"; Filename: "{app}\TechCursos.exe"
Name: "{autodesktop}\Tech Cursos"; Filename: "{app}\TechCursos.exe"; Tasks: desktopicon
