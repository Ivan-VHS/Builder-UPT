# Builder-UPT 1.0.0

**本地项目构建工作台：检查 → 规划 → 构建 → 验证 → 打包。**

<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)</p>

## 项目概览

Builder-UPT 编排本机已安装的编译器和构建系统，并生成可移植项目归档。它提供原生桌面 Workbench 和 CLI、确定性的依赖感知构建规划器、manifest 契约、需明确批准的本地命令执行、结构化回执、声明产物验证以及 SHA-256 打包清单。Builder-UPT 是构建编排器，而不是编译器；它使用用户自行安装的工具链。

## 核心能力

- 原生 Python/Tk 桌面 GUI，不使用 HTML/CSS 前端。
- CLI 命令：`init`、`inspect`、`plan`、`build`、`package`、`doctor`。
- 识别 CMake、Cargo、.NET、Go、Python、Node、Java 和 Make 项目。
- 工具链清单和版本探测。
- 确定性构建依赖图；检测重复 ID、缺失依赖和循环。
- 本地 executor 使用参数数组，默认禁用 shell，支持显式确认、超时和执行回执。
- 外部 per-user 构建缓存；ZIP 包含逐文件 SHA-256 manifest。
- 排除秘密、私钥和常见缓存，并防止路径遍历。

## 首次安全工作流程

先运行 `inspect`，查看项目和发现的工具链，不执行构建命令。`init` 创建初始 `builder-upt.json`；运行前打开该文件，检查目标、成熟度和每条命令。`plan` 输出确定性计划，并发现循环或无效依赖。只有审查计划后才运行 `build`。`package` 创建包含 manifest 和逐文件校验和的可移植 ZIP。

1. 运行 `inspect` 并查看发现的工具链。
2. 使用 `init` 创建 manifest，并手动检查。
3. 通过 `plan` 检查依赖图和命令计划。
4. 通过 `build` 明确批准运行本地命令。
5. 检查回执后再创建 ZIP 包。

## 安装

**Windows PowerShell**
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install .
builder-upt --version
```
**Linux/macOS**
```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
builder-upt --version
```

Python 3.11+ is required. The desktop app needs Tk support. No third-party Python runtime dependencies are required; pytest is needed only for tests.

## CLI 命令

~~~sh
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest
~~~

`--yes` 表示明确批准执行本地构建命令。未经单独授权策略，不要在自动化流程中加入此标记。

## 架构

Builder-UPT 不包含自有编译器，也不会隐藏项目命令。它识别常见项目标记，生成初始 manifest，并调用本机已安装的工具链。Planner 在执行前处理依赖图并检查其正确性。Executor 以参数数组传递命令，默认不启用 shell，清理不安全的环境变量，应用超时，并生成包含退出码、耗时、输出尾部和预期产物 SHA-256 的回执。

## 执行安全

构建意味着执行项目代码。第三方仓库中的构建脚本可能执行任意操作，因此 Builder-UPT 无法将不可信源码变为无害代码。计划在用户明确批准前只是数据；`--yes` 表示用户授权在本机执行命令。输出保存在 source tree 之外的 per-user 缓存中。打包器拒绝路径遍历并排除常见秘密/缓存，但分发前仍必须检查归档内容。

## 成熟度与边界

需要 Python 3.11+；桌面 GUI 需要 Tk。CMake 仅用于示例项目。构建 Windows EXE/installer 需要 PyInstaller 和 Inno Setup；仓库包含配方，但除非在 Windows 主机上实际执行并验证，否则不能视为已测试的 Windows 二进制发行版。MSI/MSIX、Authenticode 签名、macOS notarization、AppImage/DEB/RPM/Flatpak、移动平台、WASM、Docker 发布、远程构建代理、自动更新和 package manager 发布尚未实现。

## 发布验证

运行前审查 manifest：目标、命令、参数、工作目录、超时和预期输出路径。构建后检查回执、退出码和产物 SHA-256。打包前确认哪些文件会进入 ZIP；通用打包器无法了解每个项目的所有私有或专有文件约定。发布时记录确切工具链版本，并在干净环境中验证。

## 参与贡献

保持显式执行原则：新适配器不得自动执行 shell 命令或下载依赖。为 manifest 验证、依赖图循环、超时、命令失败、产物缺失、路径遍历和秘密排除添加测试。新增 package format 或签名能力时，必须明确标注实现状态。不要提交私钥、令牌、本地构建缓存或未经许可证检查的用户二进制文件。

## 文档导航

[核心库](builder_upt/) · [桌面应用](desktop/builder_upt.py) · [测试](tests/) · [示例](examples/) · [打包脚本](packaging/) · [发布清单](docs/) · [许可证](LICENSE)

---

<p align="center"><sub>Builder-UPT 1.0.0 · Local build orchestration · Deterministic plans · Four languages</sub></p>
