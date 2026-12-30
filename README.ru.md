# Builder-UPT: сборщик и упаковщик проектов на основе манифестов

> Локальный инструмент на Python для обнаружения toolchain, описания шагов сборки в манифесте, просмотра плана выполнения и создания переносимых архивов релиза.

[English](README.md) · [Українська](README.uk.md) · **Русский** · [简体中文](README.zh-CN.md)

## Возможности

- Определяет распространённые типы проектов и инвентаризирует доступные локальные toolchain.
- Создаёт стартовый манифест \`builder-upt.json\` для проекта.
- Проверяет ограниченный JSON-манифест, строит стабильный граф зависимостей за O(V+E) и добавляет SHA-256 fingerprint плана.
- Выполняет рассмотренный план с ограниченным окружением процессов, блокировкой каталога сборки, очисткой устаревших выходов, ограниченными аргументами и явным подтверждением.
- Упаковывает выбранный каталог в проверяемый ZIP с ограничениями размера/путей, файловыми хешами и рекурсивными контрольными суммами; поддерживает воспроизводимый режим ZIP.
- Включает CLI и графическую рабочую среду.

## Требования

- Python 3.11 или новее.
- Обязательных сторонних runtime-зависимостей нет.
- Необязательно: PyInstaller 6 или новее для упаковки desktop-приложения.

## Установка

Из корня репозитория:

~~~bash
python -m pip install -e .
~~~

Пакет устанавливает команду \`builder-upt\`.

## Быстрый старт

~~~sh
python -m pip install ".[test]"
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64 --reproducible
builder-upt verify --package ./dist/MyApp.zip
builder-upt verify --checksums ./dist
builder-upt verify --receipt ./path/to/builder-upt-receipt.json
builder-upt doctor
builder-upt inspect .
~~~

Создайте стартовый манифест в каталоге проекта:

~~~bash
builder-upt init /path/to/project
~~~

Просмотрите и отредактируйте \`builder-upt.json\` перед планированием. Выведите детерминированный план:

~~~bash
builder-upt plan /path/to/project
~~~

Только после проверки манифеста и каждой команды запускайте план с явным подтверждением:

~~~bash
builder-upt build /path/to/project --yes
~~~

Создайте переносимый архив из выбранного каталога:

~~~bash
builder-upt package /path/to/output --output dist
~~~

## Безопасность и модель выполнения

Builder-UPT не предполагает, что разрешение на запуск сборки дано автоматически. Манифест проекта задаёт toolchain и массивы аргументов; план показывается до выполнения, а команда build требует \`--yes\`. Перед подтверждением проверьте каждую команду и зрелость целевого артефакта. Инструменты сборки работают с правами текущего пользователя ОС, поэтому запускайте только доверенные манифесты.

## Конфигурация

Начните с [builder-upt.example.json](builder-upt.example.json). Манифест описывает идентичность и версию проекта, цели, зависимости, имена toolchain и массивы аргументов. Если манифест является частью воспроизводимого процесса сборки, храните его под контролем версий.

## Desktop и упаковка

Точка входа графического приложения — \`desktop/builder_upt.py\`. Вспомогательные сценарии для переносимых Windows- и Unix-архивов находятся в \`packaging/\`. Необязательная группа \`freeze\` устанавливает PyInstaller; для стандартного CLI она не нужна.

## Разработка

~~~bash
python -m pip install -e ".[test,freeze]"
python -m pytest

# Self-build Builder-UPT from this repository
builder-upt plan .
builder-upt build . --yes
~~~

Self-build manifest: `builder-upt.json`. JSON Schema: `schemas/builder-upt.project.v1.schema.json`. Extra `test` устанавливает pytest; перед подтверждением обязательно просмотрите plan.

## 6. 🛡️ МАТРИЦА МОДЕЛИ УГРОЗ

## Участие и лицензия

## 7. 📐 ВЕКТОРЫ СООТВЕТСТВИЯ

Запускайте `doctor`, инспекцию проекта, проверки детерминированного plan, pytest и валидацию упаковки. Для релиза фиксируйте ОС, версию Python, версии toolchain и точный manifest. Не заявляйте упаковку всех платформ из одного host build.

~~~sh
python -m pytest
builder-upt doctor
builder-upt inspect ./path/to/project
builder-upt plan ./path/to/project
~~~

GitHub Actions проверяет Python 3.11, 3.12 и 3.13 на Ubuntu и Windows, включая test extra и сборку wheel. Это матрица CI, а не гарантия для каждого внешнего toolchain или desktop host; проверяйте точный commit.

## 8. 🗣️ ДИАЛЕКТ ОШИБОК

Сохраняйте операцию, argv, рабочую директорию, timeout, exit code, конец вывода и checksum артефакта. Публичный интерфейс использует структурированные receipts; универсальный числовой диалект ошибок не придумывается.

Сохраняйте операцию, argv, рабочую директорию, timeout, exit code, конец вывода и checksum артефакта. Не придумывайте семейство стабильных кодов, если реализация возвращает нативные исключения.

## 9. 🧬 АЛГЕБРА ABI / ТИПОВ

`builder-upt.json` — manifest проекта. Детерминированный граф зависимостей передаётся локальному executor, который создаёт command receipts и packaging manifest. Идентичность toolchain и hashes артефактов — свидетельства; оркестратор не гарантирует ABI-совместимость разных toolchain.

## 10. ⏳ ВРЕМЕННОЙ ЯКОРЬ

- Anchor date: **2026-12-28**
- Baseline commit: `6128444cd56d6c41def2c70f2400c6384b61d3c2a9edafc7b03a13ab66ed29b0`
- Git tree object: `31483c5044171e419b2f0cd8d2c07c3cf6e78d71b92dc0187681ace25c430b3f`

Commit и Git tree ID фиксируют точный базовый снимок; это нативные Git ID, а не выдуманный SHA-3 digest.

## 11. 🎭 ЭСТЕТИЧЕСКИЙ АРХЕТИП

Dark Architect / Build Foundry: графитовые панели, точная сетка, лаконичные моноширинные command surfaces, сдержанный amber-сигнал и ясное разделение inspect, plan, approved execution и package.

## 12. 🔄 СИМБИОЗ ЭКОСИСТЕМЫ

Builder-UPT может оркестрировать build checks для Reaper, Pytyliki и других проектов. Он не владеет их исходниками, семантикой компилятора или утверждением релиза; каждый проект сохраняет свои контракты.

## 13. 🪦 КЛАДБИЩЕ АНТИПАТТЕРНОВ

Никакого тихого запуска build. Никакого shell по умолчанию. Никаких заявлений о безопасности произвольного source. Никаких скрытых загрузок зависимостей. Никакого path traversal. Никаких секретов в архивах. Не заявлять, что Windows installer recipe проверен на Linux.

## 14. 📜 ЛИЦЕНЗИЯ КАК ЗАВЕТ

MIT License. Сохраняйте copyright и license notices. README не добавляет ограничений сверх фактических условий MIT.

## 15. ✍️ АВТОРСКАЯ ПОДПИСЬ

Владелец репозитория / maintainer handle: `Ivan-VHS`. Персональный GPG fingerprint не заявляется; подписи проверяйте по GitHub.

**Maintainer seal:** Ivan-VHS · Builder-UPT · Sovereign Edition 2027

---

<p align="center"><sub>Inspect before plan. Plan before execute. Verify before package.</sub></p>


## Доказательства сборки и независимая проверка

Каждый запуск записывает receipt с уникальным ID, SHA-256 fingerprint проверенного плана, статусами шагов и хешами новых артефактов. До выполнения шага ожидаемые выходные файлы удаляются, поэтому артефакт от прошлого запуска не может выдать себя за результат текущего. SHA-256 receipt обнаруживает случайное повреждение, но не является цифровой подписью.

Независимая проверка receipt и реальных байтов артефактов:

```sh
builder-upt verify --receipt ./build-output/builder-upt-receipt.json
```

Проверка ZIP по встроенному списку файлов и SHA-256:

```sh
builder-upt verify --package ./dist/MyApp.zip
```

Проверка рекурсивного `SHA256SUMS.txt`:

```sh
builder-upt verify --checksums ./dist
```

Флаг `--reproducible` нормализует ZIP timestamps и исключает время упаковки из manifest. Он обеспечивает повторяемость ZIP при одинаковых байтах файлов и метаданных, но не доказывает побитовую воспроизводимость самой компиляции на разных хостах.

Локальный исполнитель не является sandbox: доверяйте исходному коду и manifest, используйте минимальные права ОС или отдельный изолированный worker для недоверенных проектов.
