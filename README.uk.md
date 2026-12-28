# Builder-UPT 1.0.0

**Локальна майстерня збирання проєктів: інспекція → планування → збирання → перевірка → пакування.**

<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)</p>

## Огляд

Builder-UPT координує встановлені системи збирання та створює переносимі архіви проєктів. Він надає нативний desktop Workbench і CLI, детермінований планувальник залежностей, контракт manifest, локальне виконання команд із явним підтвердженням, структуровані квитанції, перевірку оголошених артефактів і SHA-256 маніфести пакування. Це оркестратор збирання, а не компілятор: він використовує toolchain, установлені користувачем.

## Основні можливості

- Нативний desktop GUI на Python/Tk без HTML/CSS frontend.
- CLI: `init`, `inspect`, `plan`, `build`, `package`, `doctor`.
- Виявлення CMake, Cargo, .NET, Go, Python, Node, Java та Make.
- Інвентаризація toolchain і перевірки версій.
- Детермінований граф збирання з перевіркою дублікатів ID, відсутніх залежностей і циклів.
- Локальний executor з масивами аргументів, shell вимкнений за замовчуванням, явне підтвердження, timeout і квитанції.
- Зовнішній per-user build cache та ZIP із SHA-256 маніфестом.
- Виключення секретів, приватних ключів, поширених кешів і захист від path traversal.

## Перший безпечний цикл

Почніть з `inspect`, щоб побачити проєкт і знайдені toolchain без запуску команд збирання. `init` створює початковий `builder-upt.json`; перед виконанням відкрийте його та перевірте ціль, рівень зрілості й кожну команду. `plan` друкує детермінований план і виявляє цикли або некоректні залежності. Лише після рев'ю використовуйте `build`. `package` створює переносимий ZIP із manifest і контрольними сумами кожного включеного файла.

1. Запустіть `inspect` і перегляньте знайдений toolchain.
2. Створіть manifest через `init` і перевірте його вручну.
3. Перегляньте граф залежностей і план команд через `plan`.
4. Підтвердьте запуск локальних команд через `build`.
5. Перевірте квитанцію та лише тоді створюйте ZIP-пакет.

## Встановлення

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

## Команди CLI

~~~sh
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest
~~~

Прапорець `--yes` є явним підтвердженням виконання локальних build-команд. Не додавайте його до автоматичного сценарію без окремої політики дозволу.

## Архітектура

Builder-UPT не містить власного компілятора й не приховує команди проєкту. Він визначає типові маркери проєкту, формує початковий manifest і використовує встановлені системні toolchain. Planner перевіряє граф залежностей до запуску. Executor передає команду як масив аргументів, не запускає shell за замовчуванням, очищує небезпечні environment variables, застосовує timeout і формує квитанцію з exit code, часом, кінцем виводу та SHA-256 для очікуваних артефактів.

## Безпека виконання

Збирання означає виконання коду проєкту. Скрипти стороннього репозиторію можуть виконувати довільні дії, тому Builder-UPT не може зробити недовірений вихідний код безпечним. План є даними до явного підтвердження користувача; `--yes` є підтвердженням локального запуску команд. Вихід зберігається в per-user cache за межами source tree. Пакувальник відхиляє path traversal і виключає поширені секрети/кеші, але перед розповсюдженням потрібно перевірити вміст архіву.

## Зрілість і межі

Потрібен Python 3.11+; для desktop GUI потрібна підтримка Tk. CMake потрібен лише для прикладу CMake. Збирання Windows EXE/installer потребує PyInstaller та Inno Setup; рецепт включено, але його не слід вважати перевіреним Windows binary release, якщо він не був реально виконаний на Windows host. MSI/MSIX, Authenticode, macOS notarization, AppImage/DEB/RPM/Flatpak, мобільні платформи, WASM, Docker publishing, remote build agents, auto-update й package-manager publishing не реалізовані в цьому архіві.

## Перевірка релізу

Перед запуском перевіряйте manifest: ціль, команди, аргументи, робочу директорію, timeout та очікувані вихідні шляхи. Після build звірте квитанцію, exit codes і SHA-256 артефактів. Перед package перевірте, які файли потраплять до ZIP; загальний пакувальник не знає всіх приватних чи пропрієтарних домовленостей кожного проєкту. Для релізу фіксуйте точну версію toolchain і перевіряйте результат у чистому середовищі.

## Участь у розробці

Зберігайте принцип explicit execution: нові адаптери не повинні автоматично запускати shell-команди чи завантажувати залежності. Додавайте тести для валідації manifest, циклів графа, timeout, відмови команди, неповних артефактів, path traversal і виключення секретів. Уточнюйте статус реалізації, коли додаєте новий формат пакета чи signing feature. Не додавайте приватні ключі, токени, локальні build cache або двійкові файли без перевірки ліцензій.

## Документація

[Core library](builder_upt/) · [Desktop application](desktop/builder_upt.py) · [Tests](tests/) · [Examples](examples/) · [Packaging scripts](packaging/) · [Release checklist](docs/) · [License](LICENSE)

---

<p align="center"><sub>Builder-UPT 1.0.0 · Local build orchestration · Deterministic plans · Four languages</sub></p>
