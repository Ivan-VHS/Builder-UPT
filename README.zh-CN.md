# Builder-UPT

<p align="center"><strong>本地构建编排器 / 原生 Tk 工作台</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · LOCAL BUILD ORCHESTRATION</sub></p>

## 1. 🜏 本体契约

Builder-UPT 是本地构建编排工具：检查项目、生成确定性依赖计划、运行经明确批准的工具链命令，并使用逐文件完整性清单打包验证后的输出。

## 2. ⚔️ 主权宣言

编排器在本地运行，使用用户安装的工具链。它不是编译器，也不能使不可信的构建脚本变安全。构建命令会执行项目代码；授予执行权限前应检查生成的 manifest 和 plan。文档化的本地流程不需要云服务。

## 3. 🩸 血契规范

- 先 inspect，再 plan，最后才 execute。
- 构建命令以 argv 数组传递；默认禁用 shell。
- 执行必须显式批准并设置 timeout。
- 保留命令回执和产物哈希。
- 打包器阻止路径遍历并排除常见秘密/缓存。

## 4. 🔮 Ω 阶段路线图

当前：原生 Python/Tk 桌面界面、CLI、项目检查、确定性依赖规划器、受保护的本地执行器、执行回执和带 SHA-256 manifest 的 ZIP 打包。下一阶段：更多适配器、更强可复现性和平台打包测试。Ω：形成从项目发现到验证包的可移植 build ledger，并记录工具链来源和可重放回执。

## 5. ⚙️ 自举链

需要 Python 3.11+ 和 Tk。将包安装在 virtual environment；项目工具链（CMake、Cargo、.NET、Go、Python、Node、Java 或 Make）需单独安装。不宣称 C89 种子编译器或无依赖原生构建器。

~~~sh
python -m pip install ".[test]"
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest

# 从当前仓库自构建 Builder-UPT
builder-upt plan .
builder-upt build . --yes
~~~

自构建清单为 `builder-upt.json`，JSON Schema 位于 `schemas/builder-upt.project.v1.schema.json`。`test` extra 会安装 pytest；确认执行前请先审阅 plan。

## 6. 🛡️ 威胁模型矩阵

| 威胁面 | 控制 / 响应 | 边界 |
|---|---|---|
| 不可信构建脚本 | 审查计划；明确批准；默认禁用 shell。 | 本地 executor 不是沙箱。 |
| 依赖图循环 / 缺失边 | 执行前验证 ID、依赖、重复项和循环。 | Planner 的正确性受 manifest schema 限制。 |
| 路径遍历 / 秘密泄漏 | 规范化路径；排除常见秘密/缓存；对包文件计算哈希。 | 分发前检查归档内容。 |
| 产物不完整或过期 | 验证声明输出并记录 exit code/checksum 回执。 | 命令退出码本身不能证明包适用。 |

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
