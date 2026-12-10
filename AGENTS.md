# 元器件库工作区指南

Antigravity 和 Codex 均以本文件作为仓库级操作指南。

## 工程永久目标

建立通用的 Altium Designer 23 单一总库 `library/Common.SchLib` 和 `library/Common.PcbLib`，在封装中内嵌与数据手册一致的 3D STEP 模型。以数据手册驱动自动建库，按规则独立审查，发现问题即修复、复审并沉淀长期记忆。

## 不可违背的门禁

1. 任何器件都必须先建立 `components/<category>/<part_id>/spec.yaml`。Spec 是器件数据的唯一真相源，应记录手册版次、页码、封装变体和焊盘尺寸来源。禁止跳过 Spec 直接绘制符号、封装或模型。
2. 新建或修改器件必须通过自动审查引擎的全量 R1–R6，且 `BLOCKER == 0`，才可标记完成并登记 `memory/CATALOG.yaml`。缺失结果或运行失败视为门禁未通过，WARNING 按审查流程修复或记录豁免。
3. 修改总库前必须自动将两份库作为同批次备份写入 `library/backups/`。首次建库记录空基线。写入后必须以基线执行 R6，验证所有未声明变更的既有器件无损。R6 失败时恢复两份库并复审。
4. 发现画错、漏检、AD23 兼容性问题或封装特例，必须同步更新 `memory/LESSONS_LEARNED.md`，评估 `rules/audit_rules.yaml` 和审查实现中的新增或强化规则，记录结论与验证证据。
5. 所有规范与规则变更必须同步更新 `memory/DECISIONS.md` 或 `memory/PROJECT_GOALS.md`。

6. **3D 建模选型优先级（自第三批 `#101` 起全工作区默认强制执行，`ADR-014`）**
   - 优先使用与手册版次一致的官方或立创原厂 STEP（`external_step`）。运行 `.\.venv\Scripts\python.exe -m tools.cli align-step <spec.yaml> <vendor.step> --apply --bake`，自动搜索 24 种姿态并配准着座面和焊盘，保留 XCAF 色彩。
   - `chip`、`sot23`、`soic`、`qfp`、`qfn`、`dfn`、`pin_header` 等标准封装族沿用 `freecad_parametric` 或使用对齐后的官方 STEP。
   - 无官方 STEP 时，连接器、开关、继电器、屏蔽壳及沉板、卧贴、带插口腔体、倒角防呆、加强筋、弯折焊脚或卡扣定位柱等复杂 `family: custom` 器件必须用器件目录的 `model3d.py` 和 `model3d.generator: cadquery_script`，输出按材质分色的全特征 STEP AP214。禁止用单方块外包络或 `custom_primitives` 简化堆叠方块代替。
   - CadQuery 和配准后的外部 STEP 都须经独立 FreeCAD 1.0 进程量测并复核 R4-3D-001–005。CadQuery 2.8.0 使用 `E:\` 盘项目 `.venv`，禁止向 `C:\` 安装依赖或写入大型缓存。

7. 原理图符号名 `symbol.name` / `LibReference` 必须采用 `<型号>_<厂家简称>`（通用片式阻容豁免，`ADR-020`）。保留型号中的 `-` 和 `.`，其他非字母数字字符按规范用 `_` 归一化。Spec 校验和 `R2-SCH-001` 均强制执行。

8. **无极性双脚 SMD 丝印（`ADR-022`）**。仅在 `mount_type: smd`、`dimensions.pin_count: 2` 且 `polarity_mark_required: false` 时，`C:贴片电容` 用六线左右括号 `[  ]`，其余器件用四线闭合外框。丝印与铜及阻焊开窗的名义净距至少为 0.20 mm，省去 `TopOverlay` Pin 1 圆点和 `Mechanical 13` 装配斜线。`R3-PCB-013` 核对无圆点、轮廓和阻焊避让。

## 目录地图

| 路径 | 用途 |
| --- | --- |
| `datasheets/` | 新增数据手册及来源材料 |
| `components/<category>/<part_id>/` | Spec、计算和审查证据 |
| `library/` | 单一原理图和 PCB 总库，`3d_models/` 源文件，`backups/` 滚动备份 |
| `rules/` | 设计阈值、工具路径与 R1–R6 规则 |
| `memory/` | 工程目标、架构决策、已通过器件及复盘 |
| `.agents/rules/`、`.agents/skills/` | 常驻规则与工作区技能 |
| `tools/`、`tests/` | Python 自动化入口与测试 |

优先读 [工程目标](memory/PROJECT_GOALS.md)、[架构决策](memory/DECISIONS.md)和适用的[设计规范](rules/design_standards.yaml)。既有资料可先按料号、类别或标签查询 [历史索引](Datasheet/index.json) 或 [分类速查](Datasheet/INDEX.md)，再核对索引中的实际文件。

维护 `Datasheet/` 资料时遵循 [命名规则](rules/datasheet_naming.yaml)。增删或移动资料后，在仓库根目录运行 `.\.venv\Scripts\python.exe scripts/update_datasheet_index.py` 同步索引，再运行 `.\.venv\Scripts\python.exe scripts/update_datasheet_index.py --check` 校验文件名和两份索引。

## 环境与标准命令

- AD23 为 `D:\Altium\AD23\X2.EXE`，可用 `AD23_EXECUTABLE` 覆盖。
- FreeCAD 1.0 Python 为 `C:\Program Files\FreeCAD 1.0\bin\python.exe`，可用 `FREECAD_PYTHON_EXECUTABLE` 覆盖。
- 项目解释器为 `.venv\Scripts\python.exe`，要求 Python 3.11 或更高版本。项目 `.venv` 在 `E:\` 盘，已部署 CadQuery 2.8.0。依赖、临时文件和缓存留在 `E:\` 盘，保持 `C:\` 不变。

```powershell
.\.venv\Scripts\python.exe -m tools.cli check-env
.\.venv\Scripts\python.exe -m tools.cli pdf-scan <datasheet.pdf>
.\.venv\Scripts\python.exe -m tools.cli validate-spec components\<category>\<part_id>\spec.yaml
.\.venv\Scripts\python.exe -m tools.cli align-step <spec.yaml> <vendor.step> --apply --bake
.\.venv\Scripts\python.exe -m tools.cli publish components\<category>\<part_id>\spec.yaml
.\.venv\Scripts\python.exe -m pytest -q
```

全链路工具（Phase 0–4，共 44 条 R1–R6 自动审查规则）均已落地可用，所有原理图填充色、11 项精简中文 BOM 属性（`规格型号` 可见、16 类 `类型` 与位号强绑定、10 类统一格式 `参数` 明细）及 PCB 机械层（`Mechanical 1` 默认留空、`Mechanical 13/12` 装配与 3D、`Mechanical 15/14` Courtyard）均以 [设计规范](rules/design_standards.yaml) 和 [审查规则](rules/audit_rules.yaml) 为硬门禁自动强校验。复杂外形的 CadQuery 全特征彩色 3D 建模及原厂 STEP 配准执行 [ADR-014](memory/DECISIONS.md#adr-014-cadquery-彩色全特征-3d-建模与外部-step-自动配准)。新增器件、独立审查及复盘分别按 `.agents/skills/add-component/SKILL.md`、`.agents/skills/audit-library/SKILL.md`、`.agents/skills/update-memory/SKILL.md` 执行。
