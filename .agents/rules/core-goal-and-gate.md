---
trigger: always_on
---

# 永久目标与门禁

维护通用 AD23 单一总库 `library/Common.SchLib` 和 `library/Common.PcbLib`，内嵌与数据手册一致的 STEP。以数据手册驱动自动建库，以独立审查和长期记忆持续改进。

1. 先建立带手册页码、封装变体和焊盘来源的 `components/<category>/<part_id>/spec.yaml`。Spec 是器件数据唯一真相源，禁止绕过 Spec 绘制。
2. 写入前自动将两份库作同批次备份至 `library/backups/`，首次写入记录空基线。写入后全量运行 R1–R6，R6 必须验证未声明变更的既有器件无损。
3. 仅在全量审查完成且 `BLOCKER == 0` 时标记完成并登记 `memory/CATALOG.yaml`。缺失或失败的检查不能视为通过。修复失败项并全量复审，落实 WARNING 处置。
4. 每次发现画错、漏检、AD23 兼容性问题或封装特例，立即更新 `memory/LESSONS_LEARNED.md`，评估对应的规则和代码改进及回归用例。规范和规则变更同步更新 `memory/DECISIONS.md` 或 `memory/PROJECT_GOALS.md`。
5. **3D 建模选型优先级（自第三批 `#101` 起全工作区默认强制执行，`ADR-014`）**
   - 优先使用与手册版次一致的官方或立创原厂 STEP（`external_step`）。运行 `.\.venv\Scripts\python.exe -m tools.cli align-step <spec.yaml> <vendor.step> --apply --bake`，自动搜索 24 种姿态并配准着座面和焊盘，保留 XCAF 色彩。
   - `chip`、`sot23`、`soic`、`qfp`、`qfn`、`dfn`、`pin_header` 等标准封装族沿用 `freecad_parametric` 或使用对齐后的官方 STEP。
   - 无官方 STEP 时，连接器、开关、继电器、屏蔽壳及沉板、卧贴、带插口腔体、倒角防呆、加强筋、弯折焊脚或卡扣定位柱等复杂 `family: custom` 器件必须用器件目录的 `model3d.py` 和 `model3d.generator: cadquery_script`，输出按材质分色的全特征 STEP AP214。禁止用单方块外包络或 `custom_primitives` 简化堆叠方块代替。
   - CadQuery 和配准后的外部 STEP 都须经独立 FreeCAD 1.0 进程量测并复核 R4-3D-001–005。CadQuery 2.8.0 使用 `E:\` 盘项目 `.venv`，禁止向 `C:\` 安装依赖或写入大型缓存。
6. 原理图符号名 `symbol.name` / `LibReference` 必须采用 `<型号>_<厂家简称>`（通用片式阻容豁免，`ADR-020`）。保留型号中的 `-` 和 `.`，其他非字母数字字符按规范用 `_` 归一化。Spec 校验和 `R2-SCH-001` 均强制执行。
7. **无极性双脚 SMD 丝印（`ADR-022`）**。仅在 `mount_type: smd`、`dimensions.pin_count: 2` 且 `polarity_mark_required: false` 时，`C:贴片电容` 用六线左右括号 `[  ]`，其余器件用四线闭合外框。丝印与铜及阻焊开窗的名义净距至少为 0.20 mm，省去 `TopOverlay` Pin 1 圆点和 `Mechanical 13` 装配斜线。`R3-PCB-013` 核对无圆点、轮廓和阻焊避让。
