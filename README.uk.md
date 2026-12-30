# Builder-UPT: збирач і пакувальник проєктів на основі маніфестів

> Локальний інструмент на Python для виявлення toolchain, опису кроків збирання в маніфесті, перегляду плану виконання та створення переносних архівів релізу.

[English](README.md) · **Українська** · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

## Можливості

- Визначає поширені типи проєктів та інвентаризує доступні локальні toolchain.
- Створює початковий маніфест \`builder-upt.json\` для проєкту.
- Перевіряє маніфест цілі та виводить детермінований план збірки з урахуванням залежностей.
- Виконує переглянутий план з обмеженими аргументами команд і явним підтвердженням.
- Пакує вибраний каталог результатів у відфільтрований переносний ZIP та створює контрольні суми.
- Містить CLI та графічне робоче середовище.

## Вимоги

- Python 3.11 або новіший.
- Обов'язкових сторонніх runtime-залежностей немає.
- Необов'язково: PyInstaller 6 або новіший для пакування desktop-застосунку.

## Встановлення

З кореня репозиторію:

~~~bash
python -m pip install -e .
~~~

Пакет встановлює команду \`builder-upt\`.

## Швидкий старт

~~~sh
python -m pip install ".[test]"
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
builder-upt inspect .
~~~

Створіть початковий маніфест у каталозі проєкту:

~~~bash
builder-upt init /path/to/project
~~~

Перегляньте й відредагуйте \`builder-upt.json\` перед плануванням. Виведіть детермінований план:

~~~bash
builder-upt plan /path/to/project
~~~

Лише після перевірки маніфесту та кожної команди запускайте план з явним підтвердженням:

~~~bash
builder-upt build /path/to/project --yes
~~~

Створіть переносний архів із вибраного каталогу:

~~~bash
builder-upt package /path/to/output --output dist
~~~

## Безпека та модель виконання

Builder-UPT не вважає, що право на запуск збірки надано автоматично. Маніфест проєкту задає toolchain і масиви аргументів; план показується до виконання, а команда build вимагає \`--yes\`. Перед підтвердженням перевіряйте кожну команду та зрілість цільового артефакту. Інструменти збірки працюють із правами поточного користувача ОС, тому запускайте лише довірені маніфести.

## Конфігурація

Почніть із [builder-upt.example.json](builder-upt.example.json). Маніфест описує ідентичність і версію проєкту, цілі, залежності, назви toolchain та масиви аргументів. Якщо маніфест є частиною відтворюваного процесу збірки, зберігайте його під контролем версій.

## Desktop і пакування

Точка входу графічного застосунку — \`desktop/builder_upt.py\`. Допоміжні сценарії для переносних Windows та Unix-архівів розміщено в \`packaging/\`. Необов'язкова група \`freeze\` встановлює PyInstaller; для стандартного CLI вона не потрібна.

## Розробка

~~~bash
python -m pip install -e ".[test,freeze]"
python -m pytest

# Self-build Builder-UPT from this repository
builder-upt plan .
builder-upt build . --yes
~~~

Self-build manifest: `builder-upt.json`. JSON Schema: `schemas/builder-upt.project.v1.schema.json`. The `test` extra installs pytest; inspect the plan before confirming the build.

## 6. 🛡️ МАТРИЦЯ МОДЕЛІ ЗАГРОЗ

## Участь і ліцензія

## 7. 📐 ВЕКТОРИ ВІДПОВІДНОСТІ

Запускайте `doctor`, інспекцію проєкту, перевірки детермінованого plan, pytest і валідацію пакування. Для релізу фіксуйте ОС, версію Python, версії toolchain і точний manifest. Не заявляйте пакування всіх платформ з одного host build.

~~~sh
python -m pytest
builder-upt doctor
builder-upt inspect ./path/to/project
builder-upt plan ./path/to/project
~~~

GitHub Actions перевіряє Python 3.11, 3.12 і 3.13 на Ubuntu та Windows, включно з test extra і збиранням wheel. Це матриця CI, а не гарантія для кожного зовнішнього toolchain чи desktop host; перевіряйте точний commit.

## 8. 🗣️ ДІАЛЕКТ ПОМИЛОК

Зберігайте операцію, argv, робочу директорію, timeout, exit code, кінець виводу й checksum артефакту. Публічний інтерфейс використовує структуровані receipts; універсальний числовий діалект помилок не вигадується.

Зберігайте операцію, argv, робочу директорію, timeout, exit code, кінець виводу й checksum артефакту. Не вигадуйте стабільне сімейство кодів, якщо реалізація повертає нативні винятки.

## 9. 🧬 АЛГЕБРА ABI / ТИПІВ

`builder-upt.json` — manifest проєкту. Детермінований граф залежностей передається локальному executor, який формує command receipts і packaging manifest. Ідентичність toolchain та hashes артефактів є доказами; оркестратор не гарантує ABI-сумісності різних toolchain.

## 10. ⏳ ЧАСОВИЙ ЯКІР

- Anchor date: **2026-12-28**
- Baseline commit: `6128444cd56d6c41def2c70f2400c6384b61d3c2a9edafc7b03a13ab66ed29b0`
- Git tree object: `31483c5044171e419b2f0cd8d2c07c3cf6e78d71b92dc0187681ace25c430b3f`

Commit і Git tree ID фіксують точний базовий знімок; це нативні Git ID, а не вигаданий SHA-3 digest.

## 11. 🎭 ЕСТЕТИЧНИЙ АРХЕТИП

Dark Architect / Build Foundry: графітові панелі, точна сітка, лаконічні моноширинні command surfaces, стриманий amber-сигнал і чітке розділення inspect, plan, approved execution та package.

## 12. 🔄 СИМБІОЗ ЕКОСИСТЕМИ

Builder-UPT може оркеструвати build checks для Reaper, Pytyliki та інших проєктів. Він не володіє їхнім кодом, семантикою компілятора чи затвердженням релізу; кожен проєкт зберігає власні контракти.

## 13. 🪦 КЛАДОВИЩЕ АНТИПАТЕРНІВ

Жодного тихого виконання build. Жодного shell за замовчуванням. Жодних заяв про безпечність довільного source. Жодних прихованих завантажень залежностей. Жодного path traversal. Жодних секретів в архівах. Не заявляти, що Windows installer recipe перевірено на Linux.

## 14. 📜 ЛІЦЕНЗІЯ ЯК ЗАВІТ

MIT License. Зберігайте copyright і license notices. README не додає обмежень понад фактичні умови MIT.

## 15. ✍️ АВТОРСЬКИЙ ПІДПИС

Власник репозиторію / maintainer handle: `Ivan-VHS`. Персональний GPG fingerprint не заявляється; підписи перевіряйте через GitHub.

**Maintainer seal:** Ivan-VHS · Builder-UPT · Sovereign Edition 2027

---

<p align="center"><sub>Inspect before plan. Plan before execute. Verify before package.</sub></p>
