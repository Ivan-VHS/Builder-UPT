# Builder-UPT — Sovereign Roadmap 2027.1

**Срез единого портфельного плана; не самостоятельная дорожная карта.**  
Канонический источник: [Reaper / SOVEREIGN-ROADMAP.md](https://github.com/Ivan-VHS/Reaper/blob/main/SOVEREIGN-ROADMAP.md)  
Машинный реестр: [sovereign-roadmap.v1.json](https://github.com/Ivan-VHS/Reaper/blob/main/sovereign-roadmap.v1.json)  
Локальная привязка: sovereign-roadmap.binding.v1.json  
Репозиторий: Ivan-VHS/Builder-UPT · версия 2027.1

## Роль и границы

**Роль:** Local build and release orchestrator.  
**Фокус:** Toolchain discovery, project manifests, DAG planning, bounded execution, receipts and portable packages.

- Use registered argv presets; no shell strings by default.
- Require explicit approval before running project code.
- Bound timeout/output/resource use and clean up process trees.
- Verify artifact hashes; reject traversal, symlink escapes and secrets.

## Общая очередь фаз

S0 — инвентаризация и консолидация → S1 — Reaper semantics/toolchain → S2 — безопасная межрепозиторная автоматизация → S3 — OS/hardware → S4 — исследования и workbenches → S5 — game engine/game client → S6 — релизы и независимая проверка.

## Задачи этого репозитория

### BUPT-001 — Ratify build manifest and target profile contracts
Фаза: S2 · Статус: planned  
Зависимости: нет  
Приёмка: schema rejects duplicate task IDs, missing tools and cyclic dependencies

### BUPT-002 — Harden deterministic dependency planner
Фаза: S2 · Статус: planned  
Зависимости: BUPT-001  
Приёмка: stable DAG order and unsatisfied dependency report

### BUPT-003 — Bound execution through explicit argv presets and approvals
Фаза: S2 · Статус: planned  
Зависимости: BUPT-002  
Приёмка: no shell by default, timeout/output caps, cancel/cleanup and denial tests

### BUPT-004 — Verify artifact hashes and portable packaging receipts
Фаза: S6 · Статус: planned  
Зависимости: BUPT-003  
Приёмка: path/symlink/secret exclusion and archive round-trip tests

Статус verified возможен только на точном commit с реализацией, свежими успешными обязательными checks и artifact/test evidence с SHA-256. Локальный файл — генерируемый срез; порядок меняется только в каноническом Reaper JSON.
