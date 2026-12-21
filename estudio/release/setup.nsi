Unicode true
RequestExecutionLevel user
ManifestSupportedOS all
CRCCheck force
SetCompressor zlib
!include "MUI2.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
!include "LogicLib.nsh"

Name "Tucano"
OutFile "${DESTINO}"
VIProductVersion "2.0.1.0"
VIAddVersionKey "ProductName" "Tucano"
VIAddVersionKey "ProductVersion" "2.0.1"
VIAddVersionKey "FileDescription" "Instalador do Tucano para Windows x64"
VIAddVersionKey "FileVersion" "2.0.1"
VIAddVersionKey "LegalCopyright" "Léo Novais"
BrandingText "Tucano 2.0.1"
Var Instalando

Var Reserva
Var Anterior
!ifndef PROVA
Var RegistroAntigo
!endif
!define APPS "Software\Microsoft\Windows\CurrentVersion\Uninstall"
!define REGISTRO "Software\Microsoft\Windows\CurrentVersion\Uninstall\TucanoUpscale"
!define RUNTIME "Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
!define MENU "Software\Classes\SystemFileAssociations"
!define VERBO "shell\TucanoUpscale"
!define PASTAKEY "Software\Classes\Directory\shell\TucanoPasta"
!define CMDPASTA '"$INSTDIR\Upscale.exe" --pasta "%1"'
!define RAPIDO '"$INSTDIR\Upscale.exe" --ampliar "%1"'
!define COMANDO '"$INSTDIR\Upscale.exe" --menu "%1"'

; Em prova o destino é fixado na compilação. /D não muda nenhum dos destinos.
!ifdef PROVA
    !define PASTA "${PROVA}\programa"
!else
    !define PASTA "$LOCALAPPDATA\Programs\TucanoUpscale"
!endif
InstallDir "${PASTA}"
!define MUI_ICON "upscale.ico"
!define MUI_UNICON "upscale.ico"
!define MUI_ABORTWARNING
!define MUI_LICENSEPAGE_TEXT_TOP "Consulte os avisos do Tucano e os termos dos componentes de terceiros."
!insertmacro MUI_PAGE_LICENSE "licenses\TERMS.txt"
!define MUI_COMPONENTSPAGE_TEXT_TOP "A instalação baixa 45,5 MB do GitHub oficial do Real-ESRGAN e verifica os arquivos. É preciso estar conectado à internet."

!define MUI_PAGE_CUSTOMFUNCTION_PRE Componentes
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!ifndef PROVA
    !define MUI_FINISHPAGE_RUN "$INSTDIR\Upscale.exe"
    !insertmacro MUI_PAGE_FINISH
!endif
!define MUI_UNCONFIRMPAGE_TEXT_TOP "Remover o Tucano e os atalhos desta instalação? Suas imagens, preferências, fila e histórico serão mantidos."
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "PortugueseBR"

!macro Recusar motivo
    MessageBox MB_ICONEXCLAMATION|MB_OK "${motivo}" /SD IDOK
    SetErrorLevel 2
    Abort
!macroend

!macro Componente nome url
    MessageBox MB_ICONEXCLAMATION|MB_YESNO "Instale ${nome} e abra o instalador do Tucano novamente. Deseja abrir a página da Microsoft?" /SD IDNO IDNO +2
    ExecShell "open" "${url}"
    SetErrorLevel 3
    Abort
!macroend

; Não atravessar junções ou links ao publicar ou desinstalar o programa.
!macro ConferirPasta caminho
    System::Call 'kernel32::GetFileAttributesW(w "${caminho}")i.r0'
    ${If} $0 != -1
    ${AndIf} $0 & 0x400
        !insertmacro Recusar "Pasta redirecionada. Confira o destino do Tucano."
    ${EndIf}
!macroend

!macro ConferirRaiz
    !ifndef PROVA
        !insertmacro ConferirPasta "$LOCALAPPDATA\Programs"
    !else
        !insertmacro ConferirPasta "${PROVA}"
    !endif
    !insertmacro ConferirPasta "$INSTDIR"
!macroend

!macro ExisteChave chave
    ; KEY_READ | KEY_WOW64_64KEY. Só ERROR_FILE_NOT_FOUND libera a criação.
    System::Call 'advapi32::RegOpenKeyExW(p 0x80000001,w "${chave}",i 0,i 0x20119,*p.r8)i.r9'
    ${If} $9 = 0
        System::Call 'advapi32::RegCloseKey(p r8)'
    ${EndIf}
!macroend

!macro ExigirFechado pasta arquivo
    ${If} ${FileExists} "${pasta}\${arquivo}"
        ; GENERIC_WRITE sem truncar ou escrever. Uma imagem em execução bloqueia a abertura.
        System::Call 'kernel32::CreateFileW(w "${pasta}\${arquivo}",i 0x40000000,i 7,p 0,i 3,i 0x200000,p 0)p.r0'
        ${If} $0 P= -1
            !insertmacro Recusar "Feche o Tucano e as automações em execução. Depois tente novamente."
        ${EndIf}
        System::Call 'kernel32::CloseHandle(p r0)'
    ${EndIf}
!macroend


Function Componentes
    ${If} $Anterior != ""
        Abort
    ${EndIf}
FunctionEnd
Function .onInit
    SetShellVarContext current
    System::Call 'kernel32::CreateMutexW(p 0,i 0,w "Local\Tucano.Install.Beta4")p.r7 ?e'
    Pop $8
    ${If} $7 P= 0
    ${OrIf} $8 = 183
        !insertmacro Recusar "Já existe uma instalação em andamento."
    ${EndIf}
    StrCpy $INSTDIR "${PASTA}"
    ${IfNot} ${IsNativeAMD64}
    ${OrIfNot} ${AtLeastWin10}
        !insertmacro Recusar "Para instalar o Tucano, use Windows 10 ou 11 em um computador x64."
    ${EndIf}
    !insertmacro ConferirRaiz
    SetRegView 64
    ${If} $0 != -1
        StrCpy $Anterior "$INSTDIR"
        !ifndef PROVA
        StrCpy $RegistroAntigo "${REGISTRO}"
        !endif
    ${EndIf}
    ${If} $Anterior != ""
        !insertmacro ConferirPasta "$Anterior"
        !insertmacro ConferirPasta "$Anterior\Desinstalar.exe"
        ${IfNot} ${FileExists} "$Anterior\Desinstalar.exe"
        ${OrIfNot} ${FileExists} "$Anterior\Upscale.exe"
            !insertmacro Recusar "A pasta existente não contém uma instalação completa do Tucano."
        ${EndIf}
        !ifndef PROVA
            ReadRegStr $1 HKCU "$RegistroAntigo" "InstallLocation"
            ReadRegStr $2 HKCU "$RegistroAntigo" "UninstallString"
            ReadRegStr $3 HKCU "$RegistroAntigo" "DisplayName"
            ${If} $1 != "$Anterior"
            ${OrIf} $2 != '"$Anterior\Desinstalar.exe"'
            ${OrIf} $3 != "Tucano"
                !insertmacro Recusar "A instalação anterior não corresponde ao registro do Tucano."
            ${EndIf}

        !endif
        IfSilent +3
        MessageBox MB_OKCANCEL|MB_ICONINFORMATION "Atualizar o Tucano? A versão instalada será substituída. Seus dados e atalhos serão mantidos. Clique em OK para continuar." IDOK +2
        Abort
        StrCpy $INSTDIR "${PASTA}.novo"
    ${EndIf}
    !ifndef PROVA
    ReadRegStr $1 HKCU "${APPS}\TucanoEstudioBeta2_is1" "DisplayName"
    ${If} $1 == ""
        SetRegView 32
        ReadRegStr $1 HKCU "${APPS}\TucanoEstudioBeta2_is1" "DisplayName"
        SetRegView 64
    ${EndIf}
    ${If} $1 != ""
        !insertmacro Recusar "Encontramos o Estúdio Beta 2 separado. Para evitar misturar históricos, esta atualização foi cancelada. Suas instalações e dados continuam como estavam."
    ${EndIf}
    !endif
    StrLen $1 "$INSTDIR"
    IntOp $1 $1 + ${MAIOR_CAMINHO}
    ${If} $1 >= 258
        !insertmacro Recusar "O caminho do perfil é longo demais para esta instalação."
    ${EndIf}
    SetRegView 32
    ReadRegStr $0 HKLM "${RUNTIME}" "pv"
    ${If} $0 == ""
    ${OrIf} $0 == "0.0.0.0"
        ReadRegStr $0 HKCU "${RUNTIME}" "pv"
        ${If} $0 == ""
        ${OrIf} $0 == "0.0.0.0"
            !insertmacro Componente "o Microsoft Edge WebView2 Runtime" "https://developer.microsoft.com/microsoft-edge/webview2/#download"
        ${EndIf}
    ${EndIf}
    ${IfNot} ${FileExists} "$WINDIR\Sysnative\vcomp140.dll"
    ${OrIfNot} ${FileExists} "$WINDIR\Sysnative\msvcp140.dll"
    ${OrIfNot} ${FileExists} "$WINDIR\Sysnative\vcruntime140.dll"
    ${OrIfNot} ${FileExists} "$WINDIR\Sysnative\vcruntime140_1.dll"
        !insertmacro Componente "o Microsoft Visual C++ Redistributable x64" "https://learn.microsoft.com/pt-br/cpp/windows/latest-supported-vc-redist"
    ${EndIf}
    SetRegView 64
    !ifndef PROVA
        !insertmacro ExisteChave "${REGISTRO}"
        ${If} $9 != 2
        ${AndIf} $Anterior != "${PASTA}"
            !insertmacro Recusar "Já há um registro do Tucano. Confira Aplicativos instalados antes de continuar."
        ${EndIf}
    !endif
FunctionEnd
; Mesmo que haja um menu criado pela versão de desenvolvimento, ele é preservado.
!macro MenuAdicionar ext verbo chaveMenu rotulo modelo comandoMenu
    !define CHAVE "${MENU}\.${ext}\${verbo}"
    !insertmacro ExisteChave "${CHAVE}"
    ${If} $9 = 2
        WriteRegStr HKCU "${CHAVE}" "" "${rotulo}"
        WriteRegStr HKCU "${CHAVE}" "MUIVerb" "${rotulo}"
        WriteRegStr HKCU "${CHAVE}" "MultiSelectModel" "${modelo}"
        WriteRegStr HKCU "${CHAVE}" "NeverDefault" ""
        WriteRegStr HKCU "${CHAVE}\command" "" '${comandoMenu}'
        WriteRegDWORD HKCU "${REGISTRO}" "${chaveMenu}.${ext}" 1
    ${Else}
        StrCpy $7 1
    ${EndIf}
    !undef CHAVE
!macroend

!macro MenuRemover ext verbo chaveMenu comandoMenu
    !define CHAVE "${MENU}\.${ext}\${verbo}"
    ReadRegDWORD $1 HKCU "${REGISTRO}" "${chaveMenu}.${ext}"
    ReadRegStr $2 HKCU "${CHAVE}\command" ""
    ${If} $1 = 1
    ${AndIf} $2 == '${comandoMenu}'
        DeleteRegValue HKCU "${CHAVE}\command" ""
        DeleteRegKey /ifempty HKCU "${CHAVE}\command"
        DeleteRegValue HKCU "${CHAVE}" ""
        DeleteRegValue HKCU "${CHAVE}" "MUIVerb"
        DeleteRegValue HKCU "${CHAVE}" "MultiSelectModel"
        DeleteRegValue HKCU "${CHAVE}" "NeverDefault"
        DeleteRegKey /ifempty HKCU "${CHAVE}"
    ${EndIf}
    !undef CHAVE
!macroend

!macro Atalho pasta chave
    ${IfNot} ${FileExists} "${pasta}\Tucano.lnk"
        CreateShortcut "${pasta}\Tucano.lnk" "$INSTDIR\Upscale.exe"
        GetFileTime "${pasta}\Tucano.lnk" $1 $2
        WriteRegStr HKCU "${REGISTRO}" "${chave}" "$1/$2"
    ${EndIf}
!macroend

!macro RetirarAtalho pasta chave
    ReadRegStr $0 HKCU "${REGISTRO}" "${chave}"
    GetFileTime "${pasta}\Tucano.lnk" $1 $2
    ${IfNot} ${Errors}
    ${AndIf} $0 == "$1/$2"
        Delete "${pasta}\Tucano.lnk"
    ${EndIf}
    ClearErrors
!macroend

Section "Tucano" APP
    SectionIn RO

    ${If} $Anterior != ""
        StrCpy $INSTDIR "$Anterior"
        !insertmacro ExigirFechado "$INSTDIR" "Upscale.exe"
        !insertmacro ExigirFechado "$INSTDIR" "UpscaleCLI.exe"
        !insertmacro ExigirFechado "$INSTDIR" "_internal\motor\realesrgan-ncnn-vulkan.exe"
        !insertmacro ExigirFechado "$INSTDIR" "motor\realesrgan-ncnn-vulkan.exe"
        StrCpy $INSTDIR "${PASTA}.novo"
    ${EndIf}
    !insertmacro ConferirRaiz
    !ifndef PROVA
        CreateDirectory "$LOCALAPPDATA\Programs"
    !endif
    ; Criação exclusiva. Não usar uma pasta existente nem substituir outra instalação.
    System::Call 'kernel32::CreateDirectoryW(w "$INSTDIR",p 0)i.r0'
    ${If} $0 = 0
        !insertmacro Recusar "Não foi possível criar a pasta do Tucano. Confira se o destino já existe ou se há espaço disponível."
    ${EndIf}
    StrCpy $Instalando 1
    SetOverwrite off
    AllowSkipFiles off
    SetOutPath "$INSTDIR"
    !include "${ARQUIVOS}"
    SetOutPath "$INSTDIR"
    DetailPrint "Baixando e verificando o motor e os modelos oficiais…"
    nsExec::ExecToLog /TIMEOUT=180000 '"$INSTDIR\UpscaleCLI.exe" prepare-engine'
    Pop $0
    StrCmp $0 "0" motorPronto
        !insertmacro Recusar "Falha ao obter ou verificar o Real-ESRGAN do GitHub. Confira a conexão e tente instalar de novo."
    motorPronto:
    ClearErrors
    WriteUninstaller "$INSTDIR\Desinstalar.exe"
    ${If} ${Errors}
        !insertmacro Recusar "Falha ao preparar o desinstalador."
    ${EndIf}

    SetOutPath "$TEMP"
    ClearErrors
    FileOpen $1 "$INSTDIR\principal.flag" w
    FileClose $1
    ${If} ${Errors}
        !insertmacro Recusar "Não foi possível preparar o perfil."
    ${EndIf}
    StrCpy $2 0
    !ifndef PROVA
        ReadRegDWORD $2 HKCU "Software\TucanoUpscale\Interface" "Claro"
    !endif
    ; Validar antes da troca. Versões 2.x já migradas não precisam do importador.
    !ifdef PROVA
        StrCpy $4 "${PROVA}\perfil\TucanoPrincipal"
    !else
        StrCpy $4 "$LOCALAPPDATA\TucanoPrincipal"
    !endif
    !insertmacro ConferirPasta "$4"
    !insertmacro ConferirPasta "$4\migrado"
    ${If} $Anterior != ""
    ${AndIf} ${FileExists} "$Anterior\principal.flag"
    ${AndIf} ${FileExists} "$4\migrado"
        ClearErrors
        FileOpen $5 "$4\migrado" r
        ${IfNot} ${Errors}
            FileSeek $5 0 END $6
            FileSeek $5 0 SET
            FileReadByte $5 $7
            FileClose $5
            ${IfNot} ${Errors}
            ${AndIf} $6 = 1
            ${AndIf} $7 = 49
                DetailPrint "Perfil já migrado. Mantendo os dados atuais."
                Goto perfilPronto
            ${EndIf}
        ${EndIf}
    ${EndIf}
    DetailPrint "Preparando a fila e o histórico antes de atualizar..."
    ClearErrors
    ExecWait '"$INSTDIR\Upscale.exe" --prepare-profile $2' $0
    ${If} ${Errors}
        !insertmacro Recusar "O Windows não iniciou a preparação do perfil. Confira as permissões e tente novamente. A instalação anterior não foi alterada."
    ${ElseIf} $0 = 20
        !insertmacro Recusar "O pacote está incompleto. Baixe novamente o instalador oficial."
    ${ElseIf} $0 = 21
        !insertmacro Recusar "Não foi possível acessar a pasta de dados. Confira espaço e permissões. A instalação anterior não foi alterada."
    ${ElseIf} $0 = 22
        !insertmacro Recusar "Não foi possível ler ou converter o banco local. Feche o Tucano e as automações. Se persistir, preserve os dados e solicite suporte. Código 22."
    ${ElseIf} $0 = 23
        !insertmacro Recusar "O perfil encontrado não pôde ser validado. Para proteger a fila e o histórico, a atualização foi interrompida. Código 23."
    ${ElseIf} $0 != 0
        !insertmacro Recusar "A preparação do perfil terminou com o código $0. A instalação anterior não foi alterada."
    ${EndIf}
    perfilPronto:
    ClearErrors
    ${If} $Anterior != ""
        !insertmacro ExigirFechado "$Anterior" "Upscale.exe"
        !insertmacro ExigirFechado "$Anterior" "UpscaleCLI.exe"
        !insertmacro ExigirFechado "$Anterior" "_internal\motor\realesrgan-ncnn-vulkan.exe"
        !insertmacro ExigirFechado "$Anterior" "motor\realesrgan-ncnn-vulkan.exe"
        StrCpy $Reserva "$Anterior.recuperacao"
        StrCpy $3 0
        ${DoWhile} ${FileExists} "$Reserva\*.*"
            IntOp $3 $3 + 1
            StrCpy $Reserva "$Anterior.recuperacao.$3"
        ${Loop}
        ClearErrors
        Rename "$Anterior" "$Reserva"
        ${If} ${Errors}
            !insertmacro Recusar "Feche o Tucano e tente de novo. A versão anterior continua no lugar."
        ${EndIf}
    ${EndIf}
    ${If} $Anterior != ""
        StrCpy $6 0
        tentarTroca:
        ClearErrors
        Rename "$INSTDIR" "$Anterior"
        ${If} ${Errors}
            IntOp $6 $6 + 1
            ${If} $6 < 10
                Sleep 300
                Goto tentarTroca
            ${EndIf}
            ClearErrors
            Rename "$Reserva" "$Anterior"
            ${If} ${Errors}
                !insertmacro Recusar "O Windows bloqueou a restauração. Sua instalação anterior está em $Reserva. Não exclua essa pasta."
            ${EndIf}
            !insertmacro Recusar "O Windows bloqueou a troca. A cópia anterior foi preservada."
        ${EndIf}
        StrCpy $INSTDIR "$Anterior"
        StrCpy $Instalando 0
        !ifndef PROVA

        ; O Windows pode seguir a pasta movida. Renovar apenas links próprios.
        !insertmacro RetirarAtalho "$SMPROGRAMS" "Inicio"
        !insertmacro Atalho "$SMPROGRAMS" "Inicio"
        ReadRegStr $3 HKCU "${REGISTRO}" "Desktop"
        ${If} $3 != ""
            !insertmacro RetirarAtalho "$DESKTOP" "Desktop"
            !insertmacro Atalho "$DESKTOP" "Desktop"
        ${EndIf}
        WriteRegStr HKCU "${REGISTRO}" "DisplayVersion" "2.0.1"
        System::Call 'shell32::SHChangeNotify(i 0x08000000,i 0,p 0,p 0)'
        !endif
        Goto pronto
    ${EndIf}
    ClearErrors
    !ifndef PROVA
        WriteRegStr HKCU "${REGISTRO}" "DisplayName" "Tucano"
        WriteRegStr HKCU "${REGISTRO}" "DisplayVersion" "2.0.1"
        WriteRegStr HKCU "${REGISTRO}" "InstallLocation" "$INSTDIR"
        WriteRegStr HKCU "${REGISTRO}" "DisplayIcon" "$INSTDIR\Upscale.exe"
        WriteRegStr HKCU "${REGISTRO}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
        WriteRegDWORD HKCU "${REGISTRO}" "NoModify" 1
        WriteRegDWORD HKCU "${REGISTRO}" "NoRepair" 1
        !insertmacro Atalho "$SMPROGRAMS" "Inicio"
    !endif
    ${If} ${Errors}
        !insertmacro Recusar "Instalação incompleta. Confira o espaço e as permissões da sua conta."
    ${EndIf}
    StrCpy $Instalando 0
pronto:
SectionEnd

Section "Menu de imagens do Windows" MENUIMG
    ${If} $Anterior != ""
        Return
    ${EndIf}
    !ifndef PROVA
        StrCpy $7 0
        !insertmacro MenuAdicionar jpg "${VERBO}" Menu Tucano Player '${COMANDO}'
        !insertmacro MenuAdicionar jpg "shell\TucanoAmpliar" Direto "Tucano Flash" Single '${RAPIDO}'
        !insertmacro MenuAdicionar jpeg "${VERBO}" Menu Tucano Player '${COMANDO}'
        !insertmacro MenuAdicionar jpeg "shell\TucanoAmpliar" Direto "Tucano Flash" Single '${RAPIDO}'
        !insertmacro MenuAdicionar png "${VERBO}" Menu Tucano Player '${COMANDO}'
        !insertmacro MenuAdicionar png "shell\TucanoAmpliar" Direto "Tucano Flash" Single '${RAPIDO}'
        !insertmacro MenuAdicionar webp "${VERBO}" Menu Tucano Player '${COMANDO}'
        !insertmacro MenuAdicionar webp "shell\TucanoAmpliar" Direto "Tucano Flash" Single '${RAPIDO}'
        !insertmacro ExisteChave "${PASTAKEY}"
        ${If} $9 = 2
            WriteRegStr HKCU "${PASTAKEY}" "" "Tucano - Ampliar imagens da pasta"
            WriteRegStr HKCU "${PASTAKEY}" "NeverDefault" ""
            WriteRegStr HKCU "${PASTAKEY}" "MultiSelectModel" "Single"
            WriteRegStr HKCU "${PASTAKEY}\command" "" '${CMDPASTA}'
            WriteRegDWORD HKCU "${REGISTRO}" "Menu.Pasta" 1
        ${Else}
            StrCpy $7 1
        ${EndIf}
        System::Call 'shell32::SHChangeNotify(i 0x08000000,i 0,p 0,p 0)'
        ${If} $7 = 1
        ${OrIf} ${Errors}
            MessageBox MB_OK|MB_ICONINFORMATION "Alguns formatos já têm um comando Tucano ou não puderam ser registrados. Os comandos anteriores foram preservados." /SD IDOK
        ${EndIf}
    !endif
SectionEnd

Section /o "Atalho na área de trabalho" ATALHO
    ${If} $Anterior != ""
        Return
    ${EndIf}
    !ifndef PROVA
        !insertmacro Atalho "$DESKTOP" "Desktop"
    !endif
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
    !insertmacro MUI_DESCRIPTION_TEXT ${APP} "Baixa os modelos oficiais uma vez. Inclui o UpscaleCLI e o atalho no menu Iniciar. A fila de prompts começa desativada."
    !insertmacro MUI_DESCRIPTION_TEXT ${MENUIMG} "Abre o Tucano com as imagens selecionadas ao clicar com o botão direito em JPG, PNG ou WebP. Preserva os comandos já existentes."
    !insertmacro MUI_DESCRIPTION_TEXT ${ATALHO} "Cria um atalho na sua área de trabalho."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Function .onInstFailed
    ; Apenas após criar a pasta exclusiva e antes de completar a seção principal.
    ${If} $Instalando = 1
        !insertmacro ConferirRaiz
        !include "${CONFERIR}"
        SetOutPath "$TEMP"
        Delete "$INSTDIR\principal.flag"
        !include "${REMOVER}"
        !ifndef PROVA
            ReadRegStr $0 HKCU "${REGISTRO}" "InstallLocation"
            ${If} $0 == "$INSTDIR"
                ClearErrors
                !insertmacro RetirarAtalho "$SMPROGRAMS" "Inicio"
                DeleteRegKey HKCU "${REGISTRO}"
            ${EndIf}
        !endif
        Delete "$INSTDIR\Desinstalar.exe"
        !include "${PASTAS}"
        RMDir "$INSTDIR"
    ${EndIf}
FunctionEnd

Function un.onInit
    SetShellVarContext current
    SetRegView 64

    ${If} $INSTDIR != "${PASTA}"
        !insertmacro Recusar "Pasta de instalação não reconhecida."
    ${EndIf}
    !ifndef PROVA
        ReadRegStr $0 HKCU "${REGISTRO}" "InstallLocation"
        ${If} $0 != "$INSTDIR"
            !insertmacro Recusar "Este desinstalador não corresponde à instalação atual."
        ${EndIf}
    !endif
FunctionEnd
Section "Uninstall"
    !insertmacro ConferirRaiz
    !include "${CONFERIR}"
    !insertmacro ExigirFechado "$INSTDIR" "Upscale.exe"
    !insertmacro ExigirFechado "$INSTDIR" "UpscaleCLI.exe"
    !insertmacro ExigirFechado "$INSTDIR" "motor\realesrgan-ncnn-vulkan.exe"
    SetOutPath "$TEMP"
    ; Remover apenas os caminhos da compilação. Manter arquivos extras e os dados do perfil.
    ClearErrors
    Delete "$INSTDIR\principal.flag"
        !include "${REMOVER}"
    ${If} ${Errors}
        !insertmacro Recusar "Feche o Tucano e as automações em execução. Depois tente novamente."
    ${EndIf}

    !ifndef PROVA
        !insertmacro MenuRemover jpg "${VERBO}" Menu '${COMANDO}'
        !insertmacro MenuRemover jpg "shell\TucanoAmpliar" Direto '${RAPIDO}'
        !insertmacro MenuRemover jpeg "${VERBO}" Menu '${COMANDO}'
        !insertmacro MenuRemover jpeg "shell\TucanoAmpliar" Direto '${RAPIDO}'
        !insertmacro MenuRemover png "${VERBO}" Menu '${COMANDO}'
        !insertmacro MenuRemover png "shell\TucanoAmpliar" Direto '${RAPIDO}'
        !insertmacro MenuRemover webp "${VERBO}" Menu '${COMANDO}'
        !insertmacro MenuRemover webp "shell\TucanoAmpliar" Direto '${RAPIDO}'
        ReadRegDWORD $1 HKCU "${REGISTRO}" "Menu.Pasta"
        ReadRegStr $2 HKCU "${PASTAKEY}\command" ""
        ${If} $1 = 1
        ${AndIf} $2 == '${CMDPASTA}'
            DeleteRegValue HKCU "${PASTAKEY}\command" ""
            DeleteRegKey /ifempty HKCU "${PASTAKEY}\command"
            DeleteRegValue HKCU "${PASTAKEY}" ""
            DeleteRegValue HKCU "${PASTAKEY}" "NeverDefault"
            DeleteRegValue HKCU "${PASTAKEY}" "MultiSelectModel"
            DeleteRegKey /ifempty HKCU "${PASTAKEY}"
        ${EndIf}
        ClearErrors
        !insertmacro RetirarAtalho "$SMPROGRAMS" "Inicio"
        !insertmacro RetirarAtalho "$DESKTOP" "Desktop"
        DeleteRegKey HKCU "${REGISTRO}"
        System::Call 'shell32::SHChangeNotify(i 0x08000000,i 0,p 0,p 0)'
    !endif
    Delete "$INSTDIR\Desinstalar.exe"
    !include "${PASTAS}"
    RMDir "$INSTDIR"
SectionEnd
