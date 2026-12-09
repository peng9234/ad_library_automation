# Altium Designer 元器件库自动化

以数据手册为依据维护通用 AD23 单一总库。每个器件的原理图符号、PCB 封装和内嵌 STEP 模型均从可追溯的 Spec 生成，并通过独立审查。

## 目录

| 路径 | 用途 |
| --- | --- |
| `datasheets/` | 新增器件使用的数据手册 |
| `components/<category>/<part_id>/` | 器件 Spec 和审查证据 |
| `library/` | 目标总库 `Common.SchLib`、`Common.PcbLib`，以及 STEP 源文件和滚动备份 |
| `rules/` | 机器可读的设计规范和 R1–R6 审查规则 |
| `memory/` | 工程目标、架构决策、器件台账和复盘 |
| `.agents/` | 常驻规则和工作区作业技能 |
| `tools/`、`tests/` | Python 配置加载、环境诊断和基础测试 |

## 环境与快速开始

使用 Windows、Altium Designer 23、FreeCAD 1.0 和 Python 3.11 或更高版本。项目虚拟环境和 FreeCAD 自带 Python 分别用于自动化工具和 STEP 生成。默认安装位置及环境变量覆盖见 [设计规范](rules/design_standards.yaml)。

在仓库根目录运行以下命令。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m tools.cli info
.\.venv\Scripts\python.exe -m tools.cli check-env
.\.venv\Scripts\python.exe -m pytest
```

`python -m tools.cli audit <spec.yaml> --backup-dir <batch_dir>` 独立读取已保存的双库。可用 `--schlib`、`--pcblib` 指定候选文件，用 `--output-dir` 指定证据目录。缺少可校验的写入前批次时，R6 判定为失败。

`python -m tools.cli publish <spec.yaml> --timeout 120` 在隔离目录中生成 STEP 和候选双库并执行 43 条规则。审查通过并处置全部 WARNING 后，同批提交双库、STEP 和台账。默认把报告、叠图和失败证据保留在 Spec 的 `audit/` 下。

`check-env` 校验规则文件及阈值引用，检查 AD23 可执行文件路径并运行 FreeCAD Python 的版本探针。

## 审查门禁

先完成带手册页码的 Spec。写入总库前自动备份两份库，写入后运行全量 R1–R6，包含对既有未授权修改器件的无损回归。全量审查 `BLOCKER == 0` 才能标记完成并登记台账。每个 WARNING 必须修复或留下可追溯的豁免。错误、漏检、AD23 兼容性问题和封装特例须复盘并评估规则改进。

当期范围和后续路线见 [工程目标](memory/PROJECT_GOALS.md)，现场操作约束见 [AGENTS.md](AGENTS.md)。
