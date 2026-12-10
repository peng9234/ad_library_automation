---
name: add-component
description: 按数据手册新增或更新 AD23 总库器件，准备可追溯 Spec、生成和内嵌 STEP、备份总库、通过全量审查并登记台账。
---

# 新增或更新器件

1. 在仓库根目录读取 `AGENTS.md` 和 `rules/design_standards.yaml`。用厂商手册核对准确的订货号、封装变体、手册版次、引脚表、机械尺寸和推荐焊盘图。记录 PDF 页码和适用图表，有印刷页码差异时同时记录。
2. 先编写 `components/<category>/<part_id>/spec.yaml`。逐项记录数据来源、单位、公差、坐标基准、Pin 1、特殊脚及符号到焊盘映射，严格遵守 `rules/design_standards.yaml`：原理图使用 `#FFFFB0` 淡黄实体填充、`类型` 从 16 类严格枚举选择且位号前缀与首字母一致、`规格型号` 可见、`物料编码` 可留空、`是否空贴` 默认 `"否"`、阻容电感磁珠保险丝晶振 10 类必须按统一格式填写 `参数` 明细；PCB `Mechanical 1` 默认必须留空（除非板边/开槽特例给出 `reference_outline_reason`），装配与 3D 放 `Mechanical 13`，Courtyard 放 `Mechanical 15`。推荐焊盘图优先，缺失时记录 Nominal 计算所用的标准版次、表号、输入、公差与结果。

   按 `ADR-020` 将 `symbol.name` 写成 `<型号>_<厂家简称>`（通用片式阻容豁免）。厂家简称取 `part_id` 首段并大写。型号保留 `-` 和 `.`，其余非字母数字字符按规范用 `_` 归一化。有明确封装变体时，在厂家简称前追加 `-<变体>`，并在 `part_id` 末尾反映该变体。

   按 `ADR-014` 在 Spec 中选择 `package.model3d.generator`。自第三批 `#101` 起全工作区默认强制执行以下优先级。

   - 优先使用与手册版次一致的官方或立创原厂 STEP（`external_step`）。运行 `.\.venv\Scripts\python.exe -m tools.cli align-step <spec.yaml> <vendor.step> --apply --bake`，自动搜索 24 种姿态并配准着座面和焊盘，保留 XCAF 色彩。
   - `chip`、`sot23`、`soic`、`qfp`、`qfn`、`dfn`、`pin_header` 等标准封装族沿用 `freecad_parametric` 或使用对齐后的官方 STEP。
   - 无官方 STEP 时，连接器、开关、继电器、屏蔽壳及沉板、卧贴、带插口腔体、倒角防呆、加强筋、弯折焊脚或卡扣定位柱等复杂 `family: custom` 器件必须用器件目录的 `model3d.py` 和 `model3d.generator: cadquery_script`，输出按材质分色的全特征 STEP AP214。禁止用单方块外包络或 `custom_primitives` 简化堆叠方块代替。

3. 运行 `.\.venv\Scripts\python.exe -m tools.cli validate-spec <spec.yaml>` 预检 Spec。原厂 STEP 先执行 `align-step --apply --bake` 并复核配准报告。参数化和器件脚本模型可用 `build-3d` 预检。

   CadQuery 和配准后的外部 STEP 都须经独立 FreeCAD 1.0 进程量测并复核 R4-3D-001–005。CadQuery 2.8.0 使用 `E:\` 盘项目 `.venv`，禁止向 `C:\` 安装依赖或写入大型缓存。

   运行 `.\.venv\Scripts\python.exe -m tools.cli publish <spec.yaml>` 串联 STEP 生成或读取及独立回读、写前双库 SHA-256 备份、AD23 原生建库、43 条 R1–R6 全量独立审查和 `memory/CATALOG.yaml` 台账登记。
4. 审查失败（任一 `BLOCKER > 0`）时双库与台账会自动保持写入前状态，按 `audit_report.md` 和 `overlay.png` 定位根因，必要时按 `update-memory` 沉淀 `memory/LESSONS_LEARNED.md` 与规则升级，修复后重新 `publish` 直至 `BLOCKER == 0` 且 WARNING 均已处置。
