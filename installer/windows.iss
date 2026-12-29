; The build helper supplies AppVersion, RuntimeDir and the pinned RuntimeId.
#ifndef AppVersion
  #error AppVersion must be defined
#endif
#ifndef RuntimeDir
  #error RuntimeDir must be defined
#endif
#ifndef RuntimeId
  #error RuntimeId must be defined
#endif
#define BackendDigest GetSHA256OfFile(AddBackslash(SourcePath) + "..\codex_shared_onboard.py")

[Setup]
AppId={{74E267EE-C170-4BF4-9896-B332F2312852}
AppName=Codex Shared
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\CodexShared
DisableDirPage=no
DisableProgramGroupPage=yes
DisableWelcomePage=no
UsePreviousAppDir=not IsTestProfile
UsePreviousLanguage=no
LanguageDetectionMethod=uilanguage
ShowLanguageDialog=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=no
RestartApplications=no
Uninstallable=yes
CreateUninstallRegKey=not IsTestProfile
SetupMutex=CodexShared.WindowsSetup
OutputBaseFilename=CodexShared-Setup-{#AppVersion}
WizardStyle=modern
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Files]
Source: "..\codex_shared_onboard.py"; Flags: dontcopy
Source: "{#RuntimeDir}\*"; DestDir: "{tmp}\preview-runtime"; Flags: dontcopy recursesubdirs
Source: "{#RuntimeDir}\*"; DestDir: "{app}\runtime\{#RuntimeId}"; Excludes: "LICENSE.txt"; Flags: recursesubdirs replacesameversion; Check: RuntimeFileNeedsCopy
Source: "..\codex_shared_onboard.py"; DestDir: "{app}\runtime"; DestName: "codex_shared_uninstall.py"; Flags: ignoreversion
; An Inno-owned file distinguishes a runtime-only install from an unrelated directory.
Source: "{#RuntimeDir}\LICENSE.txt"; DestDir: "{app}\runtime"; DestName: "CodexShared-Python-LICENSE.txt"; Check: not IsTestProfile
Source: "{#RuntimeDir}\LICENSE.txt"; DestDir: "{app}\runtime"; DestName: "CodexShared-Test-Python-LICENSE.txt"; Check: IsTestProfile

[CustomMessages]
english.MissingTestPaths=Test mode requires explicit /DIR, /CODEXDIR and /SHAREDDIR paths.
english.UnsafePrefix=Choose a new or empty installation folder, or the folder of an existing Codex Shared installation.
english.UnsafeRuntime=Setup found an unmanaged runtime or a redirected folder. Choose another installation folder.
english.RuntimeBusy=Setup cannot replace a runtime file. Stop the Codex Shared daemon, close other Codex Shared commands, and retry.
english.ModeTitle=Choose how to set up Codex Shared
english.ModeDescription=Choose the operation for this Windows account.
english.ModeConnect=Connect to a shared folder from another device
english.ModeCreate=Initialize a shared folder for a first device
english.ModeUpdate=Update an existing installation
english.ModeRepair=Repair an existing installation
english.ModeHelp=Updates and repairs reuse existing settings. You can request additional components on the next pages.
english.SharedTitle=Shared folder
english.SharedDescription=Choose the folder that devices use to exchange data.
english.SharedHelp=Leave the field empty to use the existing or default shared folder. For an existing synchronized folder, choose it directly.
english.SharedField=Shared folder
english.AbsoluteFolder=Enter a full folder path or select a folder with Browse.
english.DiagnosticsTitle=Preflight checks
english.DiagnosticsDescription=Review the local installation, Codex, Git, Syncthing and native memory status.
english.DiagnosticsPending=Checking this computer...
english.DiagnosticsFailed=The local checks reported a problem. Review the results before continuing.
english.ManagedVersion=Installed version
english.DiagnosticsLabel=Local diagnostics
english.ComponentsTitle=Choose components
english.ComponentsDescription=The Codex Shared CLI is always installed.
english.ComponentsHelp=Select only the changes you want to make. Capture and native consolidation can use model quota when the daemon runs.
english.ComponentSkills=Link shared skills
english.ComponentExchange=Enable local memory exchange
english.ComponentProject=Register a project
english.ComponentDelivery=Deliver notes to local Codex memory
english.ComponentNative=Deliver notes and request native consolidation
english.ComponentAutostart=Start the daemon at Windows sign-in
english.ComponentSyncthing=Configure the shared folder in local Syncthing
english.ComponentAdopt=Adopt recognized legacy CLI launchers
english.ComponentPath=Add the CLI launchers to my user PATH
english.ProjectTitle=Project to register
english.ProjectDescription=Choose an existing project directory and a slug used on each device.
english.ProjectSlug=Project slug (for example, my-project)
english.ProjectRoot=Existing project directory
english.ProjectCapture=Extract knowledge from all chats in this project
english.CaptureHelp=This option is independent of Codex memory settings. It can use model quota. Add #no-share to a message to skip that turn.
english.LegacyHint=Existing commands found in .local\bin. Choose legacy adoption on the next page to back up recognized commands before replacing them.
english.PlanDetails=Technical details
english.FinishNext=To check the installation, open a new terminal and run codex-shared doctor.
english.InvalidSlug=Enter up to 64 lowercase letters, digits and single hyphens. Begin and end with a letter or digit.
english.InvalidProjectRoot=Select an existing project directory.
english.MigrationTitle=Migration from 0.4
english.MigrationDescription=Choose whether to inspect an older local memory layout.
english.MigrationIntro=Preview the migration before deciding whether to apply it. Keep the default source to use current local memories, or choose a trusted shared snapshot.
english.MigrationInspect=Preview a 0.4 migration
english.MigrationSource=Source (active, current, or a snapshot ID)
english.MigrationReviewTitle=Review the 0.4 migration
english.MigrationReviewDescription=Confirm the migration only after reviewing the source, changes and warnings below.
english.MigrationApprove=Apply the migration described above during installation
english.MigrationPending=Checking the migration source...
english.MigrationInvalid=The migration preview failed. Go back to change the source, or continue without migration.
english.PreviewTitle=Review the installation plan
english.PreviewDescription=Review the actual dry run before installing.
english.PreviewPending=Preparing the installation plan...
english.PreviewFailed=Setup could not prepare an installation plan. Review the results, then go back and correct the settings.
english.ApplyPending=Applying the Codex Shared installation...
english.ApplyFailed=Codex Shared setup failed. Review the details, resolve the reported problem and run Setup again.
english.FailedHeading=Codex Shared setup is incomplete
english.DoctorFailed=The CLI is installed. Doctor reported a problem. Review the diagnostics below.
english.FinishSummary=Codex Shared was installed. Setup details and local diagnostics are below.
english.OutputUnavailable=Some process output could not be captured.
english.ProcessExit=Process exit code
english.ProcessStart=Could not start
english.BackendLanguageUnavailable=Could not set the language of the setup backend.
english.ApplyLabel=Installation changes
english.RemovalMissing=The uninstaller's Python runtime or removal script is missing. Run Setup in Repair mode before uninstalling.
english.RemovalChanged=The removal script differs from the version owned by this installer. Run Setup in Repair mode before uninstalling.
english.RemovalTestOnly=Only an isolated test installation accepts /TESTPROFILE.
english.RemovalFailed=Codex Shared refused to uninstall. Review the details, resolve the reported problem and retry. The installer has kept the runtime and uninstall entry.
english.ErrorDetail=For the full process output, run Setup or Uninstall again with /LOG.
russian.MissingTestPaths=Для тестового режима явно укажите пути /DIR, /CODEXDIR и /SHAREDDIR.
russian.UnsafePrefix=Выберите новую или пустую папку либо папку существующей установки Codex Shared.
russian.UnsafeRuntime=Обнаружена сторонняя среда выполнения или перенаправленная папка. Выберите другую папку установки.
russian.RuntimeBusy=Не удалось заменить файл среды выполнения. Остановите фоновый процесс Codex Shared, завершите другие команды Codex Shared и повторите попытку.
russian.ModeTitle=Настройка Codex Shared
russian.ModeDescription=Выберите действие для этой учётной записи Windows.
russian.ModeConnect=Подключить общую папку с другого устройства
russian.ModeCreate=Подготовить общую папку для первого устройства
russian.ModeUpdate=Обновить существующую установку
russian.ModeRepair=Восстановить существующую установку
russian.ModeHelp=Обновление и восстановление используют существующие настройки. На следующих страницах можно выбрать дополнительные компоненты.
russian.SharedTitle=Общая папка
russian.SharedDescription=Выберите папку для обмена данными между устройствами.
russian.SharedHelp=Оставьте поле пустым, чтобы использовать прежнюю папку или путь по умолчанию. Можно также указать существующую синхронизируемую папку.
russian.SharedField=Общая папка
russian.AbsoluteFolder=Укажите полный путь или выберите папку через «Обзор».
russian.DiagnosticsTitle=Предварительная проверка
russian.DiagnosticsDescription=Сведения об установке, Codex, Git, Syncthing и встроенной памяти.
russian.DiagnosticsPending=Проверка компьютера...
russian.DiagnosticsFailed=Проверка выявила проблему. Изучите результаты перед продолжением.
russian.ManagedVersion=Установленная версия
russian.DiagnosticsLabel=Локальная диагностика
russian.ComponentsTitle=Выбор компонентов
russian.ComponentsDescription=Командная строка Codex Shared устанавливается всегда.
russian.ComponentsHelp=Выберите нужные изменения. Запись бесед и встроенная консолидация могут расходовать квоту модели при работе фонового процесса.
russian.ComponentSkills=Подключить общие навыки
russian.ComponentExchange=Включить локальный обмен памятью
russian.ComponentProject=Зарегистрировать проект
russian.ComponentDelivery=Доставлять заметки в локальную память Codex
russian.ComponentNative=Доставлять заметки и запускать встроенную консолидацию
russian.ComponentAutostart=Запускать фоновый процесс при входе в Windows
russian.ComponentSyncthing=Настроить общую папку в локальном Syncthing
russian.ComponentAdopt=Принять распознанные старые команды запуска
russian.ComponentPath=Добавить команды запуска в пользовательский PATH
russian.ProjectTitle=Регистрация проекта
russian.ProjectDescription=Выберите существующую папку и укажите идентификатор проекта, общий для всех устройств.
russian.ProjectSlug=Идентификатор проекта (например, my-project)
russian.ProjectRoot=Существующая папка проекта
russian.ProjectCapture=Извлекать знания из всех чатов этого проекта
russian.CaptureHelp=Сбор работает независимо от настроек памяти Codex и может расходовать квоту моделей. Добавьте #no-share в сообщение, чтобы пропустить этот ход.
russian.LegacyHint=В .local\bin обнаружены прежние команды. Для их переноса выберите соответствующий пункт на следующей странице. Мастер сохранит копии распознанных команд.
russian.PlanDetails=Технические подробности
russian.FinishNext=Для проверки откройте новый терминал и выполните codex-shared doctor.
russian.InvalidSlug=Введите до 64 строчных латинских букв, цифр и одиночных дефисов. Начните и закончите буквой или цифрой.
russian.InvalidProjectRoot=Выберите существующую папку проекта.
russian.MigrationTitle=Миграция с версии 0.4
russian.MigrationDescription=При необходимости проверьте прежнюю структуру локальной памяти.
russian.MigrationIntro=Сначала просмотрите план миграции. Для текущей локальной памяти оставьте источник по умолчанию. Можно также выбрать доверенный общий снимок.
russian.MigrationInspect=Просмотреть план миграции с версии 0.4
russian.MigrationSource=Источник (active, current или идентификатор снимка)
russian.MigrationReviewTitle=План миграции с версии 0.4
russian.MigrationReviewDescription=Перед подтверждением проверьте источник, список изменений и предупреждения.
russian.MigrationApprove=Выполнить описанную миграцию при установке
russian.MigrationPending=Проверка источника миграции...
russian.MigrationInvalid=План миграции недоступен. Вернитесь и измените источник либо продолжите без миграции.
russian.PreviewTitle=План установки
russian.PreviewDescription=Проверьте результаты пробного запуска перед установкой.
russian.PreviewPending=Подготовка плана установки...
russian.PreviewFailed=Не удалось подготовить план установки. Изучите результаты, вернитесь и исправьте настройки.
russian.ApplyPending=Установка Codex Shared...
russian.ApplyFailed=Установка Codex Shared прервалась. Изучите сведения, устраните причину и запустите установщик снова.
russian.FailedHeading=Установка Codex Shared не завершена
russian.DoctorFailed=Командная строка установлена. Диагностика выявила проблему. Сведения приведены ниже.
russian.FinishSummary=Codex Shared установлен. Ниже приведены изменения и результаты диагностики.
russian.OutputUnavailable=Не удалось получить часть вывода процесса.
russian.ProcessExit=Код завершения процесса
russian.ProcessStart=Не удалось запустить
russian.BackendLanguageUnavailable=Не удалось задать язык для команд установщика.
russian.ApplyLabel=Изменения при установке
russian.RemovalMissing=Отсутствует встроенный Python или скрипт удаления. Перед удалением запустите установщик в режиме восстановления.
russian.RemovalChanged=Скрипт удаления отличается от версии установщика. Перед удалением запустите установщик в режиме восстановления.
russian.RemovalTestOnly=Параметр /TESTPROFILE допустим только для изолированной тестовой установки.
russian.RemovalFailed=Codex Shared отказался выполнять удаление. Изучите сведения, устраните причину и повторите попытку. Среда выполнения и запись об удалении сохранены.
russian.ErrorDetail=Для получения полного вывода запустите установку или удаление с параметром /LOG.

[Code]
const
  PythonOptions = '-I -B -X utf8 ';
  LineBreak = #13#10;
  MarkerName = '\install.json';
  RuntimeFolder = '\runtime\{#RuntimeId}';
  RuntimePython = '\runtime\{#RuntimeId}\python.exe';
  RemovalScript = '\runtime\codex_shared_uninstall.py';
  RuntimeOwner = '\runtime\CodexShared-Python-LICENSE.txt';
  TestRuntimeOwner = '\runtime\CodexShared-Test-Python-LICENSE.txt';
  InstalledScript = '\app\codex_shared_onboard.py';
  ReparsePointAttribute = $400;
  DirectoryAttribute = $10;
  InvalidFileAttributes = $FFFFFFFF;
  WriteAndDeleteAccess = $40010000;
  ShareReadWriteDelete = $7;
  OpenExisting = 3;
  ProfileProbe = 'import json, pathlib, sys; ' +
    'record = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding=''utf-8-sig'')); ' +
    'print(record[''version''], record[''codex_dir''], record[''shared_dir''], sep=chr(10))';
  SkillsOption = 0;
  ExchangeOption = 1;
  ProjectOption = 2;
  DeliveryOption = 3;
  NativeOption = 4;
  AutostartOption = 5;
  SyncthingOption = 6;
  AdoptOption = 7;
  PathOption = 8;

var
  ModePage, ComponentsPage: TInputOptionWizardPage;
  SharedPage, DiagnosticsPage, ProjectPage, MigrationPage, MigrationReviewPage, PreviewPage: TWizardPage;
  SharedPath, ProjectSlug, ProjectRoot, MigrationSource: TNewEdit;
  CaptureProject, InspectMigration, ApproveMigration: TNewCheckBox;
  DiagnosticsMemo, MigrationMemo, PreviewMemo, FinishedMemo: TNewMemo;
  SelectedPrefix, PreparedArguments, SetupOutput, DoctorOutput: String;
  PayloadReady, MigrationApproved, PreviewSucceeded, DoctorSucceeded: Boolean;
  FreshRuntime, BackendFailed, RuntimeOnlyUninstall: Boolean;

function GetWinFileAttributes(const FileName: String): LongWord;
  external 'GetFileAttributesW@kernel32.dll stdcall';

function OpenRuntimeFile(const FileName: String; Access, ShareMode: LongWord;
  Security: THandle; Disposition, Flags: LongWord; Template: THandle): THandle;
  external 'CreateFileW@kernel32.dll stdcall';

function CloseRuntimeFile(Handle: THandle): Boolean;
  external 'CloseHandle@kernel32.dll stdcall';

function SetProcessEnvironmentVariable(const Name, Value: String): Boolean;
  external 'SetEnvironmentVariableW@kernel32.dll stdcall';

procedure SetBackendLanguage;
var
  LanguageCode: String;
begin
  if ActiveLanguage = 'russian' then
    LanguageCode := 'ru'
  else
    LanguageCode := 'en';
  if not SetProcessEnvironmentVariable('CODEX_SHARED_UI_LANGUAGE', LanguageCode) then
    Log(CustomMessage('BackendLanguageUnavailable'));
end;

function IsTestProfile: Boolean;
begin
  Result := ExpandConstant('{param:TESTPROFILE|0}') = '1';
end;

function SetupPrefix: String;
begin
  Result := RemoveBackslashUnlessRoot(WizardDirValue);
end;

function QuoteArgument(const Value: String): String;
var
  Index, Slashes: Integer;
begin
  Result := '"';
  Slashes := 0;
  for Index := 1 to Length(Value) do begin
    if Value[Index] = '\' then
      Slashes := Slashes + 1
    else begin
      if Value[Index] = '"' then
        Result := Result + StringOfChar('\', Slashes * 2 + 1)
      else
        Result := Result + StringOfChar('\', Slashes);
      Result := Result + Value[Index];
      Slashes := 0;
    end;
  end;
  Result := Result + StringOfChar('\', Slashes * 2) + '"';
end;

function CodexOverride: String;
begin
  Result := Trim(ExpandConstant('{param:CODEXDIR|}'));
end;

function SharedOverride: String;
begin
  Result := Trim(ExpandConstant('{param:SHAREDDIR|}'));
  if not WizardSilent and not IsTestProfile then
    Result := Trim(SharedPath.Text);
end;

function IsAbsoluteFolder(const Path: String): Boolean;
begin
  Result := False;
  if Length(Path) >= 3 then
    Result := ((Path[2] = ':') and ((Path[3] = '\') or (Path[3] = '/'))) or
      (Copy(Path, 1, 2) = '\\');
end;

function ProfileArguments(const ExistingCodex, ExistingShared: String): String;
var
  Path: String;
begin
  Result := '';
  Path := CodexOverride;
  if Path = '' then
    Path := ExistingCodex;
  if Path <> '' then
    Result := Result + ' --codex-dir ' + QuoteArgument(Path);
  Path := SharedOverride;
  if Path = '' then
    Path := ExistingShared;
  if Path <> '' then
    Result := Result + ' --shared-dir ' + QuoteArgument(Path);
end;

function SetupMode: String;
begin
  if WizardSilent then begin
    if (ExpandConstant('{param:UPDATEONLY|0}') = '1') or FileExists(SetupPrefix + MarkerName) then
      Result := 'update'
    else
      Result := 'connect';
    Exit;
  end;

  case ModePage.SelectedValueIndex of
    1: Result := 'create';
    2: Result := 'update';
    3: Result := 'repair';
    else Result := 'connect';
  end;
end;

function SelectedSource: String;
begin
  Result := Trim(MigrationSource.Text);
  if Result = '' then
    Result := 'active';
end;

function StageScript: String;
begin
  Result := ExpandConstant('{tmp}\codex_shared_onboard.py');
end;

function PreviewPython: String;
begin
  Result := ExpandConstant('{tmp}\preview-runtime\python.exe');
end;

procedure StagePayload;
begin
  if PayloadReady then
    Exit;
  ExtractTemporaryFile('codex_shared_onboard.py');
  ExtractTemporaryFiles('{tmp}\preview-runtime\*');
  PayloadReady := True;
end;

function CaptureProcess(const Executable, Parameters, WorkingDir: String; var Report: String): Boolean;
var
  ExitCode: Integer;
  Output: TExecOutput;
begin
  Result := False;
  Report := '';
  try
    if not ExecAndCaptureOutput(Executable, Parameters, WorkingDir, SW_SHOWNORMAL,
      ewWaitUntilTerminated, ExitCode, Output) then begin
      Report := CustomMessage('ProcessStart') + ' ' + Executable + LineBreak + SysErrorMessage(ExitCode);
      Exit;
    end;

    Report := StringJoin(LineBreak, Output.StdOut);
    if GetArrayLength(Output.StdErr) > 0 then
      Report := Trim(Report + LineBreak + StringJoin(LineBreak, Output.StdErr));
    if Output.Error then
      Report := Report + LineBreak + CustomMessage('OutputUnavailable');
    if ExitCode <> 0 then
      Report := Report + LineBreak + CustomMessage('ProcessExit') + ' ' + IntToStr(ExitCode);
    Result := (ExitCode = 0) and not Output.Error;
  except
    Report := GetExceptionMessage;
  end;
end;

function RunStaged(const Python, Arguments: String; var Report: String): Boolean;
begin
  Result := CaptureProcess(Python, PythonOptions + QuoteArgument(StageScript) +
    ProfileArguments('', '') + ' ' + Arguments, ExpandConstant('{tmp}'), Report);
end;

function SetupArguments(const Mode: String; IncludeMigration: Boolean): String;
var
  Prefix: String;
begin
  Prefix := SetupPrefix;
  Result := 'setup --from-installer {#RuntimeId} --prefix ' + QuoteArgument(Prefix) + ' --mode ' + Mode;
  if IsTestProfile then
    Result := Result + ' --bin-dir ' + QuoteArgument(Prefix + '\bin');

  if WizardSilent then begin
    if IsTestProfile or (Mode <> 'update') then
      Result := Result + ' --no-path-update';
    Exit;
  end;

  if ComponentsPage.Values[SkillsOption] then
    Result := Result + ' --skills';
  if ComponentsPage.Values[ExchangeOption] then
    Result := Result + ' --exchange';
  if ComponentsPage.Values[ProjectOption] then begin
    Result := Result + ' --project ' + QuoteArgument(Trim(ProjectSlug.Text)) +
      ' --root ' + QuoteArgument(Trim(ProjectRoot.Text));
    if CaptureProject.Checked then
      Result := Result + ' --capture';
  end;
  if ComponentsPage.Values[NativeOption] then
    Result := Result + ' --native'
  else if ComponentsPage.Values[DeliveryOption] then
    Result := Result + ' --delivery';
  if not IsTestProfile then begin
    if ComponentsPage.Values[AutostartOption] then
      Result := Result + ' --autostart';
    if ComponentsPage.Values[SyncthingOption] then
      Result := Result + ' --configure-syncthing';
    if ComponentsPage.Values[AdoptOption] then
      Result := Result + ' --adopt-launchers';
    if ComponentsPage.Values[PathOption] then
      Result := Result + ' --add-to-path'
    else
      Result := Result + ' --no-path-update';
  end
  else
    Result := Result + ' --no-path-update';
  if IncludeMigration then
    Result := Result + ' --migrate --source ' + QuoteArgument(SelectedSource);
end;

function IsRedirected(const Path: String): Boolean;
var
  Attributes: LongWord;
begin
  Attributes := GetWinFileAttributes(Path);
  Result := (Attributes <> InvalidFileAttributes) and ((Attributes and ReparsePointAttribute) <> 0);
end;

function DirectoryHasEntries(const Path: String): Boolean;
var
  Entry: TFindRec;
begin
  Result := False;
  if FindFirst(AddBackslash(Path) + '*', Entry) then
    try
      repeat
        Result := (Entry.Name <> '.') and (Entry.Name <> '..');
      until Result or not FindNext(Entry);
    finally
      FindClose(Entry);
    end;
end;

function OwnsRuntime(const Prefix: String): Boolean;
begin
  Result := FileExists(Prefix + '\unins000.exe') and
    (FileExists(Prefix + RuntimeOwner) or FileExists(Prefix + TestRuntimeOwner));
end;

function IsRuntimeOnly(const Prefix: String): Boolean;
begin
  Result := OwnsRuntime(Prefix) and not FileOrDirExists(Prefix + MarkerName) and
    not DirectoryHasEntries(Prefix + '\app') and not DirectoryHasEntries(Prefix + '\bin');
end;

function PrefixProblem: String;
var
  Prefix, Runtime: String;
begin
  Result := '';
  Prefix := SetupPrefix;
  Runtime := Prefix + '\runtime';
  if IsRedirected(Prefix) or IsRedirected(Runtime) or IsRedirected(Prefix + RuntimeFolder) or
    IsRedirected(Prefix + RemovalScript) then
    Result := CustomMessage('UnsafeRuntime')
  else if OwnsRuntime(Prefix) and (FileExists(Prefix + TestRuntimeOwner) <> IsTestProfile) then
    Result := CustomMessage('UnsafeRuntime')
  else if FileExists(Prefix) or (DirectoryHasEntries(Prefix) and
    not FileExists(Prefix + MarkerName) and not IsRuntimeOnly(Prefix)) then
    Result := CustomMessage('UnsafePrefix')
  else if FileExists(Runtime) or
    (DirectoryHasEntries(Runtime) and not OwnsRuntime(Prefix)) then
    Result := CustomMessage('UnsafeRuntime');
end;

function RuntimeFileNeedsCopy: Boolean;
var
  Target, Staged: String;
begin
  { The worker can hold an unversioned DLL open, including libffi used by
    ctypes. Match the preflight digest check even for unversioned files. }
  Result := True;
  Target := ExpandConstant(CurrentFilename);
  Staged := ExpandConstant('{tmp}\preview-runtime\') + ExtractFileName(Target);
  if FileExists(Target) and FileExists(Staged) and not IsRedirected(Target) then
    Result := GetSHA256OfFile(Target) <> GetSHA256OfFile(Staged);
end;

function RuntimeReplacementProblem: String;
var
  StagedRuntime, InstalledRuntime, Target: String;
  Entry: TFindRec;
  Handle: THandle;
begin
  Result := '';
  InstalledRuntime := SetupPrefix + RuntimeFolder + '\';
  if not DirExists(InstalledRuntime) then
    Exit;
  StagedRuntime := ExpandConstant('{tmp}\preview-runtime\');
  if FindFirst(StagedRuntime + '*', Entry) then
    try
      repeat
        if (Entry.Attributes and DirectoryAttribute) = 0 then begin
          Target := InstalledRuntime + Entry.Name;
          if IsRedirected(Target) then begin
            Result := CustomMessage('UnsafeRuntime') + LineBreak + Target;
            Exit;
          end;
          if FileExists(Target) and
            (GetSHA256OfFile(Target) <> GetSHA256OfFile(StagedRuntime + Entry.Name)) then begin
            Handle := OpenRuntimeFile(Target, WriteAndDeleteAccess, ShareReadWriteDelete,
              0, OpenExisting, 0, 0);
            if Handle = THandle(-1) then begin
              Result := CustomMessage('RuntimeBusy') + LineBreak +
                Target + LineBreak + SysErrorMessage(DLLGetLastError);
              Exit;
            end;
            CloseRuntimeFile(Handle);
          end;
        end;
      until not FindNext(Entry);
    finally
      FindClose(Entry);
    end;
end;

function PreflightSetup(const Arguments: String; var Report: String): Boolean;
begin
  Result := False;
  Report := PrefixProblem;
  if Report <> '' then
    Exit;
  if ((CodexOverride <> '') and not IsAbsoluteFolder(CodexOverride)) or
    ((SharedOverride <> '') and not IsAbsoluteFolder(SharedOverride)) then begin
    Report := CustomMessage('AbsoluteFolder');
    Exit;
  end;
  try
    StagePayload;
    Report := RuntimeReplacementProblem;
    if Report <> '' then
      Exit;
    Result := RunStaged(PreviewPython, Arguments, Report);
  except
    Report := GetExceptionMessage;
  end;
end;

procedure LogReport(const Title, Report: String);
begin
  Log(Title + LineBreak + Report);
end;

procedure ShowFailure(const MessageText, Report: String; Quiet: Boolean);
begin
  LogReport(MessageText, Report);
  if not Quiet then
    MsgBox(MessageText + LineBreak + LineBreak + Copy(Report, 1, 1800) + LineBreak +
      LineBreak + CustomMessage('ErrorDetail'), mbError, MB_OK);
end;

function AddLabel(Page: TWizardPage; const Caption: String; Top: Integer): TNewStaticText;
begin
  Result := TNewStaticText.Create(Page);
  Result.Parent := Page.Surface;
  Result.Left := 0;
  Result.Top := Top;
  Result.AutoSize := False;
  Result.Width := Page.SurfaceWidth;
  Result.Caption := Caption;
  Result.ShowAccelChar := False;
end;

function AddEdit(Page: TWizardPage; Top: Integer): TNewEdit;
begin
  Result := TNewEdit.Create(Page);
  Result.Parent := Page.Surface;
  Result.Left := 0;
  Result.Top := Top;
  Result.Width := Page.SurfaceWidth;
  Result.Anchors := [akLeft, akTop, akRight];
end;

function AddFolderEdit(Page: TWizardPage; Top: Integer; OnBrowse: TNotifyEvent): TNewEdit;
var
  Button: TNewButton;
begin
  Result := AddEdit(Page, Top);
  Button := TNewButton.Create(Page);
  Button.Parent := Page.Surface;
  Button.Caption := SetupMessage(msgButtonBrowse);
  Button.Width := ScaleX(95);
  Button.Height := ScaleY(23);
  Button.Top := Result.Top - ScaleY(1);
  Button.Left := Page.SurfaceWidth - Button.Width;
  Button.Anchors := [akTop, akRight];
  Button.OnClick := OnBrowse;
  Result.Width := Button.Left - ScaleX(8);
end;

function AddCheck(Page: TWizardPage; const Caption: String; Top: Integer): TNewCheckBox;
begin
  Result := TNewCheckBox.Create(Page);
  Result.Parent := Page.Surface;
  Result.Left := 0;
  Result.Top := Top;
  Result.Width := Page.SurfaceWidth;
  Result.Height := ScaleY(20);
  Result.Caption := Caption;
end;

function AddReport(Page: TWizardPage; BottomSpace: Integer): TNewMemo;
begin
  Result := TNewMemo.Create(Page);
  Result.Parent := Page.Surface;
  Result.Left := 0;
  Result.Top := 0;
  Result.Width := Page.SurfaceWidth;
  Result.Height := Page.SurfaceHeight - BottomSpace;
  Result.Anchors := [akLeft, akTop, akRight, akBottom];
  Result.ReadOnly := True;
  Result.ScrollBars := ssVertical;
  Result.WantReturns := False;
end;

procedure BrowseProjectClick(Sender: TObject);
var
  Folder: String;
begin
  Folder := ProjectRoot.Text;
  if BrowseForFolder(CustomMessage('ProjectRoot'), Folder, False) then
    ProjectRoot.Text := Folder;
end;

procedure BrowseSharedClick(Sender: TObject);
var
  Folder: String;
begin
  Folder := SharedPath.Text;
  if BrowseForFolder(CustomMessage('SharedField'), Folder, True) then
    SharedPath.Text := Folder;
end;

procedure InspectMigrationClick(Sender: TObject);
begin
  MigrationSource.Enabled := InspectMigration.Checked;
  MigrationApproved := False;
end;

function InitializeSetup: Boolean;
begin
  Result := not IsTestProfile or ((Trim(ExpandConstant('{param:DIR|}')) <> '') and
    (CodexOverride <> '') and (Trim(ExpandConstant('{param:SHAREDDIR|}')) <> ''));
  if Result then
    SetBackendLanguage
  else
    Log(CustomMessage('MissingTestPaths'));
end;

procedure InitializeWizard;
var
  Intro: TNewStaticText;
begin
  ModePage := CreateInputOptionPage(wpSelectDir, CustomMessage('ModeTitle'),
    CustomMessage('ModeDescription'), CustomMessage('ModeHelp'), True, False);
  ModePage.Add(CustomMessage('ModeConnect'));
  ModePage.Add(CustomMessage('ModeCreate'));
  ModePage.Add(CustomMessage('ModeUpdate'));
  ModePage.Add(CustomMessage('ModeRepair'));

  SharedPage := CreateCustomPage(ModePage.ID, CustomMessage('SharedTitle'),
    CustomMessage('SharedDescription'));
  Intro := AddLabel(SharedPage, CustomMessage('SharedHelp'), 0);
  Intro.WordWrap := True;
  Intro.Height := ScaleY(54);
  AddLabel(SharedPage, CustomMessage('SharedField'), ScaleY(65));
  SharedPath := AddFolderEdit(SharedPage, ScaleY(84), @BrowseSharedClick);
  SharedPath.Text := Trim(ExpandConstant('{param:SHAREDDIR|}'));

  DiagnosticsPage := CreateCustomPage(SharedPage.ID, CustomMessage('DiagnosticsTitle'),
    CustomMessage('DiagnosticsDescription'));
  DiagnosticsMemo := AddReport(DiagnosticsPage, 0);

  ComponentsPage := CreateInputOptionPage(DiagnosticsPage.ID, CustomMessage('ComponentsTitle'),
    CustomMessage('ComponentsDescription'), CustomMessage('ComponentsHelp'), False, False);
  ComponentsPage.Add(CustomMessage('ComponentSkills'));
  ComponentsPage.Add(CustomMessage('ComponentExchange'));
  ComponentsPage.Add(CustomMessage('ComponentProject'));
  ComponentsPage.Add(CustomMessage('ComponentDelivery'));
  ComponentsPage.Add(CustomMessage('ComponentNative'));
  if not IsTestProfile then begin
    ComponentsPage.Add(CustomMessage('ComponentAutostart'));
    ComponentsPage.Add(CustomMessage('ComponentSyncthing'));
    ComponentsPage.Add(CustomMessage('ComponentAdopt'));
    ComponentsPage.Add(CustomMessage('ComponentPath'));
  end;

  ProjectPage := CreateCustomPage(ComponentsPage.ID, CustomMessage('ProjectTitle'),
    CustomMessage('ProjectDescription'));
  AddLabel(ProjectPage, CustomMessage('ProjectSlug'), 0);
  ProjectSlug := AddEdit(ProjectPage, ScaleY(19));
  ProjectSlug.MaxLength := 64;
  AddLabel(ProjectPage, CustomMessage('ProjectRoot'), ScaleY(58));
  ProjectRoot := AddFolderEdit(ProjectPage, ScaleY(77), @BrowseProjectClick);
  CaptureProject := AddCheck(ProjectPage, CustomMessage('ProjectCapture'), ScaleY(113));
  Intro := AddLabel(ProjectPage, CustomMessage('CaptureHelp'), ScaleY(145));
  Intro.WordWrap := True;
  Intro.Height := ScaleY(68);

  MigrationPage := CreateCustomPage(ProjectPage.ID, CustomMessage('MigrationTitle'),
    CustomMessage('MigrationDescription'));
  Intro := AddLabel(MigrationPage, CustomMessage('MigrationIntro'), 0);
  Intro.WordWrap := True;
  Intro.Height := ScaleY(56);
  InspectMigration := AddCheck(MigrationPage, CustomMessage('MigrationInspect'), ScaleY(69));
  InspectMigration.OnClick := @InspectMigrationClick;
  AddLabel(MigrationPage, CustomMessage('MigrationSource'), ScaleY(105));
  MigrationSource := AddEdit(MigrationPage, ScaleY(124));
  MigrationSource.Text := 'active';
  MigrationSource.Enabled := False;

  MigrationReviewPage := CreateCustomPage(MigrationPage.ID, CustomMessage('MigrationReviewTitle'),
    CustomMessage('MigrationReviewDescription'));
  MigrationMemo := AddReport(MigrationReviewPage, ScaleY(33));
  ApproveMigration := AddCheck(MigrationReviewPage, CustomMessage('MigrationApprove'),
    MigrationReviewPage.SurfaceHeight - ScaleY(23));
  ApproveMigration.Anchors := [akLeft, akRight, akBottom];

  PreviewPage := CreateCustomPage(MigrationReviewPage.ID, CustomMessage('PreviewTitle'),
    CustomMessage('PreviewDescription'));
  PreviewMemo := AddReport(PreviewPage, 0);

  FinishedMemo := TNewMemo.Create(WizardForm);
  FinishedMemo.Parent := WizardForm.FinishedLabel.Parent;
  FinishedMemo.Left := WizardForm.FinishedLabel.Left;
  FinishedMemo.Top := WizardForm.FinishedLabel.Top + ScaleY(44);
  FinishedMemo.Width := WizardForm.FinishedLabel.Width;
  FinishedMemo.Height := FinishedMemo.Parent.ClientHeight - FinishedMemo.Top - ScaleY(10);
  FinishedMemo.Anchors := [akLeft, akTop, akRight, akBottom];
  FinishedMemo.ScrollBars := ssVertical;
  FinishedMemo.ReadOnly := True;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if WizardSilent then
    Result := (PageID = ModePage.ID) or (PageID = SharedPage.ID) or
      (PageID = DiagnosticsPage.ID) or (PageID = ComponentsPage.ID) or
      (PageID = ProjectPage.ID) or (PageID = MigrationPage.ID) or
      (PageID = MigrationReviewPage.ID) or (PageID = PreviewPage.ID)
  else if PageID = ProjectPage.ID then
    Result := not ComponentsPage.Values[ProjectOption]
  else if PageID = SharedPage.ID then
    Result := IsTestProfile
  else if PageID = MigrationReviewPage.ID then
    Result := not InspectMigration.Checked;
end;

function PortableSlug(const Slug: String): Boolean;
var
  Index: Integer;
  Character: Char;
  PreviousHyphen: Boolean;
begin
  Result := False;
  if (Length(Slug) = 0) or (Length(Slug) > 64) then
    Exit;
  PreviousHyphen := True;
  for Index := 1 to Length(Slug) do begin
    Character := Slug[Index];
    if Character = '-' then begin
      if PreviousHyphen then
        Exit;
      PreviousHyphen := True;
    end
    else if ((Character >= 'a') and (Character <= 'z')) or
      ((Character >= '0') and (Character <= '9')) then
      PreviousHyphen := False
    else
      Exit;
  end;
  Result := not PreviousHyphen;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Problem: String;
begin
  Result := True;
  Problem := '';
  if CurPageID = wpSelectDir then
    Problem := PrefixProblem
  else if (CurPageID = SharedPage.ID) and (SharedOverride <> '') and
    not IsAbsoluteFolder(SharedOverride) then
    Problem := CustomMessage('AbsoluteFolder')
  else if CurPageID = ProjectPage.ID then begin
    if not PortableSlug(Trim(ProjectSlug.Text)) then
      Problem := CustomMessage('InvalidSlug')
    else if not IsAbsoluteFolder(Trim(ProjectRoot.Text)) or not DirExists(Trim(ProjectRoot.Text)) then
      Problem := CustomMessage('InvalidProjectRoot');
  end
  else if CurPageID = MigrationReviewPage.ID then
    MigrationApproved := ApproveMigration.Enabled and ApproveMigration.Checked
  else if (CurPageID = PreviewPage.ID) and not PreviewSucceeded then
    Problem := CustomMessage('PreviewFailed');
  if Problem <> '' then begin
    Log(Problem);
    if not WizardSilent then
      MsgBox(Problem, mbError, MB_OK);
    Result := False;
  end;
end;

procedure DisplayDiagnostics;
var
  Marker, Version, CodexPath, Shared, Report, ProbeOutput: String;
  Fields: TStringList;
  Success: Boolean;
begin
  DiagnosticsMemo.Text := CustomMessage('DiagnosticsPending');
  WizardForm.Update;
  Marker := SetupPrefix + MarkerName;
  Version := '—';
  try
    StagePayload;
    if FileExists(Marker) then begin
      if IsRedirected(Marker) then
        RaiseException(CustomMessage('UnsafeRuntime'));
      if not CaptureProcess(PreviewPython, PythonOptions + '-c ' + QuoteArgument(ProfileProbe) +
        ' ' + QuoteArgument(Marker), ExpandConstant('{tmp}'), ProbeOutput) then
        RaiseException(ProbeOutput);
      Fields := TStringList.Create;
      try
        Fields.Text := ProbeOutput;
        if Fields.Count <> 3 then
          RaiseException(CustomMessage('DiagnosticsFailed'));
        Version := Fields[0];
        CodexPath := Fields[1];
        Shared := Fields[2];
      finally
        Fields.Free;
      end;
    end;
    Success := CaptureProcess(PreviewPython, PythonOptions + QuoteArgument(StageScript) +
      ProfileArguments(CodexPath, Shared) + ' doctor', ExpandConstant('{tmp}'), Report);
  except
    Report := GetExceptionMessage;
    Success := False;
  end;
  DiagnosticsMemo.Text := CustomMessage('ManagedVersion') + ' ' + Version + LineBreak + LineBreak + Report;
  if not IsTestProfile and not FileExists(Marker) and
    (FileExists(ExpandConstant('{%USERPROFILE}\.local\bin\codex-shared.cmd')) or
     FileExists(ExpandConstant('{%USERPROFILE}\.local\bin\codex-shared-onboard.cmd'))) then
    DiagnosticsMemo.Text := CustomMessage('LegacyHint') + LineBreak + LineBreak + DiagnosticsMemo.Text;
  if not Success then
    DiagnosticsMemo.Text := CustomMessage('DiagnosticsFailed') + LineBreak + LineBreak + DiagnosticsMemo.Text;
end;

procedure DisplayMigration;
var
  Report, Heading: String;
begin
  MigrationApproved := False;
  ApproveMigration.Checked := False;
  ApproveMigration.Enabled := False;
  MigrationMemo.Text := CustomMessage('MigrationPending');
  WizardForm.Update;
  ApproveMigration.Enabled := PreflightSetup(SetupArguments(SetupMode, True), Report);
  Heading := '';
  if not ApproveMigration.Enabled then
    Heading := CustomMessage('MigrationInvalid') + LineBreak + LineBreak;
  MigrationMemo.Text := Heading + Report;
end;

function PlanSummary: String;
var
  Index: Integer;
begin
  Result := 'Codex Shared {#AppVersion}' + LineBreak +
    ModePage.CheckListBox.ItemCaption[ModePage.SelectedValueIndex] + LineBreak +
    SetupPrefix + LineBreak;
  for Index := 0 to ComponentsPage.CheckListBox.Items.Count - 1 do
    if ComponentsPage.Values[Index] and
      not ((Index = DeliveryOption) and ComponentsPage.Values[NativeOption]) then
      Result := Result + LineBreak + '• ' + ComponentsPage.CheckListBox.ItemCaption[Index];
  if ComponentsPage.Values[ProjectOption] then begin
    Result := Result + LineBreak + Trim(ProjectSlug.Text) + '  ' + Trim(ProjectRoot.Text);
    if CaptureProject.Checked then
      Result := Result + LineBreak + '• ' + CustomMessage('ProjectCapture');
  end;
  if MigrationApproved then
    Result := Result + LineBreak + '• ' + CustomMessage('MigrationTitle') + '  ' + SelectedSource;
end;

procedure CurPageChanged(CurPageID: Integer);
var
  Report: String;
begin
  if WizardSilent then
    Exit;
  if CurPageID = ModePage.ID then begin
    if CompareText(SelectedPrefix, SetupPrefix) <> 0 then begin
      SelectedPrefix := SetupPrefix;
      if not IsTestProfile then
        ComponentsPage.Values[PathOption] := not FileExists(SelectedPrefix + MarkerName);
      if FileExists(SelectedPrefix + MarkerName) then
        ModePage.SelectedValueIndex := 2
      else
        ModePage.SelectedValueIndex := 0;
    end;
  end
  else if CurPageID = DiagnosticsPage.ID then
    DisplayDiagnostics
  else if CurPageID = MigrationReviewPage.ID then
    DisplayMigration
  else if CurPageID = PreviewPage.ID then begin
    PreviewMemo.Text := CustomMessage('PreviewPending');
    WizardForm.Update;
    PreviewSucceeded := PreflightSetup(SetupArguments(SetupMode, MigrationApproved), Report);
    if not PreviewSucceeded then
      Report := CustomMessage('PreviewFailed') + LineBreak + LineBreak + Report;
    if PreviewSucceeded then
      Report := PlanSummary + LineBreak + LineBreak + CustomMessage('PlanDetails') + LineBreak + Report;
    PreviewMemo.Text := Report;
  end
  else if CurPageID = wpFinished then begin
    if BackendFailed then begin
      WizardForm.FinishedHeadingLabel.Caption := CustomMessage('FailedHeading');
      WizardForm.FinishedLabel.Caption := CustomMessage('ApplyFailed');
      FinishedMemo.Text := SetupOutput;
      Exit;
    end;
    if DoctorSucceeded then
      WizardForm.FinishedLabel.Caption := CustomMessage('FinishSummary')
    else
      WizardForm.FinishedLabel.Caption := CustomMessage('DoctorFailed');
    FinishedMemo.Text := CustomMessage('ApplyLabel') + LineBreak + LineBreak + SetupOutput +
      LineBreak + LineBreak + CustomMessage('DiagnosticsLabel') + LineBreak + LineBreak + DoctorOutput;
    if not IsTestProfile and ComponentsPage.Values[PathOption] then
      FinishedMemo.Text := CustomMessage('FinishNext') + LineBreak + LineBreak + FinishedMemo.Text;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Report: String;
begin
  Result := '';
  FreshRuntime := not FileExists(SetupPrefix + MarkerName) and
    not OwnsRuntime(SetupPrefix);
  PreparedArguments := SetupArguments(SetupMode, MigrationApproved);
  if not PreflightSetup(PreparedArguments, Report) then
    Result := CustomMessage('PreviewFailed') + LineBreak + LineBreak + Copy(Report, 1, 1800);
  LogReport(CustomMessage('PreviewTitle'), Report);
end;

procedure RollBackFreshRuntime(const Prefix: String);
var
  ExitCode: Integer;
  Parameters: String;
begin
  if FreshRuntime and IsRuntimeOnly(Prefix) then begin
    Parameters := '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART';
    if IsTestProfile then
      Parameters := Parameters + ' /TESTPROFILE=1';
    if not Exec(Prefix + '\unins000.exe', Parameters,
      ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, ExitCode) or (ExitCode <> 0) then
      Log('Runtime rollback exit code ' + IntToStr(ExitCode));
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Prefix, Python: String;
begin
  if CurStep <> ssPostInstall then
    Exit;
  Prefix := SetupPrefix;
  Python := Prefix + RuntimePython;
  WizardForm.StatusLabel.Caption := CustomMessage('ApplyPending');
  WizardForm.Update;
  BackendFailed := not RunStaged(Python, PreparedArguments + ' --apply', SetupOutput);
  if BackendFailed then begin
    LogReport(CustomMessage('ApplyFailed'), SetupOutput);
    RollBackFreshRuntime(Prefix);
    Exit;
  end;
  LogReport(CustomMessage('ApplyLabel'), SetupOutput);
  DoctorSucceeded := CaptureProcess(Python, PythonOptions + QuoteArgument(Prefix + InstalledScript) +
    ProfileArguments('', '') + ' doctor', ExpandConstant('{tmp}'), DoctorOutput);
  LogReport(CustomMessage('DiagnosticsLabel'), DoctorOutput);
end;

function GetCustomSetupExitCode: Integer;
begin
  Result := 0;
  if BackendFailed then
    Result := 4;
end;

function InitializeUninstall: Boolean;
var
  Prefix, Script, Problem: String;
begin
  Prefix := ExpandConstant('{app}');
  Script := Prefix + RemovalScript;
  Problem := '';
  if IsTestProfile and not FileExists(Prefix + TestRuntimeOwner) then
    Problem := CustomMessage('RemovalTestOnly')
  else if IsRedirected(Prefix) or IsRedirected(Prefix + '\runtime') or IsRedirected(Prefix + RuntimeFolder) or
    IsRedirected(Prefix + RuntimePython) or IsRedirected(Script) then
    Problem := CustomMessage('UnsafeRuntime')
  else begin
    RuntimeOnlyUninstall := IsRuntimeOnly(Prefix);
    if not RuntimeOnlyUninstall then begin
      if not FileExists(Prefix + RuntimePython) or not FileExists(Script) then
        Problem := CustomMessage('RemovalMissing')
      else if CompareText(GetSHA256OfFile(Script), '{#BackendDigest}') <> 0 then
        Problem := CustomMessage('RemovalChanged');
    end;
  end;
  Result := Problem = '';
  if Result then
    SetBackendLanguage
  else
    ShowFailure(Problem, Prefix, UninstallSilent);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Prefix, Report: String;
begin
  if (CurUninstallStep <> usUninstall) or RuntimeOnlyUninstall then
    Exit;
  Prefix := ExpandConstant('{app}');
  if not CaptureProcess(Prefix + RuntimePython, PythonOptions + QuoteArgument(Prefix + RemovalScript) +
    ' uninstall --prefix ' + QuoteArgument(Prefix) + ' --from-installer --apply', ExpandConstant('{tmp}'), Report) then begin
    ShowFailure(CustomMessage('RemovalFailed'), Report, UninstallSilent);
    Abort;
  end;
  LogReport('Codex Shared uninstall', Report);
end;
