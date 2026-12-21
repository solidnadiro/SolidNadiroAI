; SolidNadiro AI - tek kurulum dosyası (Inno Setup 6)
; Derleme: build_setup.bat  ->  installer\Output\SolidNadiro_Kurulum_<sürüm>.exe
; İçerik: paketlenmiş backend (exe), arayüz, SolidWorks eklentisi (COM kaydı kurulumda yapılır), kendi API örneklerimiz (dizin ilk açılışta kurulur),
; gömme modeli (ONNX). Render motoru (Blender), CadQuery ortamı ve yerel dil modelleri pakete GİRMEZ:
; Render sekmesi Blender'ı isteğe bağlı indirir; modeller LM Studio'dan gelir.

#define AppName "SolidNadiro AI"
#ifndef AppVersion
  #define AppVersion "3.0.1"
#endif
#define Root ".."
#define AddinGuid "{6E1C7F3A-4B2D-4F8E-9A61-2D3C5B7A9F10}"

[Setup]
AppId={{B5C1A2E4-7D3F-4A9B-8C21-5E6F7A8B9C0D}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Nadiro
DefaultDirName={autopf}\SolidNadiro
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; RegAsm HKLM'e yazar: yönetici gerekir (tek bir UAC onayı)
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename=SolidNadiro_Kurulum_{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes
WizardStyle=modern
UninstallDisplayName={#AppName}
CloseApplications=yes
RestartApplications=no
UsedUserAreasWarning=no
; lisans sayfası (MIT) ve dosya sürüm bilgisi
LicenseFile={#Root}\installer\license_tr.txt
VersionInfoVersion={#AppVersion}
VersionInfoCompany=Nadiro
VersionInfoDescription={#AppName} kurulumu
VersionInfoCopyright=Copyright (c) 2026 Nadiro - MIT Lisansı
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
AppCopyright=Copyright (c) 2026 Nadiro
; kurulum dosyasının ve Programlar listesinin simgesi: SolidNadiro "N" logosu
SetupIconFile={#Root}\installer\solidnadiro.ico
UninstallDisplayIcon={app}\solidnadiro.ico

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Messages]
tr.WelcomeLabel2=Bu sihirbaz {#AppName} {#AppVersion} sürümünü kuracak.%n%nKurulumdan önce SolidWorks'ü kapatın. Yerel yapay zekâ için LM Studio ayrıca kurulu olmalıdır; render motoru Render sekmesinden istenirse indirilir.

[Dirs]
; Uygulama verileri (ayarlar, çıktılar, günlükler) kurulum klasöründe tutulur: kullanıcılar yazabilsin
Name: "{app}"; Permissions: users-modify
Name: "{app}\output"; Permissions: users-modify
Name: "{app}\logs"; Permissions: users-modify

[Files]
Source: "{#Root}\build\setup\dist\NadiroForge_Backend\*"; DestDir: "{app}\dist\NadiroForge_Backend"; Flags: recursesubdirs ignoreversion
Source: "{#Root}\addin\NadiroForge.AddIn\bin\Release\net48\*"; DestDir: "{app}\addin\dist"; Excludes: "*.pdb"; Flags: recursesubdirs ignoreversion
Source: "{#Root}\models\onnx\*"; DestDir: "{app}\models\onnx"; Flags: recursesubdirs ignoreversion
Source: "{#Root}\rag\own_examples.json"; DestDir: "{app}\rag"; Flags: ignoreversion
Source: "{#Root}\scripts\cad_worker\*"; DestDir: "{app}\scripts\cad_worker"; Excludes: "__pycache__\*"; Flags: recursesubdirs ignoreversion
Source: "{#Root}\start_nadiroforge.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Root}\installer\solidnadiro.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Root}\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "{#Root}\THIRD_PARTY_LICENSES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Root}\installer\config.default.json"; DestDir: "{app}"; DestName: "config.json"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\{#AppName} başlat"; Filename: "{app}\start_nadiroforge.bat"; WorkingDir: "{app}"; IconFilename: "{app}\solidnadiro.ico"
Name: "{group}\Çıktı klasörü"; Filename: "{app}\output"
Name: "{group}\Lisanslar"; Filename: "{app}\THIRD_PARTY_LICENSES.txt"
Name: "{group}\{#AppName} kaldır"; Filename: "{uninstallexe}"

[Run]
Filename: "{dotnet4064}\RegAsm.exe"; Parameters: "/codebase ""{app}\addin\dist\NadiroForge.AddIn.dll"" /nologo /silent"; StatusMsg: "SolidWorks eklentisi kaydediliyor..."; Flags: runhidden waituntilterminated

[UninstallRun]
Filename: "{dotnet4064}\RegAsm.exe"; Parameters: "/unregister ""{app}\addin\dist\NadiroForge.AddIn.dll"" /nologo /silent"; Flags: runhidden waituntilterminated; RunOnceId: "UnregAddin"
Filename: "{cmd}"; Parameters: "/c taskkill /IM NadiroForge_Backend.exe /F"; Flags: runhidden; RunOnceId: "StopBackend"

[Code]
function SolidWorksRunning(): Boolean;
var Code: Integer;
begin
  Result := Exec(ExpandConstant('{cmd}'), '/c tasklist /FI "IMAGENAME eq SLDWORKS.exe" | find /I "SLDWORKS.exe" >nul',
                 '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
end;

function InitializeSetup(): Boolean;
begin
  Result := True;
  while SolidWorksRunning() do
    if MsgBox('SolidWorks açık. Eklentinin kaydı için SolidWorks''ü kapatıp Tamam''a basın (İptal: kurulumdan çık).',
              mbInformation, MB_OKCANCEL) = IDCANCEL then
    begin
      Result := False;
      exit;
    end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var ResultCode: Integer;
begin
  { Eski backend çalışıyorsa dosyalar kilitlenmesin }
  if CurStep = ssInstall then
    Exec(ExpandConstant('{cmd}'), '/c taskkill /IM NadiroForge_Backend.exe /F', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;
