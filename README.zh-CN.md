# Builder-UPT：基于清单的项目构建与打包工具

> 本地 Python 工具，用于检测项目工具链、通过清单描述构建步骤、审阅执行计划并生成可移植的发布归档。

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · **简体中文**

## 功能

- 检测常见项目类型并盘点本机可用的工具链。
- 为项目创建初始 \`builder-upt.json\` 清单。
- 验证目标清单，并输出按依赖排序的确定性构建计划。
- 使用受约束的命令参数和明确确认步骤执行已审阅的计划。
- 将选定的输出目录打包为经过过滤的可移植 ZIP，并生成校验和。
- 同时提供 CLI 和桌面工作台。

## 环境要求

- Python 3.11 或更高版本。
- 没有必需的第三方运行时依赖。
- 可选：PyInstaller 6 或更高版本，用于冻结/打包桌面应用。

## 安装

在仓库根目录执行：

~~~bash
python -m pip install -e .
~~~

安装后可使用 \`builder-upt\` 命令。

## 快速开始

检查主机环境和可用工具链：

~~~bash
builder-upt doctor
builder-upt inspect .
~~~

在项目目录中创建初始清单：

~~~bash
builder-upt init /path/to/project
~~~

在规划前审阅并编辑 \`builder-upt.json\`。输出确定性构建计划：

~~~bash
builder-upt plan /path/to/project
~~~

只有在审查清单和每条命令之后，才使用明确确认执行计划：

~~~bash
builder-upt build /path/to/project --yes
~~~

将选定目录打包为可移植归档：

~~~bash
builder-upt package /path/to/output --output dist
~~~

## 安全与执行模型

Builder-UPT 不会默认为用户授予执行构建的权限。项目清单定义工具链和参数数组；系统会在执行前显示计划，而 build 命令必须带有 \`--yes\`。确认前应审阅每条命令和目标成熟度。构建工具仍以当前操作系统用户的权限运行，因此只应执行可信清单。

## 配置

请从 [builder-upt.example.json](builder-upt.example.json) 开始。清单描述项目身份、版本、目标、依赖、工具链名称和参数数组。如果清单是可复现构建流程的一部分，请将其纳入版本控制。

## 桌面版与打包

桌面应用入口为 \`desktop/builder_upt.py\`。用于创建可移植 Windows 和 Unix 归档的辅助脚本位于 \`packaging/\`。可选的 \`freeze\` extra 会安装 PyInstaller；标准 CLI 不需要它。

## 开发

~~~bash
python -m pip install -e ".[test,freeze]"
python -m pytest
~~~

GitHub Actions 会在 Ubuntu 和 Windows 上针对 Python 3.11、3.12、3.13 运行测试并构建 wheel，同时验证 test extra。这只是 CI 覆盖矩阵；请查看对应 commit 的实际检查结果，不要据此推断所有外部 toolchain 或桌面主机均已验证。

## 参与和许可证

请参阅 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)、[CONTRIBUTING.md](CONTRIBUTING.md) 和 [LICENSE](LICENSE)。
