# 工程目标与路线图

## 永久目标

建设通用 Altium Designer 23 单一总库 `library/Common.SchLib` 和 `library/Common.PcbLib`。封装在 PcbLib 中内嵌与数据手册一致的 3D STEP 模型，源模型统一归档。以数据手册驱动自动建库，以独立审查验证库产物，用实际错误、漏检和兼容性问题持续改进规范与实现。

## 设计原则

- 每个器件的输入以可追溯的 `spec.yaml` 为唯一真相源。手册、封装图和推荐焊盘图的依据须能定位到具体页码。
- 自第三批 `#101` 起，3D 建模优先使用与手册版次一致的官方或立创原厂 STEP，经 `align-step --apply --bake` 自动配准并保留 XCAF 色彩。标准封装族沿用 `freecad_parametric`。复杂 `custom` 器件无官方 STEP 时必须用器件目录的 `model3d.py` 生成按材质分色的全特征 STEP AP214，禁止用简化方块占位。CadQuery 和配准后的外部 STEP 均由独立 FreeCAD 1.0 进程量测并复核 R4-3D-001–005。[ADR-014](DECISIONS.md#adr-014-cadquery-彩色全特征-3d-建模与外部-step-自动配准)
- AD23 原生写入与 Python 独立审查分离。审查读取实际保存的库和 STEP，并以写入前快照验证既有器件完整性。
- 仅在全量 R1–R6 执行完毕且 `BLOCKER == 0` 时登记台账。对仍保留的 WARNING 记录处置依据。
- 复盘与规则演进形成闭环。设计规范和审查规则的变更同步更新决策或工程目标。

## 路线图与实时状态

| 阶段 | 交付目标 | 状态 |
| --- | --- | --- |
| Phase 0 | 工作区骨架、记忆与规则、类型化加载、环境自检、基础测试 | completed |
| Phase 1 | 器件 Spec 模型、手册溯源、符号与封装解算、参数化及 CadQuery STEP 生成、外部 STEP 自动配准和 FreeCAD 独立回读 | completed |
| Phase 2 | AD23 DelphiScript 生成符号和封装、STEP 内嵌、写库前双库备份 | completed |
| Phase 3 | Python 独立 R1–R6 审查、证据报告、2D/3D 叠合和写后无损回归 | completed |
| Phase 4 | 代表性器件验收、批量建库、回归样本积累及规则迭代 | completed |

以 [架构决策](DECISIONS.md) 维护设计取舍，以 [复盘记录](LESSONS_LEARNED.md) 追踪问题，以 [器件台账](CATALOG.yaml) 记录通过门禁的器件。

## Phase 1 验收

- `validate-spec` 校验 YAML 并解算符号和封装。`pdf-scan` 按 PDF 物理页码提供来源摘录，可用 `--render-page` 渲染指定页。
- `build-3d` 生成或读取 Spec 指定的 STEP，独立回读有效实体后归档模型。器件的 `audit/` 保存包络、体积、端子坐标、三角网格、三视角图和 PCB 与 STEP 底面叠图。`inspect-step` 可直接测量已有 STEP。
- FreeCAD 1.0.1 回读了 0603、SOT23-6、QFN-16 带 EP 和 1×4 排针。四种样本的整件三轴包络误差均小于 0.000001 mm。SMD 安装面和排针尾长、基座安装面均在 0.02 mm 误差内。测试另覆盖 SOT23-3/5、SOIC、QFP、DFN、2×4 排针、自定义实体和外部 STEP。[验收用例](../tests/test_phase1_spec_and_3d.py)

## Phase 2 验收

- `build-ad <spec.yaml> --dry-run` 读取现有 STEP，生成带 UTF-8 BOM 的作业清单、脚本配置和 `.PrjScr`。实机模式缺少已归档 STEP 时调用 Phase 1 的 `build-3d`，也可用 `--skip-3d` 要求复用现有 STEP。[ADR-009](DECISIONS.md#adr-009-原理图符号样式与中文-bom-参数)
- 正式 `tools.cli build-ad` 在 AD23 23.8.1.32 实机以 14 秒、零弹窗通过 SOT23_6 保存重开验收。SchLib 只有目标条目，PcbLib 保存了 6 个焊盘、两组已验证类型的机械层对，以及与 112,034 字节归档 STEP 逐字节一致的内嵌模型。二进制参考库随 Phase 3 回归用例归档。[LL-0005](LESSONS_LEARNED.md#ll-0005-ad23-238132-封装注册和-step-内嵌) · [参考库](../tests/fixtures/ad23_sot23_6/)
- `backup-lib <reason>` 以同一次目录重命名发布两份库的 SHA256 快照和清单。首次写库记录空基线，清理函数默认保留最近 30 批。`restore-backup <batch_dir>` 先校验整批，再恢复两份库或移除空基线之后生成的库文件。
- 实机模式用备份副本在 `tmp/ad23_jobs/` 生成候选库，输出 `result.txt`。DelphiScript 在保存后重开候选库，核对目标引脚、原理图模型链接、封装图元计数及 STEP 内嵌数据。钢网分窗和机械层翻面仍待桌面样本验收。原有器件的独立比较由 Phase 3 的 R6 执行。
- `build-ad` 交付候选库供实机验收。`publish` 通过 `build_ad_component(..., verify_r6=...)` 接入 Phase 3 的全量审查和登记门禁。[离线验收用例](../tests/test_phase2_ad_builder.py)

## Phase 3 验收

- 独立解析 AD23 23.8.1.32 原生 SOT23_6 双库，确认 6 个引脚电气端全部位于 100 mil 格点，封装含 6 个焊盘、15 条线段、1 个圆弧、两组机械层配对和 1 个内嵌 STEP。
- SOT23_6 测试归档用合成手册依据和样本专用的字体豁免运行全部 42 条规则。结果为 35 PASS、1 WAIVED、6 NA、0 BLOCKER。报告保留两份独立 FreeCAD 测量和量尺叠图。[参考夹具来源](../tests/fixtures/ad23_sot23_6/README.md)
- 全库回归用双条目基线验证既有器件的无损保留。故障注入拦截栅格偏差、铜距和阻焊桥不足、丝印侵入、钢网覆盖率超限、STEP 悬空或内嵌错误、脚号错配、非目标条目变更及 BLOCKER 豁免。提交失败的用例验证双库、STEP 和台账回退。
- `.venv\Scripts\python.exe -m pytest -v` 完成 83 项测试，0 failed。发布闭环用真实候选双库和 FreeCAD 审查验证，测试替换了 AD23 生成进程。额外的原生 QFN 探针未生成候选文件，桌面钢网分窗验收留在 Phase 4。[回归用例](../tests/test_phase3_auditor.py) · [ADR-006](DECISIONS.md#adr-006-phase-3-审查与发布)

## Phase 4 验收

- 0603、QFN-16 和 1×4 排针的 Spec 与参考 PDF 按物理页对应。回归从手册扫描、Spec 校验、FreeCAD 生成和独立回读走到 AD23 作业生成，并对 90% 钢网覆盖率副本执行发布入口的故障注入。[Phase 4 回归](../tests/test_phase4_e2e_starters.py) · [ADR-007](DECISIONS.md#adr-007-phase-4-参考样本与符号字体)
- 2026-12-02，在主机桌面使用 AD23 23.8.1.32 依次正式发布 RC0603_10K、QFN16_3X3_EP_REF 和 HDR_1X04_254。每件均执行 42 条 R1–R6 审查，结果为 0 BLOCKER、0 WARNING、0 WAIVER，并登记入台账。[0603 首发](../components/passive/RC0603_10K/audit/publish-20261202-181203-2ket0ke2/audit_report.json) · [QFN 首发](../components/ic/QFN16_3X3_EP_REF/audit/publish-20261202-181230-5o9hlmfu/audit_report.json) · [排针首发](../components/connector/HDR_1X04_254/audit/publish-20261202-181240-963dowba/audit_report.json) · [器件台账](CATALOG.yaml)
- 独立回读正式双库。`library/Common.SchLib` 为 11,264 字节，含 3 个符号。`library/Common.PcbLib` 为 183,296 字节，含 3 个封装、3 个内嵌 STEP，未内嵌模型为 0。
- 在同库已有 3 件器件时，对 QFN16_3X3_EP_REF 执行幂等覆盖更新。R6-REG-004 与 R6-REG-005 均通过，另两件器件的符号、封装和内嵌 STEP 无损。[QFN 覆盖更新报告](../components/ic/QFN16_3X3_EP_REF/audit/publish-20261202-181346-kekwcwgu/audit_report.json)
- 桌面发布入口的两项故障注入均被门禁拒绝。90% 钢网覆盖率超出 50–70% 规范范围，在 `validate-spec` 阶段被拦截。焊盘偏移导致 Pin 1 的 STEP 接触中心失去铜焊盘覆盖，在 `build-3d` 阶段被拦截。故障前后正式双库与台账的 SHA-256 一致。[钢网故障报告](../tmp/phase4_live_fault_a/components/ic/QFN16_3X3_EP_REF/audit/publish-20261202-181408-7bxqjrhg/publish_failure.json) · [焊盘偏移故障报告](../tmp/phase4_live_fault_b/components/ic/QFN16_3X3_EP_REF/audit/publish-20261202-181408-xjlscera/publish_failure.json)
- 桌面终验后执行 `.venv\Scripts\python.exe -m pytest -q`，93 项全部通过。
