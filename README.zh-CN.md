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

~~~sh
python -m pip install ".[test]"
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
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

# 从当前仓库自构建 Builder-UPT
builder-upt plan .
builder-upt build . --yes
~~~

自构建清单为 `builder-upt.json`，JSON Schema 位于 `schemas/builder-upt.project.v1.schema.json`。`test` extra 会安装 pytest；确认执行前请先审阅 plan。

## 6. 🛡️ 威胁模型矩阵

## 参与和许可证

## 7. 📐 一致性向量

运行 `doctor`、项目检查、确定性 plan 检查、pytest 和打包验证。发布时记录操作系统、Python 版本、工具链版本和确切 manifest。不要声称单一主机构建已完成所有平台打包。

~~~sh
python -m pytest
builder-upt doctor
builder-upt inspect ./path/to/project
builder-upt plan ./path/to/project
~~~

GitHub Actions 会在 Ubuntu 和 Windows 上针对 Python 3.11、3.12、3.13 运行测试并构建 wheel，同时验证 test extra。这是 CI 覆盖矩阵，不代表所有外部 toolchain 或桌面主机均已验证；请检查对应 commit 的 CI。

## 8. 🗣️ 错误方言

保留操作、argv、工作目录、timeout、退出码、输出尾部和产物 checksum。公共接口使用结构化回执；不虚构通用数字错误体系。

保留操作、argv、工作目录、超时、退出码、输出尾部和产物 checksum。若实现使用原生异常，不要虚构稳定错误代码体系。

## 9. 🧬 ABI / 类型代数

`builder-upt.json` 是项目 manifest。确定性依赖图交给本地 executor，生成 command receipts 和 packaging manifest。工具链身份与产物 checksum 是证据；编排器不保证不同工具链之间的 ABI 兼容性。

## 10. ⏳ 时间锚点

- Anchor date: **2026-12-28**
- Baseline commit: `6128444cd56d6c41def2c70f2400c6384b61d3c2a9edafc7b03a13ab66ed29b0`
- Git tree object: `31483c5044171e419b2f0cd8d2c07c3cf6e78d71b92dc0187681ace25c430b3f`

Commit 和 Git tree ID 标识精确基线快照，是原生 Git 对象 ID，不是虚构的 SHA-3 摘要。

## 11. 🎭 美学原型

Dark Architect / Build Foundry：石墨面板、精确网格、简洁等宽命令区域、克制的琥珀色信号，并清楚区分 inspect、plan、approved execution 和 package。

## 12. 🔄 生态共生

Builder-UPT 可为 Reaper、Pytyliki 等项目编排构建检查，但不拥有它们的源码、编译器语义或发布批准；每个项目保留自己的契约。

## 13. 🪦 反模式墓园

不允许静默执行构建。不默认启用 shell。不宣称任意源码安全。不隐式下载依赖。不允许路径遍历。归档中不含秘密。不宣称 Windows installer 配方已在 Linux 上验证。

## 14. 📜 许可证即契约

MIT License。保留版权和许可证声明。本 README 不增加超出实际 MIT 条款的限制。

## 15. ✍️ 作者签名

仓库所有者 / 维护者标识：`Ivan-VHS`。本文不声明个人 GPG 指纹；请通过 GitHub 元数据核验签名。

**Maintainer seal:** Ivan-VHS · Builder-UPT · Sovereign Edition 2027

---

<p align="center"><sub>Inspect before plan. Plan before execute. Verify before package.</sub></p>
