<!-- Builder-UPT README · 简体中文 · top-tier repository identity v1 -->
<div align="center">
<img src="config/BUILDER_UPT_PIPELINE.svg" alt="Builder-UPT build and release pipeline" width="100%" />
<img src="docs/screenshots/Builder-UPT-1.1.0-GUI.png" alt="Builder-UPT 1.1.0 desktop workbench" width="100%" />

# Builder-UPT 1.1.0 — 本地构建与发布编排器

**发现工具链，规划可复现构建，验证产物，打包便携式发布版本。**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Version-1.1.0-171717?style=for-the-badge" alt="Version 1.1.0" />
<img src="https://img.shields.io/badge/Runtime-Reaper%20%28.rpr%29-d4af37?style=for-the-badge" alt="Reaper source runtime" />
<img src="https://img.shields.io/badge/Interface-Desktop%20%2B%20CLI-171717?style=for-the-badge" alt="Desktop and CLI" />
</div>

## 项目概览

Builder-UPT 是本地构建与发布工作台。桌面界面和 CLI 共用发现、规划、安全、执行、回执与打包模块。项目清单定义构建路径；每个阶段都可审查、设定边界并验证。

## 编排能力

- 发现 CMake、Cargo、.NET、Go、Python、Node、Java 和 Make 项目。
- 盘点本机可用的构建工具链。
- 声明式计划：验证目标、依赖、重复 ID、缺失步骤和依赖环。
- 受审查的执行：要求明确构建意图，使用参数数组，默认阻止 shell 启动器，并对每步设置超时。
- 执行回执：为每个步骤保存受限输出和成功/失败记录。
- 产物验证：检查预期文件并记录 SHA-256 证据，同时防范路径遍历和符号链接逃逸。
- 便携式 ZIP 打包：生成文件清单和哈希，排除机密/私钥并验证归档。
- 桌面工作台与 CLI 共用同一行为核心。

## 构建与发布流程

```text
检查项目 → 初始化或审查清单 → 解析工具链 → 验证计划 → 审查执行步骤 → 在限制内运行 → 验证产物 → 打包并验证归档。
```

## 快速开始

运行 `.rpr` 模块需要 Reaper CLI/runtime。工作台 UI 需要受支持的原生桌面宿主。目标项目所需的编译器或构建系统必须可用。CMake 3.16+ 和 C++ 编译器仅用于附带的集成示例。无需强制第三方运行时依赖。

```bash
reaper builder_upt/__main__.rpr
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
```

## 打包与诊断

打包可发布目录并运行诊断：

```bash
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
reaper tests/application_core.rpr
```

## 安全模型

经过审查的计划并不能保证任意第三方构建都是安全的。只应在可信的工作区和环境中运行构建。命令以参数数组启动，默认阻止 shell 启动器，每步都有超时和输出限制，产物路径会被检查，ZIP 打包会排除机密与私钥材料。

## 架构职责

Reaper 负责构建图、规划、安全决策、执行回执和产物策略。原生进程适配器只能通过受限参数数组启动获批准的工具链。桌面与 CLI 使用共享行为模块。

## 文档

- [Architecture and implementation notes](docs/)
- [Project manifest example](config/builder-upt.json)
- [Manifest schema](config/schemas/builder-upt.project.v1.schema.json)
- [Security](docs/SECURITY.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## 验证

The CLI and desktop workbench share the same discovery, planning, safety and execution modules. Run the diagnostics command above after packaging to inspect the local toolchain and environment.

## 参与贡献与许可

Contributions should preserve bounded execution, explicit build intent and artifact-verification rules. See [CONTRIBUTING.md](docs/CONTRIBUTING.md), [SECURITY.md](docs/SECURITY.md) and [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). A reviewed build plan is not a security guarantee for arbitrary third-party build scripts.</sub>
