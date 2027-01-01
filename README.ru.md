<!-- Builder-UPT README · Русский · top-tier repository identity v1 -->
<!-- Builder-UPT / editorial README identity 2027 -->
<div align="center">
<img src="docs/brand/readme-cover-2027.svg" alt="Builder-UPT editorial identity cover" width="100%" />
<h1>Builder-UPT 1.1.0 — локальный оркестратор сборки и выпусков</h1>
<p><strong>Обнаруживайте инструментарий. Планируйте воспроизводимые сборки. Проверяйте артефакты. Пакуйте переносимые выпуски.</strong></p>
<p><a href="README.md">English</a> · <a href="README.uk.md">Українська</a> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a></p>
</div>

## Обзор

Builder-UPT — локальная среда сборки и подготовки выпусков. Настольный интерфейс и CLI используют общие модули обнаружения, планирования, безопасности, исполнения, квитанций и упаковки. Манифест проекта определяет путь сборки; каждый этап можно проверить, ограничить и подтвердить.

## Возможности оркестрации

- Обнаружение проектов CMake, Cargo, .NET, Go, Python, Node, Java и Make.
- Инвентаризация инструментария, доступного на локальной машине.
- Декларативные планы с проверкой целей, зависимостей, повторных идентификаторов, отсутствующих этапов и циклов зависимостей.
- Контролируемое исполнение с явным намерением сборки, массивами аргументов, блокировкой shell-launcher по умолчанию и тайм-аутами для каждого шага.
- Квитанции исполнения с ограниченным выводом и записями успеха/ошибки для каждого этапа.
- Проверка артефактов по ожидаемым файлам и свидетельствам SHA-256 с защитой от обхода путей и выхода через символические ссылки.
- Переносимая упаковка ZIP с перечнями файлов и хешами; исключение секретов/закрытых ключей и проверка архива.
- Единое ядро поведения для настольной среды и CLI.

## Процесс сборки и выпуска

```text
Изучить проект → создать или проверить манифест → обнаружить инструментарий → проверить план → изучить шаги → выполнить в заданных пределах → проверить артефакты → упаковать и проверить архив.
```

## Быстрый старт

Для модулей `.rpr` требуется CLI/runtime Reaper. Для интерфейса среды нужен поддерживаемый нативный настольный хост. Компилятор или система сборки целевого проекта должны быть доступны. CMake 3.16+ и C++ нужны только для включённого примера интеграции. Обязательных сторонних зависимостей времени исполнения нет.

```bash
reaper builder_upt/__main__.rpr
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
```

## Упаковка и диагностика

Упакуйте каталог для публикации и запустите диагностику:

```bash
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
reaper tests/application_core.rpr
```

## Модель безопасности

Проверенный план не гарантирует безопасность произвольной сторонней сборки. Запускайте сборки только в доверенных рабочих пространствах и средах. Команды запускаются как массивы аргументов, shell-launcher по умолчанию блокируются, шаги ограничены тайм-аутами и выводом, пути артефактов проверяются, а ZIP-упаковка исключает секреты и закрытые ключи.

## Распределение ответственности

Reaper отвечает за графы сборки, планирование, решения безопасности, квитанции исполнения и политику артефактов. Нативный адаптер процессов может запускать утверждённый инструментарий только через ограниченные массивы аргументов. Настольный интерфейс и CLI используют общие модули поведения.

## Документация

- [Architecture and implementation notes](docs/)
- [Project manifest example](config/builder-upt.json)
- [Manifest schema](config/schemas/builder-upt.project.v1.schema.json)
- [Security](docs/SECURITY.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## Проверка

The CLI and desktop workbench share the same discovery, planning, safety and execution modules. Run the diagnostics command above after packaging to inspect the local toolchain and environment.

## Участие и лицензия

Contributions should preserve bounded execution, explicit build intent and artifact-verification rules. See [CONTRIBUTING.md](docs/CONTRIBUTING.md), [SECURITY.md](docs/SECURITY.md) and [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). A reviewed build plan is not a security guarantee for arbitrary third-party build scripts.</sub>

## Визуальная айдентика и доказательства

Обложка — бренд-материал, а не скриншот запущенной build-консоли. Иллюстрация конвейера объясняет модель оркестрации, но не доказывает, что сборка запускалась или артефакт прошёл проверку. Настоящий кадр должен указывать версию Builder-UPT, коммит, манифест проекта, выбранный toolchain и квитанцию выполнения. Перед публикацией скрывайте секреты и локальные пути. Проверенный план не гарантирует безопасность произвольных сторонних скриптов.

---

> 工欲善其事，必先利其器。
