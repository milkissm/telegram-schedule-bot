# Настройка окружения, команды и правила работы Telegram-Schedule-Bot

Инструкция для участников команды. Из нее можно узнать:

- что установить на компьютер и как настроить `.venv`, `.env` и PostgreSQL;
- какие команды Python есть в проекте сейчас и что каждая делает;
- как применить миграции, заполнить тестовые данные и проверить базу;
- как работать с ветками, коммитами и pull request;
- что делать, если команда не выполняется.

Все команды ниже даны для Windows PowerShell, если не написано иное.
В конце есть быстрые чек-листы, таблица ошибок и список того, что делать нельзя.

---

## 0. Сначала прочитай pull request и CONTRIBUTING.md

Pull request (PR) это не формальность и не отчет для преподавателя. Это
основное место, где команда фиксирует:

- что именно сделано и зачем;
- какие новые файлы, модели и миграции появились;
- какие команды нужно запустить, чтобы проверить изменение;
- на что смотреть при проверке.

Если не читать PR, легко пропустить новую команду или изменение схемы базы.
Например, команды `python -m scripts.seed_catalogs`,
`python -m scripts.seed_schedule` и `python -m alembic check` появились именно
в PR эпика 3. Их нет в старом README, зато они есть в описаниях PR и в этом
файле.

**Правило команды: перед началом задачи и после мержа чужих изменений открой
pull request и прочитай разделы «Что сделано» и «Как проверить».**

Где смотреть:

- все PR: https://github.com/milkissm/telegram-schedule-bot/pulls
- закрытые PR: https://github.com/milkissm/telegram-schedule-bot/pulls?q=is%3Apr+is%3Aclosed
- задачи: https://github.com/milkissm/telegram-schedule-bot/issues
- правила веток, коммитов и PR: `CONTRIBUTING.md` в корне репозитория
- схема базы данных: `docs/database_schema.md`
- архитектура и дерево файлов: `docs/design/architecture.md`

### Что уже сделано в main на 17.12.2026

Эпик 3 закрыт: задачи 03.01-03.14 влиты в `main` через PR #77-#91.

- 9 моделей SQLAlchemy в `src/database/models/`;
- 11 миграций Alembic в `migrations/versions/`, голова `0011_create_settings`;
- 3 скрипта в `scripts/`: `init_db.py`, `seed_catalogs.py`, `seed_schedule.py`;
- `docs/database_schema.md` сверен с реализацией, раздел 10 описывает
  соответствие таблиц, моделей и миграций;
- `src/main.py` пока остается заготовкой, бот как процесс еще не запускается.

Последние PR, которые стоит открыть и прочитать:

| PR | Задача | Что появилось |
|---|---|---|
| #75 | 02.02 | Alembic и начальные миграции |
| #80 | 02.03 | `scripts/init_db.py`, подключение к базе |
| #79 | 03.01 | модель `Institute`, миграция `0001_create_institutes` |
| #82 | 03.02 | модель `Course`, миграция `0002_create_courses` |
| #76 | 03.03 | модель `Group`, миграция `0003_create_groups` |
| #78 | 03.04 | связи справочников и индекс `ix_groups_course_name` |
| #77 | 03.05 | модель `User`, миграция `0005_create_users` |
| #81 | 03.06 | модель `Schedule`, уникальность слота |
| #84 | 03.07 | индекс `ix_schedule_group_subject` |
| #83 | 03.08 | модель `Reminder`, миграция `0008_create_reminders` |
| #85 | 03.09 | модель `Note`, миграция `0009_create_notes` |
| #86 | 03.10 | модель `Homework`, миграция `0010_create_homework` |
| #87 | 03.11 | модель `Settings` |
| #88 | 03.11 | миграция `0011_create_settings` и исправление импорта `Base` |
| #89 | 03.12 | `scripts/seed_catalogs.py` |
| #90 | 03.13 | `scripts/seed_schedule.py` |
| #91 | 03.14 | сверка `docs/database_schema.md` с реализацией |

---

## 1. Что должно быть установлено на компьютере

| Программа | Версия | Зачем |
|---|---|---|
| Git | любая актуальная | скачать репозиторий и работать с ветками |
| Python | 3.13 (минимум 3.10) | запуск проекта, миграций и скриптов |
| PostgreSQL | 15 и выше | база данных проекта |

Для разработки используйте Python 3.13: под него в `requirements.txt` есть
готовые пакеты. На Python 3.15 инструменты вроде `pre-commit` могут не
установиться из-за `PyYAML`.

Проверить, что уже установлено:

```powershell
git --version
python --version
py -0p
where python
psql --version
```

Что означают команды:

| Команда | Что показывает |
|---|---|
| `git --version` | версию Git |
| `python --version` | версию Python, который запускается по команде `python` |
| `py -0p` | список всех установленных Python с путями |
| `where python` | все исполняемые файлы `python`, которые видны в `PATH` |
| `psql --version` | версию клиента PostgreSQL |

Если `psql` не найден, но PostgreSQL установлен, это нормально: бинарники
могут не быть в `PATH`. Как это обойти, описано в разделе 6.

Если `python` открывает Microsoft Store или выдает ошибку, используй
конкретную версию через `py`, например:

```powershell
py -3.13 --version
```

Дальше вместо `python` можно везде писать `py -3.13`, но лучше создать
виртуальное окружение именно нужной версией, тогда внутри него команда
`python` будет правильной.

---

## 2. Перейти на `main` и обновить проект

Сначала открой терминал в папке репозитория. Если репозитория еще нет:

```powershell
git clone https://github.com/milkissm/telegram-schedule-bot.git
cd telegram-schedule-bot
```

Если репозиторий уже есть:

```powershell
cd путь\к\telegram-schedule-bot
git status
git checkout main
git pull origin main
git log --oneline -5
```

Что делает каждая команда:

| Команда | Что означает |
|---|---|
| `git status` | показывает, есть ли несохраненные изменения и на какой ветке ты находишься |
| `git checkout main` | переключает рабочую папку на ветку `main` |
| `git pull origin main` | скачивает свежие коммиты с GitHub и вливает их в локальный `main` |
| `git log --oneline -5` | показывает последние 5 коммитов, чтобы убедиться, что `main` свежий |

Ожидаемый результат: в `git status` написано `On branch main` и
`nothing to commit, working tree clean`, а в `git log` видны свежие merge-коммиты
PR. После PR #91 последние коммиты выглядят примерно так:

```text
6ab9a8d Merge pull request #91 from milkissm/docs/schema-reconciliation
026cee7 Merge pull request #90 from milkissm/feat/seed-schedule
27ed9e8 Merge pull request #89 from milkissm/feat/seed-catalogs
```

Если `git checkout main` не пускает из-за измененных файлов:

```powershell
git stash push -u -m "мои временные изменения"
git checkout main
git pull origin main
```

`git stash` временно убирает твои правки в отдельный карман, ничего не удаляя.
Вернуть их потом можно командой `git stash pop`, но лучше делать это уже в
своей рабочей ветке.

Если ты был на старой ветке вроде `feature/add-settings-model`, просто перейди
на `main` и подтяни обновления. Работать напрямую в `main` нельзя: для задачи
создавай отдельную ветку.

---

## 3. Создать и активировать виртуальное окружение

Виртуальное окружение (`.venv`) это отдельная папка с копией Python и своими
пакетами. Оно не попадает в git и не ломает глобальный Python на компьютере.

Создать окружение (один раз в папке проекта):

```powershell
python -m venv .venv
```

Если хочешь конкретную версию:

```powershell
py -3.13 -m venv .venv
```

Активировать окружение в текущем окне терминала:

```powershell
.\.venv\Scripts\Activate.ps1
```

Если PowerShell пишет, что выполнение скриптов запрещено, разреши запуск
только для текущего окна и повтори активацию:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

После успешной активации в начале строки терминала появится `(.venv)`, а пути
к `python` и `pip` будут вести в `.venv\Scripts`. Проверить:

```powershell
python -c "import sys; print(sys.executable)"
```

Ожидаемый путь заканчивается на `.venv\Scripts\python.exe`.

Варианты для других оболочек:

| Оболочка | Команда активации |
|---|---|
| PowerShell | `.\.venv\Scripts\Activate.ps1` |
| CMD | `.venv\Scripts\activate.bat` |
| Git Bash | `source .venv/Scripts/activate` |

Если активация не получается, можно не активировать окружение, а всегда
вызывать его Python напрямую:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Важно: каждая новая вкладка терминала открывается без активированного
окружения. В новом окне снова выполни активацию или используй прямой путь.

Если `.venv` уже есть, но создано старым или сломанным Python, переименуй его
и создай заново:

```powershell
Rename-Item .venv .venv_old
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

`Rename-Item` ничего не удаляет, старая папка останется рядом на случай, если
что-то понадобится.

---

## 4. Установить зависимости и pre-commit

С активированным `.venv` выполни из корня репозитория:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Что делают команды:

| Команда | Что означает |
|---|---|
| `python -m pip install --upgrade pip` | обновляет сам установщик пакетов `pip` в окружении |
| `python -m pip install -r requirements.txt` | ставит все пакеты из файла `requirements.txt` в текущее окружение |

Именно `python -m pip` надежнее, чем просто `pip`: так пакеты ставятся в тот
же Python, который потом запускает проект. Убедиться в этом:

```powershell
python -m pip -V
```

В строке вывода должен быть путь `.venv\Scripts\python.exe`.

Проверить, что установилось главное:

```powershell
python -m pip check
python -c "import alembic, sqlalchemy, asyncpg, aiogram, dotenv; print('deps ok')"
python -m pip show alembic sqlalchemy asyncpg aiogram python-dotenv
```

Ожидаемый результат:

- `pip check` пишет `No broken requirements found.`;
- Python печатает `deps ok`;
- `pip show` выводит версии пакетов, среди них `alembic`, `SQLAlchemy`, `asyncpg`, `aiogram`, `python-dotenv`.

Когда после `git pull` менялся `requirements.txt`, просто повтори
`python -m pip install -r requirements.txt`.

### Установить pre-commit hooks

Один раз на каждой машине после установки зависимостей:

```powershell
python -m pre_commit install
python -m pre_commit run --all-files
```

Первая команда прописывает hook в `.git/hooks/pre-commit`: git будет сам
запускать проверки перед каждым коммитом. Вторая команда запускает те же
проверки по всем файлам вручную.

Что проверяет pre-commit:

| Hook | Что проверяет |
|---|---|
| `trailing-whitespace` | пробелы в конце строк |
| `end-of-file-fixer` | перевод строки в конце файла |
| `check-yaml` | синтаксис YAML |
| `check-json` | синтаксис JSON |
| `check-merge-conflict` | маркеры конфликта в файлах |
| `check-added-large-files` | файлы больше 1 МБ |
| `ruff-check` | ошибки кода и неиспользуемые импорты |
| `ruff-format` | единое форматирование по `pyproject.toml` |

Если хук что-то исправил, коммит отменяется, а в выводе написано
`files were modified by this hook`. Это нормально: добавь исправленные файлы и
повтори коммит.

```powershell
git add -A
git commit -m "то же сообщение"
```

Флаг `--no-verify` не используем: он отключает проверки и пропускает в `main`
код, который сломает сборку у остальных.

Если `pre-commit` не ставится на Python 3.15 из-за `PyYAML`, ставь его на
Python 3.13:

```powershell
py -3.13 -m pip install "pre-commit>=3.6,<4.0"
py -3.13 -m pre_commit install
```

Дальше вместо `python -m pre_commit ...` используй
`py -3.13 -m pre_commit ...`.

### Ошибка `No module named alembic`

Это самая частая ошибка. Она значит, что команда `python -m alembic` запущена
не тем Python, в котором установлен `alembic`, или зависимости вообще не
ставились в `.venv`.

Проверь три вещи:

```powershell
python -c "import sys; print(sys.executable)"
python -m pip -V
python -m pip show alembic
```

Если путь не ведет в `.venv\Scripts\python.exe` или `pip show` пишет
`Package(s) not found: alembic`:

1. активируй `.venv` (или вызывай `.\.venv\Scripts\python.exe`);
2. выполни `python -m pip install -r requirements.txt`;
3. проверь `python -m alembic --version`.

Установка пакетов глобальным `pip` не помогает `.venv`: это разные окружения.

Другие частые случаи:

| Ошибка | Причина | Что делать |
|---|---|---|
| `pip is not recognized` | `pip` не в `PATH` | использовать `python -m pip` |
| `python` открывает Microsoft Store | это заглушка Windows | ставить окружение через `py -3.13 -m venv .venv` |
| ошибка сборки `asyncpg` при установке | старый `pip` или несовместимый Python | обновить `pip`, создать venv на Python 3.12 или 3.13 |
| в IDE пакеты не видны | IDE использует другой интерпретатор | выбрать интерпретатор `.venv\Scripts\python.exe` в настройках IDE и перезапустить терминал |
| ошибка сборки `PyYAML` при установке `pre-commit` | используется Python 3.15 | поставить `pre-commit` через `py -3.13 -m pip ...` |

---

## 5. Создать и заполнить `.env`

Файл `.env` хранит локальные настройки и пароли. Он добавлен в `.gitignore`,
поэтому в git не попадает. Его нельзя присылать в чат, прикреплять к PR и
коммитить.

Создать `.env` из шаблона:

```powershell
Copy-Item .env.example .env
notepad .env
```

`Copy-Item` копирует файл-шаблон, `notepad .env` открывает его для правки.
Файл `.env` должен лежать в корне репозитория, рядом с `alembic.ini`, а не в
`src`.

Переменные в `.env`:

| Переменная | Что писать | Обязательна |
|---|---|---|
| `BOT_TOKEN` | токен бота от `@BotFather` | да, для запуска бота; для миграций и скриптов не читается при импорте |
| `DATABASE_URL` | строка подключения к PostgreSQL | да, нужна и для Alembic, и для скриптов |
| `ADMIN_IDS` | числовые Telegram ID администраторов через запятую, например `123456789` | да, для запуска бота |
| `LOG_LEVEL` | `INFO`, `DEBUG` и подобные | нет, по умолчанию `INFO` |
| `DEFAULT_REMINDER_MINUTES` | число минут, например `15` | нет, по умолчанию `15` |
| `TIMEZONE` | `Asia/Krasnoyarsk` | нет, по умолчанию `Asia/Krasnoyarsk` |

Пример строки подключения:

```text
DATABASE_URL=postgresql+asyncpg://sfu_assistant:password@localhost:5432/sfu_assistant
```

Разбор строки:

- `postgresql+asyncpg` это драйвер, именно такой префикс нужен проекту;
- `sfu_assistant` имя пользователя базы;
- `password` пароль этого пользователя;
- `localhost:5432` адрес и порт PostgreSQL;
- `sfu_assistant` имя базы данных.

Если в пароле есть символы `@`, `:`, `/`, `#`, `%`, `?`, их нужно
закодировать в URL: например, `@` заменяется на `%40`, `#` на `%23`. Проще
выбрать пароль из латинских букв и цифр, тогда кодировать ничего не придется.

Проверить, что `.env` читается:

```powershell
python -c "from src.utils.config import DATABASE_URL, TIMEZONE, DEFAULT_REMINDER_MINUTES; print('config ok:', TIMEZONE, DEFAULT_REMINDER_MINUTES)"
```

Ожидаемый вывод: `config ok: Asia/Krasnoyarsk 15`.

Если ошибка `Не задана переменная DATABASE_URL в .env`, значит `.env` нет,
он лежит не в корне проекта или переменная написана с опечаткой.

Если ошибка `Не задана переменная BOT_TOKEN в .env`, значит `.env` есть, но
в нем не заполнена строка `BOT_TOKEN`. Для миграций и проверки базы токен не
требуется, но в `.env.example` он уже есть, просто оставь там заглушку или
свой тестовый токен.

---

## 6. Подготовить PostgreSQL

### 6.1. Проверить службу и порт

```powershell
Get-Service *postgres*
Test-NetConnection 127.0.0.1 -Port 5432
```

`Get-Service` показывает службы PostgreSQL и их состояние (`Running` или
`Stopped`). `Test-NetConnection` проверяет, принимает ли сервер подключения на
порту 5432.

Если служба остановлена, запусти ее из PowerShell с правами администратора:

```powershell
Start-Service postgresql-x64-18
```

Имя службы может отличаться, смотри его в выводе `Get-Service *postgres*`.
Если порт 5432 закрыт, проверь в `services.msc`, что служба запущена, и
убедись, что порт не меняли при установке.

### 6.2. Если `psql` не находится

Добавь папку с `bin` в `PATH` только для текущего окна:

```powershell
$env:Path += ";C:\Program Files\PostgreSQL\18\bin"
psql --version
```

Подставь свою версию PostgreSQL, например `16` или `17`. После этого `psql`
будет работать в этом окне терминала. Или используй полный путь напрямую:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" --version
```

### 6.3. Создать роль и базу (один раз)

Подключись к PostgreSQL как суперпользователь:

```powershell
psql -h 127.0.0.1 -p 5432 -U postgres
```

Введи пароль `postgres`, который задавал при установке. Внутри `psql` выполни:

```sql
CREATE ROLE sfu_assistant LOGIN PASSWORD 'password';
CREATE DATABASE sfu_assistant OWNER sfu_assistant;
\q
```

Замени `password` на свой пароль и впиши его же в `DATABASE_URL` в `.env`.

`CREATE ROLE` создает пользователя базы, `CREATE DATABASE` создает саму базу,
`\q` выходит из `psql`. Если роль или база уже существуют, PostgreSQL скажет
`already exists`. Это не страшно, можно проверить список:

```sql
\du
\l
```

Если надо сменить пароль роли:

```sql
ALTER ROLE sfu_assistant WITH PASSWORD 'новый_пароль';
```

### 6.4. Проверить подключение

```powershell
psql -h 127.0.0.1 -p 5432 -U sfu_assistant -d sfu_assistant -c "SELECT 1;"
```

Пароль спросит интерактивно. Ожидаемый результат: таблица с одним значением
`1`.

Если ошибка:

| Ошибка | Причина | Что делать |
|---|---|---|
| `Connection refused` | служба PostgreSQL не запущена или другой порт | запустить службу, проверить порт |
| `password authentication failed` | пароль не совпадает с тем, что в роли и в `DATABASE_URL` | сменить пароль роли или исправить `.env` |
| `database "sfu_assistant" does not exist` | база не создана | выполнить `CREATE DATABASE` из раздела 6.3 |
| `role "sfu_assistant" does not exist` | роль не создана | выполнить `CREATE ROLE` из раздела 6.3 |

---

## 7. Применить миграции Alembic

Все команды Alembic запускай из корня репозитория, где лежит `alembic.ini`, с
активированным `.venv`:

```powershell
python -m alembic current
python -m alembic upgrade head
python -m alembic check
python -m alembic heads
```

Что означает каждая команда:

| Команда | Что делает |
|---|---|
| `python -m alembic current` | показывает ревизию, которая сейчас применена к базе |
| `python -m alembic upgrade head` | применяет все недостающие миграции до последней |
| `python -m alembic check` | сравнивает модели в коде и реальную базу, ищет расхождения |
| `python -m alembic heads` | показывает последнюю ревизию в коде; голова должна быть одна |
| `python -m alembic history` | показывает историю ревизий |
| `python -m scripts.init_db` | то же `upgrade head`, плюс печатает текущую ревизию и список таблиц |

Ожидаемый результат на актуальном `main`:

```text
0011_create_settings (head)
```

`alembic check` должен написать:

```text
No new upgrade operations detected.
```

`alembic heads` должен показать одну строку `0011_create_settings (head)`.

Повторный `python -m scripts.init_db` безопасен: если база уже обновлена, ничего
не меняется, скрипт просто печатает состояние.

Важно: `alembic.ini` намеренно содержит пустой `sqlalchemy.url`. Не вписывай
туда пароль вручную: `migrations/env.py` сам берет `DATABASE_URL` из `.env`.

### Если меняется модель базы

Когда правишь модель или добавляешь новую таблицу, миграцию создают командой:

```powershell
python -m alembic revision --autogenerate -m "краткое описание"
```

После этого обязательно:

1. открыть созданный файл в `migrations/versions/`;
2. проверить, что Alembic не добавил лишнего и не потерял нужное;
3. убедиться, что id ревизии не длиннее 32 символов;
4. выполнить `python -m alembic upgrade head`;
5. выполнить `python -m alembic check`.

Нельзя оставлять модель без миграции: иначе `alembic check` упадет с
`Detected added table ...` или похожим сообщением.

### Ошибки Alembic и что они значат

| Ошибка | Причина | Что делать |
|---|---|---|
| `No module named alembic` | пакет не установлен в `.venv` или окружение не активировано | раздел 4: активировать `.venv`, `python -m pip install -r requirements.txt` |
| `RuntimeError: Не задана переменная DATABASE_URL в .env` | нет `.env` или он не в корне проекта | раздел 5 |
| `connection refused` | PostgreSQL не запущен или неверный порт | раздел 6 |
| `password authentication failed for user` | пароль в `DATABASE_URL` не совпадает с паролем роли | проверить `.env` и роль в PostgreSQL |
| `Target database is not up to date` | база отстает от кода | выполнить `python -m alembic upgrade head` |
| `Can't locate revision identified by ...` | локальные файлы миграций не совпадают с базой или ветка устарела | перейти на `main`, сделать `git pull`, повторить `upgrade head` |
| `No config file 'alembic.ini' found` | команда запущена не из корня проекта | перейти в папку, где лежат `alembic.ini` и `src` |
| `Multiple head revisions are present` | в проекте две конкурирующие миграции с общим предком | не удалять файлы, написать в чат команде и разобраться вместе |
| `DataError: value too long for type character varying(32)` | id новой ревизии длиннее 32 символов, а столбец `alembic_version.version_num` это `VARCHAR(32)` | сократить id ревизии и имя файла миграции |
| `Detected added table ...` в `alembic check` | модель есть в коде, а миграции для нее нет | создать или применить миграцию, не оставлять модель без миграции |

---

## 8. Заполнить тестовые данные

Для локальной проверки в проекте есть два сида. Их запускают из корня
репозитория с активированным `.venv` и настроенным `.env`.

Порядок:

1. применить миграции (`python -m alembic upgrade head` или
   `python -m scripts.init_db`);
2. заполнить справочники (`python -m scripts.seed_catalogs`);
3. сгенерировать расписание (`python -m scripts.seed_schedule`).

### 8.1. Справочники институтов, курсов и групп

```powershell
python -m scripts.seed_catalogs
```

Скрипт читает `data/sample_groups.json` и создает недостающие записи в
`institutes`, `courses` и `groups`. Все группы из фикстуры относятся к
бакалавриату. Повторный запуск не создает дубли: записи ищутся по естественным
ключам. Другие таблицы скрипт не трогает, флага `--reset` у него нет.

Первый запуск на пустой базе:

```text
Фикстура: data/sample_groups.json
Институты: создано 1, уже было 0
Курсы: создано 1, уже было 0
Группы (строки подгрупп): создано 52, уже было 0
Итого: создано 54, уже было 0
```

Второй запуск:

```text
Фикстура: data/sample_groups.json
Институты: создано 0, уже было 1
Курсы: создано 0, уже было 1
Группы (строки подгрупп): создано 0, уже было 52
Итого: создано 0, уже было 54
```

52 строки групп означают 27 групп: у 25 групп по две подгруппы, у двух групп
по одной подгруппе. В таблице `groups` каждая подгруппа хранится отдельной
строкой.

### 8.2. Тестовое расписание и текущая неделя

```powershell
python -m scripts.seed_schedule
```

Скрипт берет группы из справочника. Если справочник пуст, он печатает
`Справочник групп пуст. Сначала выполните 03.12.` и завершается с кодом 1.
Сначала запусти `python -m scripts.seed_catalogs`.

Генерация детерминированная: используется `random.Random(42)`. Недели 1-2, дни
1-6, пары 1-6, по 2-3 занятия в день. Если у группы уже есть расписание, вся
группа пропускается. Скрипт также создает или обновляет строку `settings`:
`id = 1`, `week_number = 1`, `week_start_date` равен понедельнику текущей
недели.

Первый запуск на заполненном справочнике:

```text
Групп в справочнике (строки подгрупп): 52
Пропущено групп с готовым расписанием: 0
Обработано групп: 52
Создано занятий: 1562
settings: id=1, week_number=1, week_start_date=2026-12-14 (создана)
```

Дата в `week_start_date` зависит от дня запуска: это понедельник текущей
недели. Число 1562 получено на фикстуре и зерне 42.

Второй запуск:

```text
Групп в справочнике (строки подгрупп): 52
Пропущено групп с готовым расписанием: 52
Обработано групп: 0
Создано занятий: 0
settings: id=1, week_number=1, week_start_date=2026-12-14 (обновлена)
```

### 8.3. Пересоздать расписание через `--reset`

Флаг `--reset` удаляет все строки `schedule` и строку `settings`, после чего
генерирует расписание заново. Напоминания пользователей удаляются каскадом,
потому что ссылаются на занятия. Пользователи, заметки и домашние задания не
удаляются.

```powershell
python -m scripts.seed_schedule --reset
```

Флаг допустим только на тестовой базе. Без флага скрипт ничего не удаляет.
При запуске с флагом скрипт печатает предупреждение, строку `Удалено занятий: ...`
и заново создает расписание и `settings`.

### 8.4. Проверить тестовые данные в базе

Количество строк:

```powershell
psql -h 127.0.0.1 -p 5432 -U sfu_assistant -d sfu_assistant -c "SELECT 'institutes' AS table_name, count(*) FROM institutes UNION ALL SELECT 'courses', count(*) FROM courses UNION ALL SELECT 'groups', count(*) FROM groups UNION ALL SELECT 'schedule', count(*) FROM schedule UNION ALL SELECT 'settings', count(*) FROM settings;"
```

Ожидается:

```text
institutes | 1
courses    | 1
groups     | 52
schedule   | 1562
settings   | 1
```

Строка настроек:

```powershell
psql -h 127.0.0.1 -p 5432 -U sfu_assistant -d sfu_assistant -c "SELECT id, week_number, week_start_date FROM settings;"
```

Пример запроса: расписание группы `КИ24-03Б` (1 подгруппа), неделя 1,
понедельник. День недели 1 это понедельник, 6 это суббота; неделя 1 или 2.

```powershell
psql -h 127.0.0.1 -p 5432 -U sfu_assistant -d sfu_assistant -c "SELECT s.pair_number, s.subject, s.teacher, s.room, s.building, s.lesson_type FROM schedule s JOIN groups g ON g.id = s.group_id WHERE g.name = 'КИ24-03Б' AND g.subgroup = 1 AND s.week = 1 AND s.day_of_week = 1 ORDER BY s.pair_number;"
```

Пример результата на чистой базе с зерном 42:

```text
1 | Базы данных | Волков П. Р. | 401 | Корпус 1 | лаб. работа
3 | Системный анализ | Петрова А. С. | 101 | Корпус 1 | лекция
5 | Системный анализ | Петрова А. С. | А-14 | Корпус 2 | лекция
```

---

## 9. Проверить таблицы в базе

После миграций:

```powershell
psql -h 127.0.0.1 -p 5432 -U sfu_assistant -d sfu_assistant -c "\dt"
psql -h 127.0.0.1 -p 5432 -U sfu_assistant -d sfu_assistant -c "\d settings"
```

`\dt` показывает таблицы, `\d settings` показывает структуру конкретной
таблицы: столбцы, типы и ограничения.

Ожидается 10 таблиц в схеме `public`:

```text
alembic_version, courses, groups, homework, institutes,
notes, reminders, schedule, settings, users
```

У `settings` должны быть ограничения `ck_settings_singleton` (`id = 1`) и
`ck_settings_week_number` (`week_number` только 1 или 2).

Если таблиц нет или они неполные, повтори `python -m alembic upgrade head` и
посмотри текст ошибки из таблицы выше.

---

## 10. Проверить, что проект работает

Сейчас бот как процесс еще не запускается: файл `src/main.py` пока содержит
только заготовку, точка входа будет наполняться в эпике 8. Поэтому проверка
работоспособности на этом этапе состоит из следующих пунктов:

1. зависимости установлены;
2. `.env` читается, конфиг собирается;
3. PostgreSQL доступен;
4. миграции применены и база совпадает с моделями;
5. сиды справочников и расписания отрабатывают без ошибок;
6. код проходит pre-commit и ruff.

Команды для проверки:

```powershell
python -c "import alembic, sqlalchemy, asyncpg, aiogram, dotenv; print('deps ok')"
python -c "from src.utils.config import DATABASE_URL, TIMEZONE; from src.database.models import Base; print('config ok:', TIMEZONE, '| tables in metadata:', len(Base.metadata.tables))"
python -m scripts.init_db
python -m alembic check
python -m scripts.seed_catalogs
python -m scripts.seed_schedule
python -m pre_commit run --all-files
```

Ожидаемый результат:

```text
deps ok
config ok: Asia/Krasnoyarsk | tables in metadata: 9
Текущая ревизия: 0011_create_settings
Таблиц в схеме public: 10
Таблицы: alembic_version, courses, groups, homework, institutes, notes, reminders, schedule, settings, users
No new upgrade operations detected.
Фикстура: data/sample_groups.json
...
Итого: создано 0, уже было 54
...
Создано занятий: 0
...
```

`tables in metadata: 9` означает, что в коде зарегистрированы 9 моделей:
`institutes`, `courses`, `groups`, `users`, `schedule`, `reminders`, `notes`,
`homework`, `settings`. `alembic_version` служебная таблица, модели у нее нет.
Если число меньше 9, значит какая-то модель не импортируется в
`src/database/models/__init__.py`.

Если база только что создана и сиды запускаются впервые, счетчики будут
`создано 54` и `создано 1562` вместо `0`. Повторные запуски идемпотентны:
каталоги дают `создано 0`, расписание дает `Создано занятий: 0`.

Отдельные команды проверки кода:

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pytest
```

`ruff check .` должен написать `All checks passed!`, `ruff format --check .`
показывает, что файлы уже отформатированы. `pytest` сейчас соберет 0 тестов:
тестовые папки пока содержат только `__init__.py`. Это нормально для текущего
этапа, тесты появятся позже.

---

## 11. Все Python-команды проекта

Таблица собрана на 17.12.2026. Запускай команды из корня репозитория с
активированным `.venv`, если не написано иное. Вместо `python` можно писать
`py -3.13`, если окружение еще не создано или глобальный `python` не подходит.

| Команда | Что делает | Когда запускать |
|---|---|---|
| `python --version` | показывает версию Python | при проверке окружения |
| `py -0p` | показывает все установленные Python | если `python` не тот, что нужен |
| `where python` | показывает, какие `python` есть в `PATH` | если команда запускает не тот интерпретатор |
| `python -m venv .venv` | создает виртуальное окружение | один раз в папке проекта |
| `.\.venv\Scripts\Activate.ps1` | активирует `.venv` в PowerShell | в каждом новом окне терминала |
| `python -c "import sys; print(sys.executable)"` | показывает путь к текущему Python | проверить, что активен `.venv` |
| `python -m pip install --upgrade pip` | обновляет pip | после создания venv |
| `python -m pip install -r requirements.txt` | ставит зависимости проекта | после создания venv и после обновления `requirements.txt` |
| `python -m pip -V` | показывает, к какому Python привязан pip | при ошибках установки |
| `python -m pip check` | проверяет совместимость пакетов | после установки зависимостей |
| `python -m pip show alembic` | показывает, установлен ли alembic и куда | при ошибке `No module named alembic` |
| `python -m pip show alembic sqlalchemy asyncpg aiogram python-dotenv` | версии ключевых пакетов | после установки |
| `python -c "import alembic, sqlalchemy, asyncpg, aiogram, dotenv; print('deps ok')"` | проверяет импорт ключевых пакетов | после установки |
| `python -c "from src.utils.config import TIMEZONE, DEFAULT_REMINDER_MINUTES; print(TIMEZONE, DEFAULT_REMINDER_MINUTES)"` | проверяет, что `.env` и конфиг читаются | после создания `.env` |
| `python -c "from src.database.models import Base; print(len(Base.metadata.tables))"` | показывает число моделей в metadata | проверить импорт моделей |
| `python -m alembic current` | показывает примененную ревизию | перед миграциями и после |
| `python -m alembic upgrade head` | применяет все миграции до последней | после `git pull`, перед сидами |
| `python -m alembic check` | сверяет модели и базу | перед коммитом и после миграций |
| `python -m alembic heads` | показывает голову миграций | проверить, что голова одна |
| `python -m alembic history` | показывает историю миграций | если нужно понять порядок ревизий |
| `python -m alembic revision --autogenerate -m "описание"` | создает новую миграцию по моделям | только при изменении моделей, затем проверить файл |
| `python -m scripts.init_db` | применяет миграции и печатает ревизию и таблицы | первичная настройка и проверка базы |
| `python -m scripts.seed_catalogs` | создает институт, курс и группы из `data/sample_groups.json` | после миграций, перед расписанием |
| `python -m scripts.seed_schedule` | генерирует тестовое расписание и строку `settings` | после `seed_catalogs` |
| `python -m scripts.seed_schedule --reset` | удаляет расписание и `settings` и генерирует заново | только на тестовой базе |
| `python -m pre_commit install` | прописывает hook в `.git` | один раз на машине |
| `python -m pre_commit run --all-files` | запускает проверки по всем файлам | перед каждым PR и коммитом |
| `python -m ruff check .` | проверяет код линтером | перед PR, если нужно отдельно |
| `python -m ruff format --check .` | проверяет форматирование | перед PR, если нужно отдельно |
| `python -m pytest` | запускает тесты | когда появятся тесты; сейчас 0 тестов |

Модули `scripts.*` и `src.*` запускаются как модули из корня репозитория.
Скрипты сами находят `data/sample_groups.json` от корня проекта через
`__file__`, но пакет `scripts` должен быть доступен Python: проще всего
запускать команды из папки, где лежат `scripts`, `src` и `alembic.ini`.

Не запускай `alembic revision --autogenerate` просто так, без изменения модели.
Он создает пустую или лишнюю миграцию, которую потом придется разбирать.

---

## 12. Как работать над задачей

Порядок для каждой новой задачи:

1. Обновить `main` и окружение:

```powershell
cd путь\к\telegram-schedule-bot
git checkout main
git pull origin main
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m alembic check
```

2. Прочитать задачу в GitHub Issues и связанные закрытые PR. Особенно разделы
   «Что сделать», «Как проверить» и «На что смотреть».

3. Создать ветку от свежего `main`. Имя ветки: `тип/краткое-описание`,
   латиницей, слова через дефис. Типы: `feat`, `fix`, `docs`, `chore`,
   `refactor`, `test`.

```powershell
git checkout -b feat/название-задачи
```

4. Сделать изменение. Если появился новый файл или папка, добавить его в
   `docs/design/architecture.md`.

5. Проверить:

```powershell
python -m alembic check
python -m pre_commit run --all-files
```

6. Закоммитить. Формат сообщения: `тип: что сделано`, с маленькой буквы, в
   прошедшем времени, без точки в конце.

```powershell
git add -A
git commit -m "feat: добавлен скрипт проверки расписания"
```

Если хук изменил файлы, повторить `git add -A` и `git commit` с тем же
сообщением.

7. Отправить ветку и открыть PR по шаблону из
   `.github/pull_request_template.md`:

```powershell
git push -u origin feat/название-задачи
```

8. После ревью и мержа обновить `main` и повторить проверки:

```powershell
git checkout main
git pull origin main
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m alembic check
```

В `main` напрямую не работаем. Один PR содержит одну задачу или одну
логически цельную правку. В описании PR обязательно указать команды, которыми
его можно проверить, и неочевидные решения.

---

## 13. Быстрые чек-листы команд

### 13.1. Первый запуск с нуля

Скопировать целиком из папки репозитория:

```powershell
git checkout main
git pull origin main
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import sys; print(sys.executable)"
python -m pip check
python -m pre_commit install
Copy-Item .env.example .env
notepad .env
Test-NetConnection 127.0.0.1 -Port 5432
python -m alembic upgrade head
python -m alembic check
python -m alembic heads
python -m scripts.init_db
python -m scripts.seed_catalogs
python -m scripts.seed_schedule
python -m pre_commit run --all-files
```

После правки `.env` обязательно сохранить файл в блокноте перед закрытием.
Перед созданием `.env` и запуском миграций нужно один раз создать роль и базу
в PostgreSQL по разделу 6.3.

### 13.2. Перед каждым новым рабочим днем или задачей

```powershell
cd путь\к\telegram-schedule-bot
git checkout main
git pull origin main
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m alembic check
python -m scripts.seed_catalogs
python -m scripts.seed_schedule
git checkout -b feat/название-задачи
```

Если `python -m pip install -r requirements.txt` ничего нового не ставит, это
нормально: зависимости уже актуальны. Сиды можно не запускать каждый раз, они
идемпотентны; но на чистой базе или после `--reset` их порядок именно такой:
сначала каталоги, потом расписание.

### 13.3. Полная проверка проекта

```powershell
python -c "import alembic, sqlalchemy, asyncpg, aiogram, dotenv; print('deps ok')"
python -c "from src.utils.config import DATABASE_URL, TIMEZONE; from src.database.models import Base; print('config ok:', TIMEZONE, '| tables in metadata:', len(Base.metadata.tables))"
python -m scripts.init_db
python -m alembic check
python -m scripts.seed_catalogs
python -m scripts.seed_schedule
python -m pre_commit run --all-files
```

Ожидаемые контрольные точки:

- `tables in metadata: 9`;
- ревизия `0011_create_settings`;
- таблиц в `public`: 10;
- `No new upgrade operations detected.`;
- `seed_catalogs` и `seed_schedule` на второй запуск дают 0 новых записей;
- pre-commit проходит без замечаний.

### 13.4. Если команда уже была в старом окне терминала

Каждое новое окно PowerShell открывается без активированного `.venv`.
Повтори:

```powershell
cd путь\к\telegram-schedule-bot
.\.venv\Scripts\Activate.ps1
```

---

## 14. Частые ошибки

| Ошибка или симптом | Причина | Что делать |
|---|---|---|
| `No module named alembic` | зависимости не установлены в активное окружение или активирован не тот Python | раздел 4, затем `python -m alembic --version` |
| `No module named scripts` | команда запущена не из корня репозитория | перейти в папку, где лежат `scripts`, `src`, `alembic.ini` |
| `pip is not recognized` | `pip` не в `PATH` | использовать `python -m pip` |
| `python` открывает Microsoft Store | заглушка Windows | создать venv через `py -3.13 -m venv .venv` |
| `pre-commit` не ставится на Python 3.15 | нет готовых пакетов для `PyYAML` | ставить через `py -3.13 -m pip` и запускать `py -3.13 -m pre_commit` |
| `pre-commit: command not found` | пакет не установлен или не в `PATH` | использовать `python -m pre_commit ...` |
| хук не запускается при коммите | не выполнен `python -m pre_commit install` на этой машине | выполнить установку hook |
| хук правит файлы | файлы не добавлены в индекс после автоисправления | `git add -A` и повторить коммит |
| `Не задана переменная DATABASE_URL в .env` | нет `.env` или он не в корне проекта | раздел 5 |
| `Не задана переменная BOT_TOKEN в .env` | пустая строка `BOT_TOKEN` в `.env` | заполнить заглушку или токен; для миграций токен не нужен при импорте |
| `Connection refused` | PostgreSQL не запущен, неверный порт | раздел 6 |
| `password authentication failed` | пароль в `.env` не совпадает с ролью | проверить `.env` и роль, при необходимости `ALTER ROLE` |
| `database "sfu_assistant" does not exist` | база не создана | `CREATE DATABASE` из раздела 6.3 |
| `invalid byte sequence for encoding "UTF8"` в `psql` с русским названием группы | кодировка аргумента и клиента не совпали | в PowerShell 7 выполнить `$env:PGCLIENTENCODING="UTF8"`, в Windows PowerShell 5.1 попробовать `$env:PGCLIENTENCODING="WIN1251"` |
| `Справочник групп пуст. Сначала выполните 03.12.` | запущен `seed_schedule` без справочников | сначала `python -m scripts.seed_catalogs` |
| `pytest` пишет `no tests ran` | тестов пока нет, есть только заготовки папок | это нормально сейчас; тесты появятся позже |
| `alembic check` пишет `Detected added table ...` | модель есть в коде, а миграции нет | создать или применить миграцию |
| `Multiple head revisions are present` | две конкурирующие миграции | не удалять файлы, обсудить с командой |
| `DataError: value too long for type character varying(32)` | id ревизии длиннее 32 символов | сократить id и имя файла миграции |
| `git checkout main` не пускает | есть незакоммиченные изменения | `git stash push -u`, перейти на main, потом `git stash pop` в своей ветке |
| в IDE не видны пакеты | IDE использует другой интерпретатор | выбрать `.venv\Scripts\python.exe` |

---

## 15. Что нельзя делать

- Не коммитить `.env`, `.venv` и `__pycache__`: они в `.gitignore`, но проверяй `git status`.
- Не писать пароли, токены и реальный `DATABASE_URL` в код, PR, чат и скриншоты.
- Не заполнять `sqlalchemy.url` в `alembic.ini` паролем: URL берется из `.env`.
- Не удалять файлы миграций и не переписывать чужие миграции без обсуждения.
- Не оставлять модель без миграции: после добавления или изменения модели `alembic check` должен быть чистым.
- Не работать напрямую в `main`: для каждой задачи своя ветка и PR.
- Не использовать `--no-verify` при коммите: проверки pre-commit обязательны.
- Не запускать `python -m scripts.seed_schedule --reset` на рабочей или общей базе: флаг удаляет расписание и настройки.
- Не пропускать чтение pull request перед началом задачи: там команды, изменения схемы и объяснение решений.
- Не пушить ветку, в которой остались чужие коммиты или несохраненные правки.

Правила веток, коммитов и PR подробно описаны в `CONTRIBUTING.md` в корне
репозитория. Если что-то непонятно в задаче или в PR, лучше спросить в чате до
того, как писать код, а не догадываться.
