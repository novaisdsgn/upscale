[Setup]
AppId=TucanoEstudioBeta2
AppName=Tucano Estúdio
AppPublisher=Léo Novais
AppVersion=2.0.0-beta.2
VersionInfoVersion=2.0.0.2
DefaultDirName={localappdata}\Programs\TucanoEstudioBeta
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
DisableDirPage=yes
SetupIconFile=upscale.ico
UninstallDisplayIcon={app}\tucano.exe
OutputBaseFilename=Tucano-Estudio-Setup
Compression=lzma2
WizardStyle=modern
CloseApplications=no
InfoBeforeFile=licenses\TERMS.txt
[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "tucano.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "UpscaleCLI.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "WebView2Loader.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "licenses\*.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "Automacao.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "Flash.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "Menu.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "upscale.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "CHANGELOG.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userprograms}\Tucano Estúdio"; Filename: "{app}\tucano.exe"
Name: "{userprograms}\Preparar motor do Tucano Estúdio"; Filename: "{app}\UpscaleCLI.exe"; Parameters: "prepare-engine"
[UninstallDelete]
Type: files; Name: "{app}\motor\realesrgan-ncnn-vulkan.exe"
Type: files; Name: "{app}\motor\models\realesr-animevideov3-x2.bin"
Type: files; Name: "{app}\motor\models\realesr-animevideov3-x2.param"
Type: files; Name: "{app}\motor\models\realesr-animevideov3-x3.bin"
Type: files; Name: "{app}\motor\models\realesr-animevideov3-x3.param"
Type: files; Name: "{app}\motor\models\realesrgan-x4plus.bin"
Type: files; Name: "{app}\motor\models\realesrgan-x4plus.param"
Type: dirifempty; Name: "{app}\motor\models"
Type: dirifempty; Name: "{app}\motor"
[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var Code: Integer;
begin
 if CurStep = ssPostInstall then begin
  WizardForm.StatusLabel.Caption := 'Preparando o motor de ampliação pelo GitHub...';
  if not Exec(ExpandConstant('{app}\UpscaleCLI.exe'), 'prepare-engine', ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then begin
   SuppressibleMsgBox('O motor não ficou pronto. Confira a internet e abra Preparar motor do Tucano Estúdio no menu Iniciar antes de ampliar.', mbError, MB_OK, IDOK);
   Log('Motor indisponível');
  end;
 end;
end;
