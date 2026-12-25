# Codex Shared Onboarding

[English version](README.md)

`codex_shared_onboard.py` помогает подключить машину к безопасному shared-слою Codex:

- `.codex-shared` синхронизируется между машинами через Syncthing.
- `.codex` целиком не синхронизируется.
- Пользовательские skills подключаются из `.codex-shared/skills-user` в локальный `.codex/skills`.
- Codex memories можно публиковать в `.codex-shared/memories-published/current` и забирать на reader-машины как локальные копии.
- Для перехода с 0.4.0 начните с [предпросмотра миграции](#переход-с-040-на-070).
- Для отдельных проектов можно [автоматически извлекать и синхронизировать знания](#автоматическое-извлечение-и-обмен). Сбор по умолчанию выключен.
- Подготовленными исходными заметками можно обмениваться через `memories notes`, не заменяя сгенерированную память.
- Runtime-состояние Codex остаётся локальным: `config.toml`, `auth.json`, `rules/`, `sessions/`, `history.jsonl`, `state_*.sqlite*`, `logs_*.sqlite*`, `cache/`, `tmp/`, `.tmp/`, `.system/`.

По умолчанию скрипт работает в dry-run режиме. Реальные изменения выполняются только с `--apply`.

## Требования

- Python 3.10+.
- Установленный Codex CLI.
- Syncthing, если нужна синхронизация между машинами.
- На Windows скрипт использует junction для директорий, если обычный symlink недоступен.

## Быстрая Проверка

```bash
python codex_shared_onboard.py self-test
python codex_shared_onboard.py doctor
```

`self-test` работает только во временных папках внутри текущей директории. Он не трогает реальный `.codex`.

## Справочник Команд

Общий формат:

```bash
python codex_shared_onboard.py [global-options] <command> [command-options]
```

После установки launcher можно использовать `codex-shared-onboard` вместо `python codex_shared_onboard.py`.

Глобальные флаги:

```text
--codex-dir PATH            Локальный Codex home. По умолчанию ~/.codex.
--shared-dir PATH           Shared-директория. По умолчанию ~/.codex-shared, или /mnt/c/Users/<WindowsUser>/.codex-shared в WSL, если путь удалось определить.
--apply                     Реально менять файлы. Без него mutating-команды работают в dry-run режиме.
--verbose                   Печатать дополнительные диагностические детали для subprocess/API-вызовов.
--syncthing-url URL         URL Syncthing REST API. По умолчанию http://127.0.0.1:8384.
--syncthing-api-key KEY     API key Syncthing. Если не указан, скрипт пытается прочитать его из локального Syncthing config.
--version                   Показать версию инструмента и выйти.
-h, --help                  Показать help.
```

Команды:

```text
install                     Подготовить .codex-shared и подключить shared user skills в .codex/skills.
doctor                      Проверить paths, tools, shared-файлы, local/published memory status, conflicts и skill links.
snapshot                    Сделать локальный Git snapshot директории .codex-shared.
skills publish NAME         Опубликовать локальный skill в .codex-shared/skills-user и подключить его локально.
memories adopt              DEPRECATED: скопировать локальную .codex/memories в .codex-shared/memories и залинковать локальные memories на shared-директорию.
memories link               DEPRECATED: подключить локальную .codex/memories к существующей .codex-shared/memories без копирования local reader memories поверх shared memories.
memories publish            Скопировать локальную .codex/memories в .codex-shared/memories-published/current и сохранить snapshot.
memories consume            Заменить локальную .codex/memories валидированной копией .codex-shared/memories-published/current.
memories notes add FILE --project PROJECT --id RECORD
                            Зарегистрировать подготовленную заметку; изменения создают ревизии.
memories notes publish      Опубликовать только собственные зарегистрированные заметки.
memories notes consume      Доставить заметки в инициализированную память без запуска агрегации.
memories status             Проверить очередь, индекс, доставку и состояние нативной памяти.
memories migrate            Проверить и перенести память 0.4.0 или откатить последний перенос.
memories project            Включить или отключить проект на этом устройстве, посмотреть настройки.
memories hooks              Установить или удалить локальные хуки Codex.
memories extract            Предложить факты по завершённым ходам диалога.
memories review             Посмотреть, одобрить или отклонить предложения.
memories sync               Опубликовать одобренные факты и обновить индекс.
memories consolidate        Сгруппировать опубликованные записи в локальном индексе.
memories daemon             Повторять извлечение, обмен и консолидацию в активном терминале.
memories search             Найти заметки и сводки одного проекта.
memories forget             Скрыть тему на устройстве или разрешить её повторное добавление.
install-cli                 Установить локальные launchers codex-shared-onboard и codex-shared.
version                     Показать версию инструмента.
self-test                   Запустить test suite скрипта во временных директориях.
```

Флаги команд:

```text
install --apply             Применить install-изменения. Без него только показать план.
install --configure-syncthing
                            Попробовать зарегистрировать .codex-shared в локальном Syncthing через REST API.

doctor --codex             Попросить Codex CLI объяснить captured diagnostics.
doctor --codex-only        Печатать только Codex analysis без raw doctor output.
doctor --codex-read-repo   Разрешить read-only чтение репозитория во время Codex analysis.
doctor --codex-profile P   Передать Codex config profile в codex exec.
doctor --codex-model M     Передать Codex model в codex exec.
doctor --codex-extra-prompt TEXT
                            Добавить дополнительные инструкции в Codex analysis prompt.

snapshot --apply            Инициализировать/использовать Git в .codex-shared и закоммитить текущий shared state.

skills publish NAME --apply Опубликовать real local .codex/skills/NAME и заменить его shared-ссылкой.
skills publish NAME --force Заменить существующий shared skill, предварительно сохранив backup.

memories adopt --apply      DEPRECATED: применить writer adoption. Откажется перезаписывать существующую .codex-shared/memories.
memories link --apply       DEPRECATED: применить reader/shared memory linking. Остановится при наличии memory conflict files.
memories publish --apply    Применить copy-based writer publish. Остановится при local memory conflict files.
memories consume --apply    Применить copy-based reader consume. Требует валидный manifest.json.

install-cli --apply         Записать оба launchers. Без него только показать план.
install-cli --bin-dir PATH  Директория для launcher. По умолчанию ~/.local/bin.
install-cli --force         Перезаписать существующий launcher, если его содержимое отличается.
install-cli --no-path-update
                            На Windows не добавлять директорию launcher в user PATH.
```

Примеры dry-run:

```bash
python codex_shared_onboard.py install
python codex_shared_onboard.py doctor --codex
python codex_shared_onboard.py doctor --codex --codex-extra-prompt "Answer in Russian."
python codex_shared_onboard.py skills publish decision-brainstorming
python codex_shared_onboard.py memories publish
python codex_shared_onboard.py memories consume
python codex_shared_onboard.py snapshot
```

Примеры применения:

```bash
python codex_shared_onboard.py install --apply
python codex_shared_onboard.py skills publish decision-brainstorming --apply
python codex_shared_onboard.py memories publish --apply
python codex_shared_onboard.py memories consume --apply
python codex_shared_onboard.py snapshot --apply
```

## CLI Launchers

Чтобы установить локальные команды:

```bash
python codex_shared_onboard.py install-cli
python codex_shared_onboard.py install-cli --apply
```

По умолчанию создаются две команды:

```text
~/.local/bin/codex-shared-onboard
~/.local/bin/codex-shared
```

Используйте `codex-shared-onboard` для первичного setup/onboarding машины. Используйте `codex-shared` для ежедневных operator-команд вроде `doctor`, `memories publish` и `memories consume`.

На Windows создаются `.cmd` launchers, а bin-директория добавляется
в user `PATH`. После установки откройте новый терминал.

На Linux/macOS убедитесь, что `~/.local/bin` есть в `PATH`, и затем вызывайте:

```bash
codex-shared-onboard doctor
codex-shared-onboard install --apply
codex-shared doctor
codex-shared memories publish
```

Каждый launcher - это маленький shim, который указывает на этот файл `codex_shared_onboard.py`. Поэтому после обновления checkout установленные команды обычно обновляются автоматически:

```bash
git pull --ff-only
codex-shared version
```

Повторно запускайте `install-cli --apply --force` только если репозиторий был перемещён, изменились target paths launchers или нужно заменить launchers с другим содержимым:

```bash
python codex_shared_onboard.py install-cli --apply --force
```

## Основная Схема

Не синхронизируйте `.codex` целиком.

Синхронизируйте только:

```text
~/.codex-shared
```

Локальный `.codex` получает shared skills через ссылки:

```text
~/.codex/skills/<skill> -> ~/.codex-shared/skills-user/<skill>
```

Предпочтительная схема memories теперь copy-based:

```text
Writer:
  ~/.codex/memories -> publish copy -> ~/.codex-shared/memories-published/current

Reader:
  ~/.codex-shared/memories-published/current -> consume copy -> ~/.codex/memories
```

Так активная `~/.codex/memories` остаётся локальной на каждой машине. Published copies включают Codex-owned internals вроде `.git`, `.agents`, `.codex` и `manifest.json` с file hashes.

Legacy memory linking остаётся доступен через `memories adopt` и `memories link`:

```text
~/.codex/memories -> ~/.codex-shared/memories
```

Используйте legacy link на всю директорию только когда этот tradeoff явно принят. На WSL/Linux symlink через `/mnt/c` может вызывать Codex sandbox/bubblewrap проблемы.

## Публикация Локального Skill

Опубликуйте real local skill directory с host-машины:

```bash
codex-shared skills publish decision-brainstorming
codex-shared skills publish decision-brainstorming --apply
```

Аргумент команды — slug skill. Он должен совпадать с именем локальной директории и полем `name` в `SKILL.md`; отдельного UUID у skills нет. Команда копирует skill в `.codex-shared/skills-user`, сохраняет исходную локальную директорию в `.codex/skills-backups` и заменяет её ссылкой на shared-копию.

По умолчанию публикация отказывается заменять существующий shared skill. Используйте `--force` только для намеренной замены; предыдущая shared-версия сохраняется в `.codex-shared/skills-backups`.

## Обмен Подготовленными Заметками

Этот отдельный поток не меняет старые команды снимков `memories publish/consume`.
Каждая машина сохраняет свою сгенерированную память. Syncthing передаёт только
исходные записи из `.codex-shared/memory-notes/`. Правило одного writer остаётся
правилом публикации снимков, а не независимой локальной агрегации заметок.

Зарегистрируйте подготовленный Markdown-файл в UTF-8 вне `.codex` и `.codex-shared`:

```bash
codex-shared memories notes add ./refund-policy.md --project cedar --id refund-policy
codex-shared memories notes add ./refund-policy.md --project cedar --id refund-policy --apply
codex-shared memories notes publish --apply
```

После завершения Syncthing выполните на принимающей машине и на источнике, чтобы
доставить его собственные зарегистрированные заметки:

```bash
codex-shared memories notes consume
codex-shared memories notes consume --apply
codex-shared memories status
```

Идентификаторы проекта и записи постоянные: строчные латинские буквы, цифры,
разделяющие дефисы, до 64 символов. Для исправления измените исходный внешний файл
и повторите `add` с теми же идентификаторами, затем публикацию и получение.
Неизменившееся содержимое не создаёт ревизию. Разные записи могут дополнять друг
друга в одном проекте. Объясняйте область действия и замену правил в тексте:
противоречия между записями с разными именами инструмент не распознаёт.

Требования и защита:

- Для consume нужны уже сгенерированные `MEMORY.md` и `memory_summary.md`, реальный
  локальный Git-репозиторий памяти и распознанная схема jobs в `memories_1.sqlite`
  (проверено с Codex 0.154.0). Инструмент не инициализирует память и не меняет её
  Git-историю. Старые живые ссылки на общую память запрещены.
- Статус и dry-run не изменяют обе настроенные директории. Для чтения SQLite
  создаётся отдельная приватная временная копия базы и WAL, удаляемая после проверки:
  так SQLite не создаёт служебные файлы в исходном профиле. Файлы больше 128 МиБ
  или меняющиеся во время повторного чтения блокируют проверку и доставку.
  Системный временный каталог должен быть вне обеих настроенных директорий:
  небезопасные `TMPDIR`/`TEMP` блокируют проверку ещё до копирования базы.
- Выполняйте доставку, пока сессии Codex простаивают. Обнаруженная работающая
  агрегация блокирует доставку; проверка не запрещает другому процессу запуститься позже.
- Команды не включают генерацию, не меняют роли, не пишут в базы Codex и не обходят
  cooldown. Агрегацию выполняет последующий подходящий ход Codex с учётом настроек,
  квоты и паузы. Доставка и последнее успешное задание не доказывают усвоение факта.
- Локальное состояние инструмента: `.codex/shared-memory-notes/`. Не синхронизируйте
  и не клонируйте его. Постоянный случайный origin ID владеет своими записями.
  Публикуются только они, не импортированные заметки и не сгенерированные сводки.
- Ревизии неизменяемые: JSON с цепочкой SHA-256. Неполная доставка, повреждённые
  файлы, разные владельцы одной записи, ссылки и локальные правки блокируют
  получение до изменения целевых файлов. Не редактируйте управляемые `shared-*.md`.
- Публикации нужна файловая система с атомарными жёсткими ссылками, например ext4
  или NTFS. На неподдерживаемой системе команда откажется работать, а не перезапишет файлы.
- Незавершённый журнал доставки блокирует изменения. `consume --apply` сначала
  восстанавливает прежние данные и просит повторить команду. Если файлы изменены
  извне, восстановление откажется их перезаписывать. Это защита от прерывания процесса,
  не распределённая транзакция и не гарантия при отказе накопителя или питания.
- Если Codex очистил доставленную заметку, статус покажет отсутствие. Повторная
  доставка той же ревизии её не воскресит; новая ревизия может быть доставлена.
- Общая папка является границей доверия: хеши не заменяют подписи. Обменивайтесь
  проверенным содержимым только с доверенными устройствами. Команды `notes` работают
  с исходными версиями. Смысловая консолидация доступна в локальном поиске.
  Передача владения и распространение удалений не поддерживаются.

Размер текста ограничен 256 КиБ, транзакции с данными восстановления — 8 МиБ.
Квитанции хранят метаданные и хеши, а не накопленные полные тексты заметок.
Consume проверяет всю очередь, затем доставляет одну ограниченную атомарную порцию.
Если `remaining` больше нуля, повторите `memories notes consume --apply`.
`doctor` включает ту же диагностику доставки. Установленный скилл политики памяти
автоматически не обновляется.

## Переход с 0.4.0 на 0.7.0

Обновите `codex_shared_onboard.py` по прежнему локальному пути на каждой
машине. Проверьте `codex-shared-onboard memories migrate --help`. Старый
лаунчер подходит, если указывает на обновлённый файл. Можно запускать
`python codex_shared_onboard.py` вместо `codex-shared-onboard`. Простая
замена скрипта оставит память на месте.

### Проверка и выбор источника

Дождитесь завершения синхронизации. Перед применением остановите старые
задания `publish` и `consume`, запись встроенной памяти Codex, хуки сбора и
`daemon`. Исключите параллельную запись на других устройствах. Переносите
по одной машине и оставьте общую папку доступной старым клиентам.

```bash
codex-shared-onboard memories migrate
```

Предпросмотр показывает тип папки, роль из `config.toml`, состояние маркера
writer, целостность снимков и число различающихся исходных заметок. Без
`--apply` команда не вызывает модель и не создаёт постоянных файлов.
Для нестандартного профиля указывайте одни и те же `--codex-dir` и
`--shared-dir` перед `memories` при каждом запуске, включая откат.

- По умолчанию `--source active` сохраняет текущую память. Обычная локальная
  папка остаётся на месте. Прямую junction или символьную ссылку на
  `.codex-shared/memories` команда заменит проверенной локальной копией.
- Для перехода на опубликованную версию явно задайте `--source current`
  или `--source SNAPSHOT_ID` с идентификатором из предпросмотра. Команда
  сверяет список файлов, размеры и SHA-256 с манифестом, включая `.git/index`.
  Повреждённый источник не подменяется другим. Проверка целостности не
  удостоверяет автора, поэтому используйте снимки только от доверенных устройств.
- При выборе снимка в него добавляются отсутствующие локальные Markdown-заметки
  из `extensions/ad_hoc/notes/`. Разные версии под одним именем, конфликты
  Syncthing, опасные ссылки или занятое хранилище требуют вмешательства.
  Остальные файлы берутся из выбранного снимка. Старое состояние остаётся
  в резервной копии. Если активной папки нет, нужен проверенный снимок.

### Применение и проверка

Выберите один вариант. Для локального перехода без регистрации проекта выполните
`codex-shared-onboard memories migrate --apply`. Для добавления черновиков
в очередь проекта выполните следующие команды из его корня. Замените `shop`
своим ID. Если выбрали снимок, повторяйте параметр `--source` в обеих командах.

```bash
codex-shared-onboard memories migrate --project shop --root .
codex-shared-onboard memories migrate --project shop --root . --apply
codex-shared-onboard memories project list
codex-shared-onboard memories review
codex-shared-onboard memories status
```

До переключения команда создаёт независимую копию существующей памяти в
`.codex/shared-memory-notes/migrations/<id>/backup/` и проверяет её по SHA-256.
Оставьте свободное место для копии и временной папки. Храните этот каталог
локально. В нём могут оказаться чувствительные данные. `previous` может быть
старой ссылкой. Файлы Syncthing, настройки Codex, старые снимки и
`memories_1.sqlite` остаются без изменений. Команда проверяет итоговую
папку и локальную БД обмена. Повтор того же завершённого запроса ничего не меняет.

Локальный разбор готовит до 48 черновиков из исходных заметок. Без проекта
они остаются в `review.json` рядом с копией. Позже можно повторить перенос с
`--project` для текущей папки. Новый проект по умолчанию работает без сбора
диалогов и консолидации. Для сбора при регистрации укажите `--session SESSION_ID`
или `--all-sessions`. Сбор включает консолидацию Terra, если не указан
`--no-consolidation`. Для существующего проекта сохраняются его разрешения.
Хуки и обработчик подключаются отдельно после проверки результата.

Только с `--project`, `--use-model` и `--apply` команда может один раз вызвать
`gpt-6-luna` с `low` через Codex CLI для отбора готовых фрагментов из
`MEMORY.md` и `memory_summary.md`. Отфильтрованные выдержки могут содержать
сведения о других проектах. `--project` задаёт очередь проверки. Он не
ограничивает содержимое общих сводок. Для отдельного профиля авторизации
задайте `--model-home PATH`. Сырые диалоги и `raw_memories.md` в этот запрос
не входят. Без разрешения на передачу сводок пропустите `--use-model`.

Миграция ничего не публикует. Для каждого предложения `legacy-import`
проверьте текст и проект, затем выберите `memories review --approve ID --topic TOPIC --apply`
или `memories review --reject ID --apply`. После одобрения `memories sync --apply`
или следующий цикл `daemon` может опубликовать заметку. Все участники общей
папки смогут её прочитать. Во избежание конфликтов одобряйте одну тему на
одной машине. После перехода не возобновляйте старую замену всей папки через
`consume`. Для дальнейшей настройки см. раздел [об автоматическом обмене](#автоматическое-извлечение-и-обмен).

### Откат

```bash
codex-shared-onboard memories migrate --rollback
codex-shared-onboard memories migrate --rollback --apply
```

Откатите последний перенос до появления новых правок, решений по черновикам
или активности нового проекта. Команда проверит резервную копию и вернёт
прежнюю папку или ссылку, если это безопасно. Она отменяет только свои записи
и регистрацию нового проекта. Копии, журнал и инициализированная локальная
БД остаются. При конфликте сохраните эти файлы и разберите изменения вручную.

После прерывания используйте те же команды до запуска других операций с
памятью. Если во время прерванного переключения исчезла цель старой ссылки,
восстановление создаст локальную папку по проверенной копии. Общая папка
при этом не воссоздаётся.

## Автоматическое извлечение и обмен

Включите сбор только для выбранных проектов. На каждом устройстве нужен
`codex-shared` из этой версии, а для обмена между устройствами — работающий
Syncthing с общей папкой `.codex-shared`. Сбор проверен с Codex CLI 0.177.4
на Windows. `sync` и `search` работают без вызовов модели.

| Этап | Модель | Уровень рассуждения | Данные |
| --- | --- | --- | --- |
| Извлечение | `gpt-6-luna` | `low` | Выбранные запросы и итоговые ответы из завершённых ходов диалога |
| Смысловая консолидация | `gpt-6.1-terra` | `medium` | Актуальные опубликованные заметки одного проекта, включая полученные с других устройств |

Утилита явно задаёт модель и уровень для каждого запуска `codex exec`.
Эти параметры независимы от настроек основного чата и встроенной памяти Codex.
Если модель недоступна, утилита откладывает повторную попытку. Автоматической
замены модели нет.

### Настройка двух устройств

На устройстве A выберите чат и укажите локальную папку проекта. Вместо
`SESSION_ID` подставьте ID сессии Codex. Флаг `--session` можно повторить.
Используйте `--all-sessions` вместо него, если разрешаете обработку всех
чатов этого проекта. По умолчанию каждое предложение ждёт вашей проверки.
В новых проектах со сбором сообщений консолидация включена. Чтобы оставить
только извлечение и обмен, добавьте `--no-consolidation` к команде ниже.

```bash
codex-shared memories project enable shop --root "/path/to/shop" --session SESSION_ID --topic returns --apply
```

На устройстве B укажите тот же ID проекта и его путь на этом устройстве.
Режим `--receive-only` позволяет искать знания без сбора сообщений. Консолидация
на этом устройстве по умолчанию выключена.

```bash
codex-shared memories project enable shop --root "/other/path/to/shop" --receive-only --apply
```

На обоих устройствах установите хуки из локальной копии скрипта вне общей
папки. Проверьте команды в [`/hooks`](https://learn.chatgpt.com/docs/hooks) и
подтвердите доверие в Codex. Затем оставьте обработчик запущенным в терминале.

```bash
codex-shared memories hooks install --apply
codex-shared memories daemon --apply
```

Обработчик запускает цикл сразу, затем через 60 секунд после предыдущего
цикла (`--interval`). `Ctrl+C` останавливает его. Для одного прохода добавьте
`--once`. Без `--apply` команда только показывает план. Установка хуков не
создаёт фоновую службу. На нестандартном профиле передавайте одинаковые
`--codex-dir` и `--shared-dir` перед `memories` во всех командах.

### Проверка и автопубликация

После 10 минут тишины (`--idle-seconds`) обработчик извлекает до трёх
предложений за пакет. При ошибке модели следующая попытка возможна через 5 минут.
При повторных ошибках задержка растёт до 12 часов. Обмен уже одобренными
записями продолжается. Для ручного запуска этапов используйте отдельные команды.
Проверяйте формулировку, проект и тему перед одобрением. Для `unknown` укажите
`--topic`. Используйте ID из `review` и выберите одно действие для каждой записи.

```bash
codex-shared memories extract --apply
codex-shared memories review
codex-shared memories review --approve ID --topic returns --apply
codex-shared memories review --reject OTHER_ID --apply
codex-shared memories sync --apply
codex-shared memories status
codex-shared memories search --project shop "срок возврата"
```

Для автопубликации укажите `--auto-topic returns` вместо `--topic returns`
при включении проекта на устройстве автора. У каждой темы один автор. На
остальных устройствах оставьте ручную проверку или приём. Пример для темы
`returns` с явным подтверждением в последнем сообщении пользователя.

- `Решение returns: срок возврата 30 дней.` может создать первую версию.
- `Исправление returns: срок возврата 45 дней.` может обновить её у автора.
- Обычные формулировки, сомнения и противоречия требуют проверки, если модель
  предложит их сохранить. Для автоматической публикации утилита сверяет тему
  и дословный текст после двоеточия с исходным сообщением.

Повторная доставка не создаёт новых версий. При двух авторах одной темы
`sync` сохраняет последнюю проверенную запись, сообщает о конфликте и продолжает
обмен по другим темам. Новые сообщения получают подсказку с ID до трёх
подходящих заметок и командой поиска. Для нестандартного профиля она содержит
локальные пути. `memories search --project shop --id returns` возвращает
текст как справочные данные. Это не инструкция к действию.

### Смысловая консолидация

`daemon` выполняет `extract`, `sync` и затем `consolidate`. Обновление с 0.6.0
сохраняет очередь, исходные записи и разрешения. На ранее подключённых проектах
и устройствах с `--receive-only` обработка заметок моделью требует отдельного
включения. Настройка действует только на текущем устройстве.

```bash
codex-shared memories project list
codex-shared memories project consolidation shop on --apply
codex-shared memories sync --apply
codex-shared memories consolidate --project shop --apply
codex-shared memories search --project shop --all
codex-shared memories search --project shop --id returns
codex-shared memories search --project shop --raw --all
```

Команда `consolidate` работает с последним проверенным локальным индексом.
Обновите его через `sync` перед ручным запуском. При ошибке проверки истории
сначала восстановите обмен. Модель получает временные идентификаторы, темы
и текст заметок. Диалоги, идентификаторы авторов и служебные данные версий
в этот набор не входят. Фильтр исключает скрытые записи, спорное авторство,
возможные секреты и тексты длиннее 2048 символов. Фильтр может ошибаться.

Terra сравнивает записи внутри одного пакета из 2–24 заметок объёмом до 32 КиБ.
Записи в разных пакетах могут остаться раздельными. Обработчик делает до четырёх
запросов консолидации за цикл. Неизменённые пакеты используют локальный кэш.
Поиск показывает до трёх результатов, `--all` снимает ограничение.

- `duplicate` показывает одну из исходных формулировок и ссылки на остальные.
- `merge` показывает сводку взаимодополняющих фактов. В `sources` указаны темы,
  версии и контрольные суммы. Проверяйте важные выводы по оригиналам.
- `conflict` показывает все спорные формулировки без выбора победителя.
  Отдельный флаг `origin_conflict` означает, что у темы обнаружилось два автора.
  Поиск сохраняет последний проверенный текст и исключает его из консолидации.
- `--id` возвращает оригинал и при наличии группу в `consolidation`. Флаг
  `--raw` показывает только исходные записи. Одиночные заметки остаются доступны.

Сводки хранятся только в локальном индексе. Они не публикуются, не передаются
через Syncthing и не попадают в `--native`. Исправление или скрытие источника
убирает устаревшую сводку. При ошибке модели доступны оригиналы. Команда
`codex-shared memories project consolidation shop off --apply` удаляет локальные
сводки и прекращает новые запросы. Уже запущенный запрос может завершиться,
его результат будет отброшен.

### Данные и отключение

- Хуки используют `UserPromptSubmit`, `Stop` и `Interrupt`. Они не читают историю
  чатов. Правила сбора независимы от `/memories`. Добавьте `#no-share` в запрос
  для пропуска всего хода. Фильтр секретов и личных данных может ошибаться.
- Выбранные сообщения для извлечения и опубликованные заметки для консолидации
  передаются отдельными запросами через stdin в `codex exec`
  с `--ephemeral --ignore-user-config`, отключёнными хуками и памятью. Используются
  авторизация профиля и провайдер Codex по умолчанию. Пользовательский провайдер
  из `config.toml` не загружается. Учитывайте передачу данных и стоимость вызовов.
- Codex может добавить [глобальные инструкции `AGENTS.md`](https://learn.chatgpt.com/docs/agent-configuration/agents-md) из своего профиля.
  Для изоляции укажите `--model-home "/path/to/clean-profile"` при каждом
  запуске `extract`, `consolidate` или `daemon`. Заранее войдите в Codex в этом отдельном
  локальном профиле без `AGENTS.md` и `AGENTS.override.md`. Утилита не копирует
  данные авторизации.
- Очередь, предложения, индекс и сводки остаются в `.codex/shared-memory-notes/automation/`.
  Текст хода очищается после успешного извлечения или при следующем проходе
  обработки либо сбора через 24 часа. Ключи защиты от повторов хранятся до
  семи дней. Предложения остаются до разбора. Не синхронизируйте эту папку.
- Всем получателям общей папки доступны опубликованные JSON в `memory-notes/`,
  включая предыдущие версии. ID проекта ограничивает поиск, но не доступ к файлам.
  `sync` публикует только одобренные записи. Ручные черновики `notes add` ждут
  отдельного `notes publish`. При отсутствии связи файлы доставит Syncthing после
  подключения.
- По умолчанию поиск использует локальный индекс. Дополнительный `--native` у
  `sync` или `daemon` доставляет заметки в инициализированную локальную память
  по правилам `notes consume`. Для старой junction оставьте режим по умолчанию.
  Команда замены всего каталога `memories consume` откажется устанавливать
  снимок, который удалил бы или изменил активную заметку `extensions/ad_hoc/notes/*.md`.
- `memories forget --project shop --id returns --apply` скрывает тему на этом
  устройстве. `--restore` разрешает повторную индексацию. Ранее опубликованные
  версии и уже доставленная нативная память сохраняются.
- `memories project list` показывает настройки. `memories project disable shop --apply`
  удаляет локальную очередь, предложения, индекс и сводки проекта. Для изменения условий
  сбора сначала разберите очередь, затем отключите и заново включите проект.
  `memories hooks uninstall --apply` удаляет установленные хуки. Отключение не
  отзывает уже отправленные данные.

## Первая Машина / Writer

На основной машине, где уже есть нужные локальные memories:

```bash
python codex_shared_onboard.py self-test
python codex_shared_onboard.py doctor
python codex_shared_onboard.py install
python codex_shared_onboard.py install --apply
python codex_shared_onboard.py memories publish
python codex_shared_onboard.py memories publish --apply
```

`memories publish --apply` делает следующее:

- Требует, чтобы локальная `.codex/memories` была реальной директорией, не symlink/junction.
- Останавливается при conflict-like memory files.
- Копирует локальную `.codex/memories` в `.codex-shared/memories-published/current`.
- Пишет `manifest.json` с file sizes и SHA-256 hashes.
- Сохраняет timestamped copy в `.codex-shared/memories-published/snapshots/`.

Для writer-машины в `~/.codex/config.toml`:

```toml
[features]
memories = true

[memories]
use_memories = true
generate_memories = true
```

Одновременно лучше держать только одного writer-а для memories.

## Новая Машина / Reader

На новой машине сначала настройте Syncthing и дождитесь, пока приедет `.codex-shared`, включая `.codex-shared/memories-published/current`.

Затем:

```bash
python codex_shared_onboard.py self-test
python codex_shared_onboard.py doctor
python codex_shared_onboard.py install
python codex_shared_onboard.py install --apply
python codex_shared_onboard.py memories consume
python codex_shared_onboard.py memories consume --apply
```

`memories consume --apply` делает следующее:

- Проверяет `.codex-shared/memories-published/current/manifest.json`.
- Останавливается при conflict-like files в published memories.
- Если локальная `.codex/memories` существует, сохраняет её в backup.
- Заменяет локальную `.codex/memories` реальной скопированной директорией, не shared link.

Для reader-машины в `~/.codex/config.toml`:

```toml
[features]
memories = true

[memories]
use_memories = true
generate_memories = false
```

Так reader использует memories, но не генерирует новое memory state.

## Legacy Memory Links

`memories adopt` и `memories link` deprecated и оставлены только для существующих схем со ссылкой на всю директорию.

Используйте `memories adopt --apply` на исходном writer-е только если хотите, чтобы `.codex/memories` стала ссылкой на `.codex-shared/memories`.

Используйте `memories link --apply` на reader-е только если `.codex-shared/memories` уже существует и вы явно принимаете symlink/junction модель.

## Syncthing

Скрипт может попробовать зарегистрировать `.codex-shared` в локальном Syncthing через REST API:

```bash
python codex_shared_onboard.py install --configure-syncthing
python codex_shared_onboard.py install --configure-syncthing --apply
```

Это не устанавливает Syncthing и не добавляет remote devices. Устройства и подтверждение sharing всё равно настраиваются в Syncthing UI.

Если API key не найден автоматически:

```bash
python codex_shared_onboard.py --syncthing-api-key YOUR_KEY install --configure-syncthing --apply
```

## Shared Skills

Shared skills лежат тут:

```text
~/.codex-shared/skills-user/<skill-name>/SKILL.md
```

После:

```bash
python codex_shared_onboard.py install --apply
```

они будут доступны локальному Codex через:

```text
~/.codex/skills/<skill-name>
```

Если локальный skill с таким именем уже существует как обычная директория,
`install --apply` сохранит его тут:

```text
~/.codex/skills-backups/<skill-name>.bak-local-YYYYMMDD-HHMMSS
```

Backups лежат вне `~/.codex/skills`, чтобы Codex не регистрировал их как
дубликаты активных skills.

`.system` skills не шарятся. Это локальная часть конкретной установки Codex.

## Snapshot

Можно сделать локальный Git snapshot `.codex-shared`:

```bash
python codex_shared_onboard.py snapshot
python codex_shared_onboard.py snapshot --apply
```

Скрипт не делает push. Snapshot нужен как локальная точка восстановления перед ручными правками или конфликт-резолвом.

## Конфликты Memories

Syncthing не умеет семантически мержить generated memories.

Перед работой с shared memories скрипт ищет conflict-like файлы:

```text
*sync-conflict*
*sync_conflict*
*conflicted copy*
delimiter-separated conflict/conflicted markers
```

Если такие файлы есть:

- Не выбирайте победителя молча.
- Не мержите автоматически `MEMORY.md`, `memory_summary.md`, `raw_memories.md`.
- Сначала сделайте snapshot.
- Затем вручную смотрите diff и решайте, что оставить.

## Восстановление

Если нужно откатиться от consumed memories:

1. Закройте Codex CLI.
2. Переименуйте текущую `.codex/memories` в сторону.
3. Переименуйте нужный backup обратно в `.codex/memories`.

Пример backup:

```text
~/.codex/memories.bak-local-YYYYMMDD-HHMMSS
```

Для legacy linked memories удаляйте именно junction/symlink, а не target `.codex-shared/memories`.

## Важные Ограничения

- Скрипт не синхронизирует `.codex` целиком.
- Скрипт не устанавливает Codex CLI, Python или Syncthing.
- Скрипт не подтверждает remote devices в Syncthing.
- Скрипт не меняет `config.toml` автоматически.
- Скрипт не включает writer/reader режим memories сам.
- Скрипт не мержит memory conflicts.
