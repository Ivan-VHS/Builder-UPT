# Builder-UPT 1.1.0 — 本地构建与发布编排工具

> 基于 Python 的桌面与 CLI 工具，用于发现项目工具链、规划可复现构建、审查执行步骤、验证产物并打包可移植发布版本。

[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · **简体中文**

Builder-UPT 为项目提供明确的构建清单，以及从检查到发布包的可审查路径。Tk 桌面工作台与 CLI 共用同一套发现、规划、安全、执行、凭证和打包模块。

## 核心功能

- **项目发现：** 识别常见的 CMake、Cargo、.NET、Go、Python、Node、Java 和 Make 项目。
- **工具链盘点：** 检查本机可用的构建工具。
- **声明式构建计划：** 验证目标定义、依赖关系、重复 ID、缺失步骤和依赖环。
- **受控执行：** 要求明确构建确认，直接传递参数数组，默认阻止 shell launcher，并为每一步设置超时。
- **执行凭证：** 保存有界输出以及每一步的成功/失败记录。
- **产物验证：** 检查预期文件并记录 SHA-256，同时防止路径穿越和符号链接逃逸。
- **可移植打包：** 创建带文件清单和哈希的 ZIP 分发包，排除机密/私钥，并在生成后验证归档。
- **桌面与 CLI：** Tk 工作台和 `inspect`、`plan`、`build`、`package`、`doctor` 命令使用同一核心。

## 环境要求

- Python 3.11 或更新版本。
- 桌面工作台需要 Tk 支持。
- 安装目标项目自身所需的编译器或构建系统。
- 只有构建仓库中的集成示例时才需要 CMake 3.16+ 与 C++ 编译器。

Builder-UPT 没有强制性的第三方运行时依赖。`pytest` 和 `PyInstaller` 是开发/发布附加工具。Windows 安装包构建还需要 Inno Setup 6/7。

## 安装与使用

安装项目及测试附加依赖：

```sh
python -m pip install ".[test]"
```

检查项目并创建初始清单：

```sh
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
```

审阅 `builder-upt.json` 中的目标成熟度、命令、预期产物、依赖和超时。初始目标默认为 `partial`；生成清单并不代表已授权执行。

验证计划：

```sh
builder-upt plan ./path/to/project
```

审阅计划后再执行：

```sh
builder-upt build ./path/to/project --yes
```

打包可发布目录并运行诊断：

```sh
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest
```

## 安全模型

Builder-UPT 将发现、规划、批准、执行和打包分开。生成的清单只是数据，不是运行命令的授权。命令通过显式参数数组传递；默认阻止 shell launcher；执行受到超时与输出上限约束。打包前会检查预期产物是否越出路径边界并计算哈希。归档会排除配置的机密和私钥，并在创建后进行验证。

每次构建前都应审阅清单和目标成熟度。构建成功凭证不是发布签名，也不能证明产物绝对安全。

## 文档

- [架构与实现说明](docs/)
- [项目清单示例](builder-upt.json)
- [JSON Schema](schemas/builder-upt.project.v1.schema.json)
- [贡献指南](CONTRIBUTING.md) · [安全政策](SECURITY.md) · [许可证](LICENSE)

## 搜索关键词

构建自动化工具 · Python 构建编排器 · 桌面构建管理器 · CLI 构建流水线 · CMake Cargo .NET 工具链发现 · 可复现构建 · SHA-256 产物验证 · 可移植 ZIP 发布包
