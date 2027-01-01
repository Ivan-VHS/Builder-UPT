# Builder-UPT — Sovereign Roadmap 2027.1

**Локальный срез единого портфельного плана; не самостоятельная дорожная карта.**  
Канонический источник: [Reaper / SOVEREIGN-ROADMAP.md](https://github.com/Ivan-VHS/Reaper/blob/main/SOVEREIGN-ROADMAP.md)  
Машинный реестр: [sovereign-roadmap.v1.json](https://github.com/Ivan-VHS/Reaper/blob/main/sovereign-roadmap.v1.json)  
Локальная привязка: [sovereign-roadmap.binding.v1.json](sovereign-roadmap.binding.v1.json)  
Репозиторий: Ivan-VHS/Builder-UPT · SHA источника `c34b5f187a8f27f731089bf490698934e52e8b80`

## Роль и границы

**Local build and release orchestrator**  
Toolchain discovery, project manifests, DAG planning, bounded execution, receipts and portable packages.



## Единый порядок фаз

S0 — инвентаризация → S1 — Reaper semantics/toolchain → S2 — безопасная автоматизация и SVG quality gate → S3 — OS/hardware evidence → S4 — research/workbenches → S5 — game engine/game → S6 — releases/independent verification.

## Задачи владельца

### BUPT-001 — Ratify build manifest and target profile contracts
**Фаза:** S2 · **Статус:** planned · **Риск:** medium  
**Зависимости:** нет  
**Приёмка:** schema rejects duplicate task IDs, missing tools and cyclic dependencies

### BUPT-002 — Harden deterministic dependency planner
**Фаза:** S2 · **Статус:** planned · **Риск:** medium  
**Зависимости:** BUPT-001  
**Приёмка:** stable DAG order and unsatisfied dependency report

### BUPT-003 — Bound execution through explicit argv presets and approvals
**Фаза:** S2 · **Статус:** planned · **Риск:** medium  
**Зависимости:** BUPT-002  
**Приёмка:** no shell by default, timeout/output caps, cancel/cleanup and denial tests

### BUPT-004 — Verify artifact hashes and portable packaging receipts
**Фаза:** S6 · **Статус:** planned · **Риск:** medium  
**Зависимости:** BUPT-003  
**Приёмка:** path/symlink/secret exclusion and archive round-trip tests

### BUPT-005 — Orchestrate reproducible HopeYouRise Studio editor and Zig toolchain release profiles
**Фаза:** S6 · **Статус:** planned · **Риск:** medium  
**Зависимости:** BUPT-001, BUPT-003, HYR-006  
**Приёмка:** C17 configure/build/full CTest, .NET 10 restore/build/publish, native bridge ABI match and clean-runner load, pinned Zig fmt/test, per-target status, tool versions, workflow IDs and SHA-256 artifact manifest are recorded on one tested commit; unsupported Windows/macOS targets are marked unconfigured, not passed

## Глобальное правило SVG

Каждый SVG во всех репозиториях должен быть не менее 209920 байт (205 × 1024). Файл остаётся валидным, визуальный результат и доступность сохраняются; увеличивать размер бессмысленным padding запрещено. Проверку и критерии ведёт RPR-014 в каноническом реестре.

## Завершение

verified требует реализации на точном commit, свежих обязательных checks и artifact/test evidence с SHA-256. Отсутствующие, пропущенные или устаревшие проверки не считаются PASS. Приоритеты, зависимости и статус меняются только в каноническом реестре Reaper.
