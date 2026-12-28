; 사진 정리 백업 PC 설치 프로그램 (Inno Setup 6)
; 관리자 권한 없이 사용자 폴더에 설치하고, 바탕화면 바로가기는 선택할 수 있다.

#define AppName "사진 정리 백업"
#ifndef AppVersion
#define AppVersion "1.0"
#endif
#define AppExe "PhotoOrganizerPC.exe"

[Setup]
AppId={{9147CFEE-829B-4428-A4E5-4F64803B7A3A}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=주희
DefaultDirName={localappdata}\Programs\PhotoOrganizer
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\out
OutputBaseFilename=PhotoOrganizer_Setup
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "바탕화면에 바로가기 만들기"; GroupDescription: "바로가기:"

[Files]
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\{#AppName} 제거"; Filename: "{uninstallexe}"
; 처음 설치: 체크(기본 켜짐)했을 때 / 자동 업데이트: 바로가기가 없어졌어도 항상 다시 만듦
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Check: WantDesktopIcon

[Run]
Filename: "{app}\{#AppExe}"; Description: "지금 실행하기"; Flags: nowait postinstall skipifsilent
; 자동 업데이트(조용한 설치) 뒤 프로그램 다시 켜기
Filename: "{app}\{#AppExe}"; Flags: nowait; Check: IsRelaunch

[Code]
function IsRelaunch: Boolean; forward;

function WantDesktopIcon: Boolean;
begin
  Result := WizardIsTaskSelected('desktopicon') or IsRelaunch;
end;

function IsRelaunch: Boolean;
begin
  Result := Pos('/RELAUNCH', UpperCase(GetCmdTail)) > 0;
end;
