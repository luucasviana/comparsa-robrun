; Instalador do Comparsa. Quem chama é o montar.py, que passa Versao, Trabalho (o pacote e os termos prontos) e Saida.
; Instala só para o usuário, sem pedir senha de administrador.

#define Repositorio "https://github.com/luucasviana/comparsa-robrun"
#define Abre "Filename: ""{app}\python\pythonw.exe""; Parameters: """"""{app}\app\abrir.py""""""; WorkingDir: ""{app}\app"""
; O nome que a janela (moldura.py) segura enquanto está aberta.
#define Janela "Comparsa http://127.0.0.1:8765"
#define Atalho Abre + "; IconFilename: ""{app}\app\comparsa.ico""; Comment: ""{cm:Comentario}""; AppUserModelID: ""Comparsa.Painel"""

[Setup]
AppId={{6E2B0C8D-4B7E-4E0B-9C5A-7D1F3A9C52E1}
AppName=Comparsa
AppVersion={#Versao}
AppVerName=Comparsa {#Versao}
AppPublisher=@luucasviana
AppPublisherURL={#Repositorio}
AppSupportURL={#Repositorio}/issues
AppUpdatesURL={#Repositorio}/releases/latest
VersionInfoVersion={#Versao}
DefaultDirName={autopf}\Comparsa
PrivilegesRequired=lowest
; Só faz sentido em instalador com senha de administrador. Aqui, o programa aberto no fim herdaria a trava e não leria pasta com atalho.
RedirectionGuard=no
SetupArchitecture=x64
MinVersion=10.0.17763
AppMutex=Comparsa.Aberto
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
UninstallDisplayName=Comparsa
UninstallDisplayIcon={app}\app\comparsa.ico
SetupIconFile=..\comparsa.ico
WizardStyle=modern dark includetitlebar hidebevels
WizardBackColor=#1E1E1D
WizardImageFile=imagens\lateral-*.png
WizardImageBackColor=#CBF734
WizardSmallImageFile=imagens\canto-*.png
WizardSmallImageBackColor=none
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes
OutputDir={#Saida}
OutputBaseFilename=Comparsa-Setup

; O primeiro é o que vale para quem usa o Windows em outro idioma.
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"; LicenseFile: "{#Trabalho}\termos-en.rtf"
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"; LicenseFile: "{#Trabalho}\termos-pt.rtf"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"; LicenseFile: "{#Trabalho}\termos-es.rtf"

[Messages]
pt.SelectLanguageTitle=Idioma
pt.SelectLanguageLabel=Escolha o seu idioma.
pt.WizardLicense=Termos de uso
pt.LicenseLabel=Leia com calma antes de continuar.
pt.LicenseLabel3=Para instalar o Comparsa, você precisa aceitar estes termos.
pt.LicenseAccepted=&Li e aceito os termos
pt.LicenseNotAccepted=&Não aceito
pt.WizardSelectTasks=Atalhos
pt.SelectTasksDesc=Onde você quer encontrar o Comparsa?
pt.SelectTasksLabel2=Marque os atalhos que quiser e clique em Instalar.
pt.InstallingLabel=Copiando o Comparsa para o seu PC. Leva cerca de um minuto.
pt.FinishedHeadingLabel=Comparsa instalado
pt.FinishedLabel=Na primeira vez, ele baixa a parte que reconhece a fala (464 MB) e mostra como pegar a chave grátis que traduz.
pt.FinishedLabelNoIcons=Na primeira vez, ele baixa a parte que reconhece a fala (464 MB) e mostra como pegar a chave grátis que traduz.
pt.ClickFinish=Bom jogo!
pt.SetupAppRunningError=O Comparsa está aberto.%n%nFeche a janela dele e clique em OK para continuar.
pt.UninstallAppRunningError=O Comparsa está aberto.%n%nFeche a janela dele e clique em OK para continuar.
pt.ConfirmUninstall=Quer desinstalar o Comparsa?
pt.UninstalledAll=O Comparsa foi desinstalado.
en.SelectLanguageTitle=Language
en.SelectLanguageLabel=Choose your language.
en.WizardLicense=Terms of use
en.LicenseLabel=Please read this before you continue.
en.LicenseLabel3=To install Comparsa, you need to accept these terms.
en.LicenseAccepted=I have read and &accept the terms
en.LicenseNotAccepted=I &don't accept
en.WizardSelectTasks=Shortcuts
en.SelectTasksDesc=Where do you want to find Comparsa?
en.SelectTasksLabel2=Pick the shortcuts you want and click Install.
en.InstallingLabel=Copying Comparsa to your PC. This takes about a minute.
en.FinishedHeadingLabel=Comparsa is installed
en.FinishedLabel=The first time, it downloads the part that recognizes speech (464 MB) and shows you how to get the free key that translates.
en.FinishedLabelNoIcons=The first time, it downloads the part that recognizes speech (464 MB) and shows you how to get the free key that translates.
en.ClickFinish=Have a good game!
en.SetupAppRunningError=Comparsa is open.%n%nClose its window and click OK to continue.
en.UninstallAppRunningError=Comparsa is open.%n%nClose its window and click OK to continue.
en.ConfirmUninstall=Do you want to uninstall Comparsa?
en.UninstalledAll=Comparsa has been uninstalled.
es.SelectLanguageTitle=Idioma
es.SelectLanguageLabel=Elige tu idioma.
es.WizardLicense=Términos de uso
es.LicenseLabel=Lee con calma antes de continuar.
es.LicenseLabel3=Para instalar Comparsa, tienes que aceptar estos términos.
es.LicenseAccepted=&Leí y acepto los términos
es.LicenseNotAccepted=&No acepto
es.WizardSelectTasks=Accesos directos
es.SelectTasksDesc=¿Dónde quieres encontrar Comparsa?
es.SelectTasksLabel2=Marca los accesos directos que quieras y haz clic en Instalar.
es.InstallingLabel=Copiando Comparsa en tu PC. Tarda cerca de un minuto.
es.FinishedHeadingLabel=Comparsa instalado
es.FinishedLabel=La primera vez, descarga la parte que reconoce la voz (464 MB) y te muestra cómo conseguir la clave gratis que traduce.
es.FinishedLabelNoIcons=La primera vez, descarga la parte que reconoce la voz (464 MB) y te muestra cómo conseguir la clave gratis que traduce.
es.ClickFinish=¡Buena partida!
es.SetupAppRunningError=Comparsa está abierto.%n%nCierra su ventana y haz clic en Aceptar para continuar.
es.UninstallAppRunningError=Comparsa está abierto.%n%nCierra su ventana y haz clic en Aceptar para continuar.
es.ConfirmUninstall=¿Quieres desinstalar Comparsa?
es.UninstalledAll=Comparsa se desinstaló.

[CustomMessages]
pt.NaMesa=Na área de trabalho
pt.NoIniciar=No menu Iniciar
pt.AbrirAgora=Abrir o Comparsa agora
pt.Comentario=Tradutor de voz para ROB RUN
pt.ApagarDados=Quer apagar também a sua chave, as suas preferências e a parte que reconhece a fala?%n%nSe você vai instalar de novo, clique em Não.
en.NaMesa=On the desktop
en.NoIniciar=In the Start menu
en.AbrirAgora=Open Comparsa now
en.Comentario=Voice translator for ROB RUN
en.ApagarDados=Do you also want to delete your key, your preferences and the part that recognizes speech?%n%nIf you're going to install it again, click No.
es.NaMesa=En el escritorio
es.NoIniciar=En el menú Inicio
es.AbrirAgora=Abrir Comparsa ahora
es.Comentario=Traductor de voz para ROB RUN
es.ApagarDados=¿Quieres borrar también tu clave, tus preferencias y la parte que reconoce la voz?%n%nSi vas a instalarlo de nuevo, haz clic en No.

[Tasks]
Name: "mesa"; Description: "{cm:NaMesa}"
Name: "iniciar"; Description: "{cm:NoIniciar}"

; Numa atualização, sai tudo da versão anterior antes: arquivo velho no meio das bibliotecas novas quebra o programa.
[InstallDelete]
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "{#Trabalho}\pacote\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

; O da pasta existe sempre: é por onde abre quem não quis atalho nenhum.
[Icons]
Name: "{app}\Comparsa"; {#Atalho}
Name: "{autodesktop}\Comparsa"; Tasks: mesa; {#Atalho}
Name: "{autoprograms}\Comparsa"; Tasks: iniciar; {#Atalho}

[Run]
{#Abre}; Description: "{cm:AbrirAgora}"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\python"

[Code]
const
  Lima = $0034F7CB;  { #CBF734, com as cores de trás para a frente }

var
  VerdeAteEmbaixo: TPanel;

{ O programa chama com /ATUALIZAR quando a pessoa clica em "Atualizar agora". }
function Atualizando: Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/ATUALIZAR') = 0 then
      Result := True;
end;

{ A janela é outro processo e também prende o Python: os dois têm que sair antes da troca. }
function InitializeSetup: Boolean;
var
  Voltas: Integer;
begin
  Voltas := 0;
  while Atualizando and CheckForMutexes('Comparsa.Aberto,{#Janela}') and (Voltas < 300) do
  begin
    Sleep(100);
    Voltas := Voltas + 1;
  end;
  Result := Voltas < 300;
end;

{ Numa atualização, o Comparsa volta sempre: na versão nova ou, se não deu, na que ficou. }
procedure DeinitializeSetup;
var
  Pasta: String;
  Codigo: Integer;
begin
  if not Atualizando then
    Exit;
  try
    Pasta := ExpandConstant('{app}');
  except
    Pasta := ExpandConstant('{autopf}\Comparsa');
  end;
  if not Exec(Pasta + '\python\pythonw.exe', '"' + Pasta + '\app\abrir.py"', Pasta + '\app', SW_SHOWNORMAL, ewNoWait, Codigo) then
    ShellExec('open', '{#Repositorio}/releases/latest', '', '', SW_SHOWNORMAL, ewNoWait, Codigo);
end;

procedure Pintar(Texto: TNewStaticText);
begin
  Texto.StyleElements := Texto.StyleElements - [seFont];
  Texto.Font.Color := Lima;
end;

procedure InitializeWizard;
begin
  Pintar(WizardForm.PageNameLabel);
  Pintar(WizardForm.FinishedHeadingLabel);

  { O ícone do canto termina onde o texto termina, em vez de colar na borda. }
  WizardForm.WizardSmallBitmapImage.Left := WizardForm.InnerNotebook.Left + WizardForm.InnerNotebook.Width - WizardForm.WizardSmallBitmapImage.Width;

  { Na última tela, a imagem acaba antes dos botões: este painel leva o verde até a borda. }
  VerdeAteEmbaixo := TPanel.Create(WizardForm);
  VerdeAteEmbaixo.Parent := WizardForm;
  VerdeAteEmbaixo.BevelOuter := bvNone;
  VerdeAteEmbaixo.StyleElements := VerdeAteEmbaixo.StyleElements - [seClient];
  VerdeAteEmbaixo.ParentBackground := False;
  VerdeAteEmbaixo.Color := Lima;
  VerdeAteEmbaixo.SetBounds(0, WizardForm.OuterNotebook.Height, WizardForm.WizardBitmapImage2.Width, WizardForm.ClientHeight - WizardForm.OuterNotebook.Height);
  VerdeAteEmbaixo.Visible := False;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  VerdeAteEmbaixo.Visible := CurPageID = wpFinished;
  if CurPageID = wpSelectTasks then
    WizardForm.NextButton.Caption := SetupMessage(msgButtonInstall)
  else if CurPageID = wpFinished then
    WizardForm.NextButton.Caption := SetupMessage(msgButtonFinish)
  else
    WizardForm.NextButton.Caption := SetupMessage(msgButtonNext);
end;

{ O programa começa no idioma escolhido aqui. Depois da primeira vez, vale o que a pessoa escolheu nos ajustes. }
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    SaveStringToFile(ExpandConstant('{app}\app\idioma.txt'), ActiveLanguage, False);
end;

{ Só o que é do Comparsa, item por item: a pasta pode ter outra coisa da pessoa dentro. }
procedure ApagarDados;
var
  Dados: String;
begin
  Dados := GetEnv('USERPROFILE') + '\.tradutor-voz';
  DelTree(Dados + '\chave*.bin', False, True, False);
  DeleteFile(Dados + '\config.json');
  DeleteFile(Dados + '\config.estragado.json');
  DeleteFile(Dados + '\config.tmp');
  DeleteFile(Dados + '\janela.json');
  DeleteFile(Dados + '\registro.txt');
  DelTree(Dados + '\webview', True, True, True);
  DelTree(Dados + '\edge', True, True, True);
  DelTree(Dados + '\modelo', True, True, True);
  DelTree(Dados + '\atualizacao', True, True, True);
  RemoveDir(Dados);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and
     (SuppressibleMsgBox(CustomMessage('ApagarDados'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES) then
    ApagarDados;
end;
