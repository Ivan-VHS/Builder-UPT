<div align="center">
<img src="BUILDER_UPT_PIPELINE.svg" alt="Builder-UPT 构建与发布流水线" width="100%" />
<p><img src="docs/screenshots/Builder-UPT-1.1.0-GUI.png" alt="Builder-UPT 1.1.0 桌面工作台" width="100%" /></p>

# Builder-UPT 1.1.0 — 本地构建与发布编排工具

**发现工具链、规划可复现构建、验证产物，并打包便携式发行版。**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Version-1.1.0-171717?style=for-the-badge" alt="版本 1.1.0" />
<img src="https://img.shields.io/badge/Runtime-Reaper%20%28.rpr%29-f0c94a?style=for-the-badge" alt="Reaper source runtime" />
<img src="https://img.shields.io/badge/Interface-Desktop%20%2B%20CLI-171717?style=for-the-badge" alt="桌面与 CLI" />
<img src="https://img.shields.io/badge/README-4_languages-f0c94a?style=for-the-badge" alt="四种语言" />
</div>

Builder-UPT 是一套本地构建与发布工作台。Tk 桌面界面和 CLI 使用相同的发现、规划、安全、执行、回执与打包模块。项目清单定义构建路径；每个阶段均可审查、限制和验证。

## 核心能力

- **项目发现：**识别 CMake、Cargo、.NET、Go、Python、Node、Java 和 Make 项目。
- **工具链清点：**检查本机可用的构建工具。
- **声明式计划：**验证目标、依赖、重复 ID、缺失步骤和依赖循环。
- **受控执行：**要求明确的构建意图，直接传递参数数组，默认阻止 Shell 启动器，并为每一步设置超时。
- **执行回执：**为每一步保存有界输出以及成功/失败记录。
- **产物验证：**检查预期文件并记录 SHA-256 证据，同时防护路径穿越和符号链接逃逸。
- **便携打包：**创建包含文件清单与哈希的 ZIP，排除密钥和私钥材料，并验证最终归档。
- **共享核心：**桌面工作台和 CLI 使用相同的行为逻辑。

## 构建与发布路径

检查项目 → 初始化或审查清单 → 解析工具链 → 验证计划 → 审查执行步骤 → 在限制内运行 → 验证产物 → 打包并验证归档。

<img src="BUILDER_UPT_PIPELINE.svg" alt="构建与发布阶段" width="100%" />

## 系统要求

- `.rpr` 模块需要 Reaper CLI/runtime。
- 需要受支持的原生桌面外壳。
- 被构建项目所需的编译器或构建系统。
- 只有使用内置集成示例时才需要 CMake 3.16+ 和 C++ 编译器。

Builder-UPT 没有强制性的第三方运行时依赖。测试与打包附加项为可选。

## 安装与使用

安装测试附加项：

```sh
reaper builder_upt/__main__.rpr
```

检查项目并创建清单：

```sh
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
```

规划并审查构建：

```sh
builder-upt plan ./path/to/project
```

执行明确选定的构建：

```sh
builder-upt build ./path/to/project --yes
```

打包待发布目录并运行诊断：

```sh
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
reaper tests/application_core.rpr
```

## 安全模型

- 构建命令以参数数组执行，而不是拼接 Shell 命令字符串。
- 默认阻止 Shell 启动器。
- 每一步都有配置的超时和输出边界。
- 产物路径检查路径穿越和符号链接逃逸。
- ZIP 打包排除密钥与私钥材料，并验证归档文件清单。

计划经过审查并不意味着任意第三方构建都安全。请只在可信工作区与可信环境中运行构建。

## 文档

- [架构与实现说明](docs/)
- [项目清单示例](builder-upt.json)
- [清单 Schema](schemas/builder-upt.project.v1.schema.json)
- [安全](SECURITY.md)
- [贡献指南](CONTRIBUTING.md)
- [许可证](LICENSE)

## 项目维护者

[ Ivan-VHS ](https://github.com/Ivan-VHS)
