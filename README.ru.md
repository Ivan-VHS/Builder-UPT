# Builder-UPT

<p align="center"><strong>ЛОКАЛЬНЫЙ ОРКЕСТРАТОР СБОРКИ / НАТИВНЫЙ TK WORKBENCH</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · LOCAL BUILD ORCHESTRATION</sub></p>

## 1. 🜏 ОНТОЛОГИЧЕСКИЙ КОНТРАКТ

Builder-UPT — локальный инструмент оркестрации сборки: он инспектирует проект, формирует детерминированный план зависимостей, запускает явно подтверждённые команды toolchain и упаковывает проверенные результаты с манифестом целостности каждого файла.

## 2. ⚔️ ДЕКЛАРАЦИЯ СУВЕРЕНИТЕТА

Оркестратор работает локально и использует toolchain, установленные пользователем. Это не компилятор и он не делает недоверенные build scripts безопасными. Команды сборки исполняют код проекта; перед разрешением проверьте manifest и plan. Для документированного локального процесса облачный сервис не нужен.

## 3. 🩸 СПЕЦИФИКАЦИЯ КРОВАВОГО ПАКТА

- Сначала inspect, затем plan, и только потом execute.
- Build commands передаются как argv arrays; shell по умолчанию выключен.
- Исполнение требует явного подтверждения и ограниченного timeout.
- Сохранять receipts команд и hashes артефактов.
- Упаковщик блокирует path traversal и исключает распространённые секреты/кеши.

## 4. 🔮 ДОРОЖНАЯ КАРТА СТАДИИ Ω

Сейчас: нативная оболочка Python/Tk, CLI, инспекция проектов, детерминированный планировщик зависимостей, защищённый локальный executor, receipts и ZIP-упаковка с SHA-256 manifest. Далее: больше адаптеров, лучшая воспроизводимость и тесты платформенной упаковки. Ω: переносимый build ledger от обнаружения проекта до проверенного пакета с происхождением toolchain и повторяемыми receipts.

## 5. ⚙️ ЦЕПОЧКА САМООБРАЗОВАНИЯ

Требуются Python 3.11+ и поддержка Tk. Пакет устанавливается в virtual environment; toolchain проекта (CMake, Cargo, .NET, Go, Python, Node, Java или Make) устанавливается отдельно. C89 seed-компилятор или нативный builder без зависимостей не заявляется.

~~~sh
python -m pip install ".[test]"
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest

# Self-build Builder-UPT from this repository
builder-upt plan .
builder-upt build . --yes
~~~

Self-build manifest: `builder-upt.json`. JSON Schema: `schemas/builder-upt.project.v1.schema.json`. Extra `test` устанавливает pytest; перед подтверждением обязательно просмотрите plan.

## 6. 🛡️ МАТРИЦА МОДЕЛИ УГРОЗ

| Поверхность угрозы | Контроль / реакция | Граница |
|---|---|---|
| Недоверенный build script | Изучить plan; требовать явное подтверждение; shell по умолчанию выключен. | Локальный executor не является sandbox. |
| Цикл/отсутствующая зависимость | Проверять ID, зависимости, дубликаты и циклы до исполнения. | Корректность planner ограничена схемой manifest. |
| Path traversal / утечка секретов | Нормализовать пути; исключать типичные секреты/кеши; хешировать файлы пакета. | Перед распространением проверить архив. |
| Частичный или устаревший артефакт | Проверять объявленные выходы и сохранять exit code/checksum receipts. | Один exit code не доказывает пригодность пакета. |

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
