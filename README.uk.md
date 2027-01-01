<!-- Builder-UPT README · Українська · top-tier repository identity v1 -->
<!-- Builder-UPT / editorial README identity 2027 -->
<div align="center">
<img src="docs/brand/readme-cover-2027.svg" alt="Builder-UPT editorial identity cover" width="100%" />
<h1>Builder-UPT 1.1.0 — локальний оркестратор збирання та випусків</h1>
<p><strong>Виявляйте інструментарій. Плануйте відтворювані збирання. Перевіряйте артефакти. Пакуйте переносні випуски.</strong></p>
<p><a href="README.md">English</a> · <a href="README.uk.md">Українська</a> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a></p>
</div>

## Огляд

Builder-UPT — локальне середовище збирання та підготовки випусків. Настільний інтерфейс і CLI використовують спільні модулі виявлення, планування, безпеки, виконання, квитанцій і пакування. Маніфест проєкту визначає шлях збирання; кожен етап можна переглянути, обмежити й перевірити.

## Можливості оркестрації

- Виявлення проєктів CMake, Cargo, .NET, Go, Python, Node, Java та Make.
- Інвентаризація інструментарію, доступного на локальній машині.
- Декларативні плани з перевіркою цілей, залежностей, повторних ідентифікаторів, відсутніх етапів і циклів залежностей.
- Контрольоване виконання з явним наміром збирання, масивами аргументів, блокуванням shell-launcher за замовчуванням і тайм-аутами для кожного кроку.
- Квитанції виконання з обмеженим виводом і записами успіху/помилки для кожного етапу.
- Перевірка артефактів за очікуваними файлами та доказами SHA-256 із захистом від обходу шляхів і виходу через символічні посилання.
- Переносне пакування ZIP з переліками файлів і хешами; виключення секретів/приватних ключів і перевірка архіву.
- Єдине ядро поведінки для настільного середовища та CLI.

## Процес збирання та випуску

```text
Оглянути проєкт → створити або перевірити маніфест → знайти інструментарій → перевірити план → переглянути кроки → виконати в межах лімітів → перевірити артефакти → запакувати й перевірити архів.
```

## Швидкий старт

Для модулів `.rpr` потрібен CLI/runtime Reaper. Для інтерфейсу робочого середовища потрібен підтримуваний нативний настільний хост. Компілятор або система збирання цільового проєкту мають бути доступними. CMake 3.16+ і C++ потрібні лише для прикладу інтеграції. Обов’язкових сторонніх залежностей середовища виконання немає.

```bash
reaper builder_upt/__main__.rpr
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
```

## Пакування й діагностика

Запакуйте каталог для публікації та запустіть діагностику:

```bash
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
reaper tests/application_core.rpr
```

## Модель безпеки

Перевірений план не гарантує безпечності довільного стороннього збирання. Запускайте процеси лише в довірених робочих просторах і середовищах. Команди запускаються як масиви аргументів, shell-launcher за замовчуванням заблоковані, кроки мають тайм-аути й обмежений вивід, шляхи артефактів перевіряються, а ZIP-пакування виключає секрети й приватні ключі.

## Розподіл відповідальності

Reaper відповідає за графи збирання, планування, рішення безпеки, квитанції виконання та політику артефактів. Нативний адаптер процесів запускає схвалений інструментарій лише через обмежені масиви аргументів. Настільний інтерфейс і CLI використовують спільні модулі поведінки.

## Документація

- [Architecture and implementation notes](docs/)
- [Project manifest example](config/builder-upt.json)
- [Manifest schema](config/schemas/builder-upt.project.v1.schema.json)
- [Security](docs/SECURITY.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## Перевірка

The CLI and desktop workbench share the same discovery, planning, safety and execution modules. Run the diagnostics command above after packaging to inspect the local toolchain and environment.

## Участь і ліцензія

Contributions should preserve bounded execution, explicit build intent and artifact-verification rules. See [CONTRIBUTING.md](docs/CONTRIBUTING.md), [SECURITY.md](docs/SECURITY.md) and [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). A reviewed build plan is not a security guarantee for arbitrary third-party build scripts.</sub>

## Візуальна айдентика та докази

Обкладинка — бренд-матеріал, а не скриншот запущеної build-консолі. Ілюстрація конвеєра пояснює модель оркестрації, але не доводить, що збірка виконувалася або артефакт пройшов перевірку. Справжній кадр має зазначати версію Builder-UPT, коміт, маніфест проєкту, вибраний toolchain і квитанцію виконання. Перед публікацією приховуйте секрети й локальні шляхи. Перевірений план не гарантує безпеку довільних сторонніх скриптів.

---

> 工欲善其事，必先利其器。
