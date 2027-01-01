# DAK appearance adapter — Ivan-VHS/Builder-UPT

Scope: build workspace, artifact catalogue, job status and diagnostics panels.

A prepared-opt-in adapter adds Signal Gold, Ivory and Blackline design tokens for the named Builder-UPT views. Import `theme.css` and set `data-dak-theme` on the view root to adopt it. The adapter does not run builds or alter artifact provenance.

Surfaces: builder.chrome, artifact.catalog, status.dashboard, diagnostics.

Guard: Does not execute builds, alter build outputs, credentials or deployment policy.

Test: `node --test integrations/dak-appearance/adapter.test.mjs`. Canonical theme contract: https://github.com/Ivan-VHS/DAK/blob/main/distribution/dak-appearance-theme-contract.v1.json
