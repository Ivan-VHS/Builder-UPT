# Builder-UPT

<p align="center"><strong>ЛОКАЛЬНИЙ ОРКЕСТРАТОР ЗБИРАННЯ / НАТИВНИЙ TK WORKBENCH</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · LOCAL BUILD ORCHESTRATION</sub></p>

## 1. 🜏 ОНТОЛОГІЧНИЙ КОНТРАКТ

Builder-UPT — локальний інструмент оркестрації збирання: він інспектує проєкт, формує детермінований план залежностей, запускає явно підтверджені команди toolchain і пакує перевірені результати з маніфестом цілісності кожного файла.

## 2. ⚔️ ДЕКЛАРАЦІЯ СУВЕРЕНІТЕТУ

Оркестратор працює локально й використовує toolchain, установлені користувачем. Це не компілятор і він не робить недовірені build scripts безпечними. Команди збирання виконують код проєкту; перед дозволом перегляньте створений manifest і plan. Для задокументованого локального процесу хмарний сервіс не потрібен.

## 3. 🩸 СПЕЦИФІКАЦІЯ КРИВАВОГО ПАКТУ

- Спочатку inspect, потім plan, лише потім execute.
- Build commands передаються як argv arrays; shell за замовчуванням вимкнений.
- Виконання потребує явного підтвердження й обмеженого timeout.
- Зберігати receipts команд і hashes артефактів.
- Пакувальник блокує path traversal і виключає поширені секрети/кеші.

## 4. 🔮 ДОРОЖНЯ КАРТА СТАДІЇ Ω

Зараз: нативна Python/Tk оболонка, CLI, інспекція проєктів, детермінований планувальник залежностей, захищений локальний executor, receipts і ZIP-пакування із SHA-256 manifest. Далі: більше адаптерів, краща відтворюваність і перевірки платформного пакування. Ω: переносимий build ledger від виявлення проєкту до перевіреного пакета з походженням toolchain і повторюваними receipts.

## 5. ⚙️ ЛАНЦЮГ САМОЗАПУСКУ

Потрібні Python 3.11+ і підтримка Tk. Пакет установлюється у virtual environment; toolchain цільового проєкту (CMake, Cargo, .NET, Go, Python, Node, Java чи Make) установлюється окремо. C89 seed-компілятор або нативний builder без залежностей не заявляється.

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

Self-build manifest: `builder-upt.json`. JSON Schema: `schemas/builder-upt.project.v1.schema.json`. The `test` extra installs pytest; inspect the plan before confirming the build.

## 6. 🛡️ МАТРИЦЯ МОДЕЛІ ЗАГРОЗ

| Поверхня загрози | Контроль / реакція | Межа |
|---|---|---|
| Недовірений build script | Переглянути plan; вимагати явного підтвердження; shell вимкнений за замовчуванням. | Локальний executor не є sandbox. |
| Цикл/відсутня залежність у графі | Перевіряти ID, залежності, дублікати й цикли до виконання. | Коректність planner обмежена схемою manifest. |
| Path traversal / витік секретів | Нормалізувати шляхи; виключати типові секрети/кеші; хешувати файли пакета. | Перед розповсюдженням перевірити архів. |
| Частковий або застарілий артефакт | Перевіряти оголошені виходи й зберігати exit code/checksum receipts. | Сам exit code не доводить придатність пакета. |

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
