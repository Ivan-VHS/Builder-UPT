# Builder-UPT 1.0.0

**Локальная мастерская сборки проектов: инспекция → планирование → сборка → проверка → упаковка.**

<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)</p>

## Обзор

Builder-UPT координирует установленные компиляторы и системы сборки и создаёт переносимые архивы проектов. Он предоставляет нативный desktop Workbench и CLI, детерминированный планировщик зависимостей, контракт manifest, локальное выполнение команд с явным подтверждением, структурированные квитанции, проверку объявленных артефактов и SHA-256 манифесты упаковки. Builder-UPT — оркестратор сборки, а не компилятор: он использует toolchain, установленные пользователем.

## Возможности

- Нативный desktop GUI на Python/Tk без HTML/CSS frontend.
- CLI-команды `init`, `inspect`, `plan`, `build`, `package`, `doctor`.
- Обнаружение CMake, Cargo, .NET, Go, Python, Node, Java и Make.
- Инвентаризация toolchain и проверка версий.
- Детерминированный граф сборки с поиском дублирующихся ID, отсутствующих зависимостей и циклов.
- Локальный executor с массивами аргументов; shell запрещён по умолчанию, есть явное подтверждение, timeout и квитанции.
- Внешний per-user build cache и ZIP с SHA-256 manifest.
- Исключение секретов, закрытых ключей и типичных кешей; защита от path traversal.

## Первый безопасный цикл

Начните с `inspect`, чтобы увидеть проект и найденные toolchain без запуска команд сборки. `init` создаёт исходный `builder-upt.json`; перед выполнением откройте файл и проверьте цель, зрелость и каждую команду. `plan` выводит детерминированный план и выявляет циклы или некорректные зависимости. Только после ревью используйте `build`. `package` создаёт переносимый ZIP с manifest и контрольными суммами каждого включённого файла.

1. Запустите `inspect` и изучите найденные toolchain.
2. Создайте manifest через `init` и проверьте его вручную.
3. Изучите граф зависимостей и план команд через `plan.
4. Подтвердите запуск локальных команд через `build`.
5. Проверьте квитанцию и только затем создавайте ZIP-пакет.

## Установка

**Windows PowerShell**
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install .
builder-upt --version
```
**Linux/macOS**
```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
builder-upt --version
```

Python 3.11+ is required. The desktop app needs Tk support. No third-party Python runtime dependencies are required; pytest is needed only for tests.

## Команды CLI

~~~sh
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest
~~~

Флаг `--yes` является явным подтверждением выполнения локальных build-команд. Не добавляйте его в автоматический сценарий без отдельной политики разрешений.

## Архитектура

Builder-UPT не содержит собственного компилятора и не скрывает команды проекта. Он распознаёт типовые маркеры проектов, формирует исходный manifest и использует установленные системные toolchain. Planner обрабатывает граф зависимостей и проверяет его до запуска. Executor передаёт команды массивом аргументов, по умолчанию не запускает shell, очищает небезопасные переменные окружения, применяет timeout и формирует квитанцию с exit code, временем, концом вывода и SHA-256 ожидаемых артефактов.

## Безопасность исполнения

Сборка означает выполнение кода проекта. Скрипты стороннего репозитория могут выполнять произвольные действия, поэтому Builder-UPT не способен сделать недоверенный исходный код безопасным. План остаётся данными до явного подтверждения пользователя; `--yes` является согласием на локальный запуск команд. Вывод сохраняется во внешнем per-user cache, за пределами source tree. Упаковщик отклоняет path traversal и исключает распространённые секреты/кеши, однако перед распространением нужно проверить содержимое архива.

## Зрелость и границы

Требуется Python 3.11+; для desktop GUI нужна поддержка Tk. CMake требуется только для примера CMake. Сборка Windows EXE/installer требует PyInstaller и Inno Setup; рецепт включён, но его нельзя считать проверенным Windows binary release, пока он не выполнен на Windows host. MSI/MSIX, Authenticode signing, macOS notarization, AppImage/DEB/RPM/Flatpak, мобильные платформы, WASM, Docker publishing, remote build agents, auto-update и публикация в package manager не реализованы.

## Проверка релиза

Перед запуском проверяйте manifest: цель, команды, аргументы, рабочую директорию, timeout и ожидаемые пути выходных файлов. После build изучите квитанцию, exit codes и SHA-256 артефактов. Перед package проверьте, какие файлы попадут в ZIP; универсальный упаковщик не знает всех частных или проприетарных соглашений каждого проекта. Для релиза фиксируйте точную версию toolchain и проверяйте результат в чистом окружении.

## Участие в разработке

Сохраняйте принцип явного исполнения: новые адаптеры не должны автоматически запускать shell-команды или скачивать зависимости. Добавляйте тесты валидации manifest, циклов графа, timeout, отказа команды, неполных артефактов, path traversal и исключения секретов. При добавлении формата пакета или signing feature явно указывайте статус реализации. Не коммитьте закрытые ключи, токены, локальный build cache или пользовательские бинарные файлы без проверки лицензии.

## Документация

[Core library](builder_upt/) · [Desktop application](desktop/builder_upt.py) · [Tests](tests/) · [Examples](examples/) · [Packaging scripts](packaging/) · [Release checklist](docs/) · [Лицензия](LICENSE)

---

<p align="center"><sub>Builder-UPT 1.0.0 · Local build orchestration · Deterministic plans · Four languages</sub></p>
