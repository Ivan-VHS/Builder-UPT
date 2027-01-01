# Builder-UPT — Sovereign Roadmap 2027.1

**Локальный срез единого портфельного плана, не самостоятельная дорожная карта.**  
Канонический источник: [Reaper / SOVEREIGN-ROADMAP.md](https://github.com/Ivan-VHS/Reaper/blob/main/SOVEREIGN-ROADMAP.md)  
Машинный реестр: [sovereign-roadmap.v1.json](https://github.com/Ivan-VHS/Reaper/blob/main/sovereign-roadmap.v1.json)  
Локальная привязка: [sovereign-roadmap.binding.v1.json](sovereign-roadmap.binding.v1.json)  
Репозиторий: Ivan-VHS/Builder-UPT · SHA источника `cb5c60fa3ab946dc2e64e5469577fb77295b810a`

## Роль и ограничения

**Local build and release orchestrator**  
Toolchain discovery, project manifests, DAG planning, bounded execution, receipts and portable packages.



## Общая очередность

S0 инвентаризация → S1 Reaper semantics/toolchain → S2 безопасная автоматизация → S3 OS/hardware → S4 research/workbenches → S5 engine/game → S6 release/independent verification.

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

## Правило завершения

Статус verified требует реализации на точном commit, свежих успешных обязательных checks и artifact/test evidence с SHA-256. Пропуск, неизвестность или устаревшее подтверждение блокируют продвижение. Менять приоритеты, зависимости и объём можно только в каноническом реестре Reaper.
