# 复盘与经验

遇到画错、审查漏检、AD23 兼容性问题或封装特例时新增一条记录。先写下可复现证据，再评估是否需要设计规范、审查规则、实现或测试更新。改动规范或规则时同步更新架构决策或工程目标。

## 索引

| ID | 日期 | 关联器件或范围 | 摘要 | 规则 ID | 回归证据 |
| --- | --- | --- | --- | --- | --- |
<!-- 在此追加实际复盘索引行。 -->
| LL-0001 | 2026-12-02 | Windows FreeCAD 1.0.1 无头 STEP | 版本检查成功，直接导入 FreeCAD 终止 | R4-3D-001 | [真实 STEP 回读测试](../tests/test_phase1_spec_and_3d.py) |
| LL-0002 | 2026-12-02 | 短鸥翼引脚及带 EP 的 QFN | 焊踵目标须按本体间隙及 EP 铜距调整 | R1-SPEC-005、R3-PCB-003 | [IPC 特例回归测试](../tests/test_phase1_spec_and_3d.py) |
| LL-0003 | 2026-12-02 | AD23 原生保存与 STEP 导入 | 保存目标与格式分开指定，STEP 内嵌另设标志 | R5-XREF-003、R6-REG-002 | [Phase 2 作业与脚本测试](../tests/test_phase2_ad_builder.py) |
| LL-0004 | 2026-12-02 | AD23 23.8.1.32，SOT23_6 | CLI 需限定脚本单元，显式失败由状态标志传播，PcbLib 使用封装注册接口 | R3-PCB-001、R3-PCB-011、R5-XREF-003、R6-REG-002 | [Phase 2 作业与脚本测试](../tests/test_phase2_ad_builder.py) |
| LL-0005 | 2026-12-02 | AD23 23.8.1.32，SOT23_6 | 封装填充后才注册，按原生接口定位图元并内嵌 STEP | R3-PCB-001、R5-XREF-003、R6-REG-002、R6-REG-003 | [调用顺序回归](../tests/test_phase2_ad_builder.py) |
| LL-0006 | 2026-12-02 | AD23 23.8.1.32，SOT23_6、RC0603_10K、QFN16_3X3_EP_REF | 保存库的引脚端点、字体、索引及增量建库时的既有机械层配对 | R2-SCH-003、R2-SCH-005、R3-PCB-011、R6-REG-002 | [Phase 3 二进制回归](../tests/test_phase3_auditor.py) · [增量建库回归](../tests/test_phase2_ad_builder.py) |
| LL-0007 | 2026-12-02 | AD23 23.8.1.32，Phase 4 样本 | SchLib 实际字体、钢网禁用哨兵、内建 Description 及图元重存顺序 | R2-SCH-005、R3-PCB-001、R3-PCB-010、R6-REG-004、R6-REG-005 | [Phase 4 回归](../tests/test_phase4_e2e_starters.py) · [原生库解析回归](../tests/test_phase3_auditor.py) |
| LL-0008 | 2026-12-02 | HDR_1X04_254 | 排针的实体 Pin 1 标记需在塑胶顶面与金属针分离 | R4-3D-002、R4-3D-005、R5-XREF-004 | [STEP 回读回归](../tests/test_phase1_spec_and_3d.py) |
| LL-0009 | 2026-12-04 | RC0603_10K、QFN16_3X3_EP_REF、HDR_1X04_254 | Phase 4 封装外框占用了板级板框层 Mechanical 1 | R3-PCB-011 | [Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py) · [作业回归](../tests/test_phase4_e2e_starters.py) |
| LL-0010 | 2026-12-04 | AD23 23.8.1.32 中文符号参数 | DelphiScript `Chr()` 截断中文，带 BOM 的 UTF-8 作业保留原文 | R2-SCH-001、R2-SCH-007 | [原生探针](../tests/fixtures/ad23_sot23_6/ProbeCn2.SchLib) · [审查回归](../tests/test_phase3_auditor.py) |
| LL-0011 | 2026-12-04 | 三份 Demo 与符号参数审查 | 日常可读的型号标签和跨器件统一的 BOM 明细列 | R2-SCH-001、R2-SCH-005 | [保存库回归](../tests/test_phase3_auditor.py) · [作业回归](../tests/test_phase2_ad_builder.py) |
| LL-0012 | 2026-12-04 | `Datasheet/` 批量建库 | 原厂版次、编带后缀、系列料号与低文本工程图的溯源 | R1-SPEC-002 | [审查回归](../tests/test_phase3_auditor.py) |
| LL-0013 | 2026-12-04 | 3PEAK_TPA6582_DF4R、TI_TLV9062IDSGR | DFN Nominal 焊踵间距与 WSON 分窗钢网的工艺约束 | R1-SPEC-005、R3-PCB-003、R3-PCB-010 | [DFN 间距回归](../tests/test_phase1_spec_and_3d.py) |
| LL-0015 | 2026-12-04 | Group A 连接器工程图 | 按图页核对 CAD、验证系列料号与版次证据、支持右侧 Pin 1 | R1-SPEC-002、R3-PCB-002、R3-PCB-007、R4-3D-005 | [审查回归](../tests/test_phase3_auditor.py) · [STEP 回归](../tests/test_phase1_spec_and_3d.py) |
| LL-0016 | 2026-12-04 | Group B/C/D 十件器件 | 开关类别、括号订货后缀、成品孔正间隙及 AD23 封装目录续行 | R1-SPEC-001、R1-SPEC-002、R3-PCB-009、R6-REG-002 | [Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py) |
| LL-0017 | 2026-12-07 | Batch B1b/B2a | 方针公差、YXT 焊盘尺寸线及混合 CAD 图身份 | R1-SPEC-002、R1-SPEC-004、R3-PCB-003、R3-PCB-005、R3-PCB-009 | [HCTL 离线结果](../components/connector/HCTL_HC_XH_4A_G/audit/offline_preflight.json) · [YXT 离线结果](../components/connector/YXT_YXT_BB10_24S_02/audit/offline_preflight.json) · [YIYUAN 离线结果](../components/switch/YIYUAN_YTS58L250DWS/audit/offline_preflight.json) |
| LL-0017 | 2026-12-07 | SOD-323 矩形阴极带 | 仅检测圆柱面的方向规则无法识别矩形标记 | R4-3D-005、R5-XREF-004 | [SOD-323 Spec](../components/discrete/DIODES_1N4148WS_7_F/spec.yaml) · [回归](../tests/test_phase3_auditor.py) |
| LL-0018 | 2026-12-07 | XT30(2+2)、PCIE-52P52H、SMN-303 | 混合引脚分孔核验，图纸原点与机械包络中心可分开声明 | R3-PCB-009、R4-3D-002 | [孔径回归](../tests/test_phase3_auditor.py) · [包络回归](../tests/test_phase1_spec_and_3d.py) |
| LL-0019 | 2026-12-07 | Batch B3-Part2 | 图片厂牌、手册料号别名和非对称散热焊盘的离线审查 | R1-SPEC-002、R1-SPEC-004、R1-SPEC-005、R4-3D-004 | [XINGLIGHT 预检](../components/discrete/XINGLIGHT_XL_2020RGBC_2812B/audit/offline_preflight.json) · [AOD2610 预检](../components/discrete/VBSEMI_AOD2610/audit/offline_preflight.json) |
| LL-0020 | 2026-12-07 | USB Type-C、YIYUAN 及混合 CAD 图 | 成品镀槽、非镀定位槽、SHX 标题栏及顶视方向 | R1-SPEC-002、R3-PCB-001、R3-PCB-008、R3-PCB-009 | [Spec 与作业回归](../tests/test_phase1_spec_and_3d.py) · [解析与审查回归](../tests/test_phase3_auditor.py) |
| LL-0021 | 2026-12-07 | AUGO B01M 与 INGHAi 两款硅麦 | 环形铜、分段钢网、声孔净距及插针伸出高度 | R1-SPEC-002、R3-PCB-001/003/005/009/012、R4-3D-002/004 | [回归](../tests/test_annular_smd.py) · [声孔封装预检](../components/sensor/INGHAI_GSA3526H10_B26_4P/audit/offline_preflight.json) |
| LL-0022 | 2026-12-07 | HCTL HC-RJ45-055-7 | 沉板连接器的 U 形板边开槽、对齐线及避让线 | R3-PCB-009/011/012、R4-3D-001–005 | [预检](../components/connector/HCTL_HC_RJ45_055_7/audit/offline_preflight.json) · [审查回归](../tests/test_phase3_auditor.py) |
| LL-0023 | 2026-12-07 | CadQuery STEP、USB Type-C、沉板 RJ45、XT30 | 装配坐面区分顶底翻转，XCAF 保留原厂样式 | R4-3D-001–005 | [回归](../tests/test_cadquery_and_align.py) · [样件生成](../tmp/cq_showcase/showcase.py) |
| LL-0024 | 2026-12-07–08 | Batch 3A 二极管、PG-TDSON-8 | 订货模板与系列范围、CadQuery 齐平阴极带与 Pin 2 阴极、合并漏极焊盘 | R1-SPEC-002、R4-3D-005、R5-XREF-002 | [审查回归](../tests/test_phase3_auditor.py) · [STEP 回读回归](../tests/test_cadquery_and_align.py) |
| LL-0025 | 2026-12-08 | Littelfuse 0452、ST STM32G473 BGA/WLCSP | 结构化订货表的分段代码及完整料号核对 | R1-SPEC-002 | [Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py) |
| LL-0026 | 2026-12-08 | Group B #156、#157、#160、#285 | 保留原厂推荐焊盘，逐件声明细间距下限与告警豁免 | R3-PCB-003/004/005、R4-3D-004 | [Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py) |
| LL-0027 | 2026-12-08 | AD23 原生多单元符号 | 原生保存计数含公共部分，图元归属按单元保存 | R2-SCH-002/005/006/007 | [作业回归](../tests/test_phase2_ad_builder.py) · [保存库回归](../tests/test_phase3_auditor.py) |
| LL-0028 | 2026-12-08 | #183 Industio IDO-SOM7609-S1 | 六个型号的缺行脚号、跨边角部阻焊桥及模块端子和载板焊盘 | R1-SPEC-003/006、R3-PCB-003/004/005、R4-3D-002/004 | [样本 Spec](../components/ic/INDUSTIO_IDO_SOM7609_S1_D4E64_C/spec.yaml) |
| LL-0029 | 2026-12-08 | #159 FCCSP698L | 跨页信号名、字母数字 Pin 1、密集阵列检查性能 | R3-PCB-002/005/007/013，R4-3D-001–005 | [RK3576 Spec](../components/ic/ROCKCHIP_RK3576/spec.yaml) |
| LL-0030 | 2026-12-09 | Wave 4 BTB 与开关 | STEP 着座切片中心、双脚连体固定件及侧拨 DIP 外形 | R4-3D-002/003/004/005 | [16 件离线预检](../components/connector/HRS_DF12NB_20DS_0_5V_51/audit/wave4_adr014_preflight.json) |
| LL-0031 | 2026-12-09 | ADR-018 五件原生图形试发布 | DelphiScript 图元接口、线宽枚举及 Windows 原子替换重试 | R2-SCH-007、R6-REG-003–006 | [图形作业回归](../tests/test_adr018_symbol_graphics.py) · [发布与回滚回归](../tests/test_batch_sch_publish.py) |
| LL-0033 | 2026-12-09 | BAT54S、BZT52C5V6-7-F、ES2DF | 系列表头与变体列、串联中点、机械接触与推荐焊盘中心 | R1-SPEC-002、R2-SCH-007、R4-3D-004 | [ADR-021](DECISIONS.md#adr-021-分组料号表头与串联肖特基符号) |
| LL-0034 | 2026-12-10 | 54 个无极性双脚 SMD 与 RC0603_10K | 小尺寸丝印裁切与误导性 Pin 1 圆点 | R3-PCB-013 | [回归测试](../tests/test_adr022_nonpolarized_silkscreen.py) |

### LL-0001 Windows FreeCAD 无头导入

- 直接用安装目录内的 `python.exe -c 'import FreeCAD'` 返回 `Abnormal program termination`。`--version` 只启动 Python，因此 Phase 0 环境检查可以通过。
- 生成器和检查器分别以独立临时用户目录启动 FreeCAD，并在 Windows 加载安装目录 `lib` 下的 Part 模块。FreeCAD 1.0.1 真实 STEP 生成和回读已通过。R4-3D-001 已覆盖实际可加载与实体有效性，Phase 3 审查可复用独立回读入口。[无头启动实现](../tools/model3d/_brep.py)

### LL-0002 短鸥翼焊踵与 QFN 散热焊盘

- 复现样本将鸥翼脚尖跨度设为 2.35 mm、焊脚长度设为 0.40 mm，内间隙小于 1.60 mm 本体。B 密度按表 3-2/3-3 注释采用 0.15 mm 焊踵。
- 对 3 mm QFN 与 2 mm EP，基础计算的焊踵内缘压缩了 EP 周围铜距。按表 3-15 注释后移内缘，实测保留 0.20 mm。现有 R1-SPEC-005 覆盖计算来源及封装特例，R3-PCB-003 覆盖独立铜距下限。Phase 3 按这两条规则复核实际库图元。[ADR-004](DECISIONS.md#adr-004-焊盘来源与-nominal-计算)

### LL-0003 AD23 原生保存与 STEP 导入

- Altium SDK 将 `DoFileSave` 的参数定义为保存格式。脚本调用 `SetFileName(Path)` 后以默认格式保存，再关闭并重新打开候选库。[IServerDocument](https://docs.developer.altium.com/ad-sdk-docs/reference/dxp/IServerDocument/)
- `ModelFactory_FromFilename` 的第二个参数控制目录监视。脚本显式设置 `Model.Embed := True`，在重开后检查模型标志和数据大小。[STEP 导入示例](https://docs.developer.altium.com/ad-sdk-docs/samples/ImportStepModelToFootprint/) · [实机证据](#ll-0005-ad23-238132-封装注册和-step-内嵌)
- 保留现行 R5-XREF-003 和 R6-REG-002。两项规则已要求提取并核对实际内嵌 STEP，以及独立解析并重开总库。Phase 3 使用已保存的候选库和写入前批次实现独立验证。[Phase 2 路线图](PROJECT_GOALS.md#phase-2-验收)

### LL-0004 AD23 23.8.1.32 脚本启动、编译与封装注册

- 桌面组在 SOT23_6 作业中确认，裸过程名 `RunBuildJob` 未触发脚本。指定 `probe.pas>ProbePing` 后探针在 7.02 秒内写出 `PING_OK`。PrintWindow 记录了脚本第 11 行 `raise Reason;` 的 `; expected` 提示。原离线测试只检查入口存在，未断言启动参数和该构建的语法限制。
- 作业项目只包含一份已注入路径常量的 Pascal 脚本。启动参数固定为 `ad23_builder.pas>RunBuildJob`。显式失败通过 `BuildFailed` 和带类型的布尔校验函数传播，入口负责关闭作业文档并原子发布结果。
- SchLib 计数函数接收整数图元类型。PcbLib 通过 `Comp.Name` 定位封装，调用 `RegisterComponent` 后重新查询，并通过封装对象登记图元和发送注册消息。机械层优先走 `Board.LayerStack` 与 `Board.MechanicalPairs`，记录配对和类型核对结果。[Altium PCB DelphiScript API](https://www.altium.com/documentation/altium-dxp-developer/pcb-api-system-interfaces-reference)
- 现有 R3、R5-XREF-003 和 R6-REG-002 已覆盖保存后的图元、内嵌 STEP 和库可读性。兼容性回归放入 Phase 2 测试。SOT23_6 的桌面保存和重开证据见 LL-0005，独立 R1–R6 审查由 Phase 3 开展。[Phase 2 路线图](PROJECT_GOALS.md#phase-2-验收) · [回归用例](../tests/test_phase2_ad_builder.py)

### LL-0005 AD23 23.8.1.32 封装注册和 STEP 内嵌

- 桌面联调中，变量 `Published` 触发 `Error in declaration`，改名为 `WasPublished`。`IPCB_LibComponent.XLocation` 触发 `Undeclared identifier: XLocation`，五类 PCB 图元统一以 `Comp.X`、`Comp.Y` 为原点。
- 绑定模型前访问 `Body.Identifier` 触发 `KERNELBASE.dll` COM 异常。去掉该赋值以及 `BodyProjection`、`BodyOpacity3D` 设置后，依次加载、设置内嵌和变换、绑定模型、调用 `SetState_FromModel`。AD23 写出的 `Library/Models/Data` 自动含有 `NAME=SOT23_6.step` 和 `EMBED=TRUE`。
- 提前注册并选中封装会让编辑器用空 `Lib.Board` 覆盖图元，`SOT23_6/Data` 仅 12 字节。先向未注册封装添加五类图元，再调用 `RegisterComponent` 和设置 `CurrentComponent` 后，该流为 6,932 字节。实机报告为 `STATUS=OK`、`PCB_PADS=6`、`MECH_PAIR_STATUS=paired`，两组层对均标记 `kind_verified`。
- 用 `olefile` 和 `zlib` 回读 `tmp/ad23_jobs/SOT23_6_20261202_163804_x6p1v3mo/` 的候选库。`Library/Models/0` 为 21,056 字节，解压后的 112,034 字节与归档 STEP 逐字节相同，SHA256 为 `9398f4bc92c01546e724caff4d977a24c6d212f9d730c98ebdebd91d031a1a51`。`Library/ModelsNoEmbed/Data` 为 0 字节。
- 同批候选 SchLib 仍有 554 字节的 `Component_1/Data`。随后用仓库入口 `tools.cli build-ad` 实测，AD23 23.8.1.32 中 `Client.SendMessage` 调用 `Sch:DeleteComponentFromLibrary` 即使传入 `NoDialog=True` 仍弹出确认框，作业等不到 `result.txt` 并超时。先前离线回归只检查命令和重开校验是否存在，无法发现实际的模态确认框。
- 新建 SchLib 时原地复用空的 `Component_1`，通过 `LibReference` 改名并填入目标数据，跳过 `AddSchComponent`。保存重开后用库迭代器检查唯一条目就是目标符号。回归测试拒绝脚本调用删除命令，并检查复用与唯一条目门禁。参数字体沿用 AD23 默认值，仓库入口待桌面复验。[回归用例](../tests/test_phase2_ad_builder.py)
- 现行规则覆盖焊盘实体、STEP 内嵌、库条目完整性及非目标条目集合。离线回归锁定声明、原点属性、模型绑定、封装注册顺序和占位符校验。独立 R1–R6 审查由 Phase 3 实现。[回归用例](../tests/test_phase2_ad_builder.py) · [规则](../rules/audit_rules.yaml)

## 条目模板

### LL-0006 已保存库的引脚端点、字体和索引

- 原生 SchLib 的 Pin 1 保存本体端 `(-900, 100) mil`，按 180° 和 200 mil 长度得到电气端 `(-1100, 100) mil`。二进制长短坐标结合 `PinFrac` 复原。修改实际引脚本体 X 一个 DXP 单位后，R2-SCH-003 拦截偏离 100 mil 格点的电气端。原生字体为 Times New Roman 10 pt，R2-SCH-005 检出差异，验收样本使用单项 WARNING 豁免。
- PcbLib 的 `Library/Header` 保存一条库元数据记录，封装数量由 `Library/Data` 的目录计数与 `ComponentParamsTOC` 交叉验证。用真实参考流组合出双条目夹具，证明同库 R6 能比较非目标条目并拦截图元变更、删除和悬空引用。[PcbLib 格式证据](https://github.com/embedded-society/altium-designer-mcp/blob/main/docs/PCBLIB_FORMAT.md)
- 维持现有规则 ID 与阈值。端点、字体、机械层与索引检查均已在读取实际保存文件的实现中落实。[ADR-006](DECISIONS.md#adr-006-phase-3-审查与发布) · [回归用例](../tests/test_phase3_auditor.py)

#### Phase 4 增量入库的机械层配对

- 2026-12-02，AD23 23.8.1.32 首次发布 RC0603_10K 耗时 19 秒，审查为 0 BLOCKER、0 WARNING、0 WAIVER，R2-SCH-005 和 R3-PCB-011 均通过。随后发布 QFN16_3X3_EP_REF 时，Trace 到达 `PAIR_SETKIND` 后超时。桌面追踪定位到既有配对使 `PairDefined(A, B)` 返回 True，`PairIndex` 仍为 -1，枚举 `Pairs.LayerPair[I]` 触发原生崩溃或挂起。首件建库使用 `AddPair` 返回的索引，未经过此分支。[首件审查](../components/passive/RC0603_10K/audit/publish-20261202-174522-wznoq3mi/audit_report.json) · [故障报告](../components/ic/QFN16_3X3_EP_REF/audit/publish-20261202-174551-55_2ns_1/publish_failure.json)
- 既有配对直接返回 `existing_pair`。新建配对按 `AddPair` 返回的索引设置类型。R3-PCB-011 从保存的 PcbLib 读取配对和 `LayerKindMapping`，核对顶底顺序和类型。[ADR-003](DECISIONS.md#adr-003-ad23-机械层与层配对) · [脚本回归](../tests/test_phase2_ad_builder.py)
- 修复后，以正式双库的隔离副本为基线，QFN 原生作业耗时 15.6 秒，保存并重开均成功，两组配对返回 `existing_pair`，R3-PCB-011 通过。同次候选审查发现 EP 焊盘的负钢网扩展值及既有 RC0603_10K 符号、封装保存差异，R3-PCB-001、R3-PCB-010、R6-REG-004 和 R6-REG-005 阻断该候选。[作业结果](../tmp/ad23_jobs/QFN16_3X3_EP_REF_20261202_175144_65meedth/result.txt) · [隔离审查报告](../tmp/phase4-pair-verification/qfn-tsk6z1g9/audit/audit_report.json)

### LL-0007 SchLib 符号的实际字体引用

- Phase 3 原生 SchLib 保存了 Times New Roman 10 pt，并触发 R2-SCH-005。此前规则始终检查字体表第 1 项，未读取引脚的自定义字体，即使符号显式使用第 2 项 Arial 也会报警。R6-REG-004 也会因为库追加了未被既有符号引用的字体而误报变更。[Phase 3 原生夹具](../tests/fixtures/ad23_sot23_6/) · [Altium 引脚字体说明](https://www.altium.com/documentation/altium-designer/components-libraries/creating-schematic-symbol)
- DelphiScript 给位号、注释、参数及两种引脚标签设定 Arial 10 pt。R2 按参数记录及 `PinTextData` 的字体编号回读，缺省标签仍按第 1 项检查。R6 比对每个符号使用的字体属性，并保留了引脚标签的位置与颜色检查。规则 ID、严重级别和字体阈值保持现行定义。[ADR-007](DECISIONS.md#adr-007-phase-4-参考样本与符号字体)
- Phase 4 回归覆盖了旧默认字体、显式 Arial、引脚回退、已用字体变化和未用字体追加。隔离目录中的 AD23 原生探针等待 `result.txt` 超时，字体写入、QFN 钢网及 THT 成品孔仍须在桌面保存实际候选库后验收。[Phase 4 回归](../tests/test_phase4_e2e_starters.py)

#### Phase 4 多器件增量保存

- QFN 的 17 号 EP 焊盘调用 `SetState_PasteMaskEnabled(False)` 后，AD23 在共用扩展字段写出 -99,999 mil（-999,990,000 内部单位），仍保留手动模式和扩展启用位。解析器将落入哨兵范围的共用扩展归零，并关闭该焊盘两面的钢网开窗。正常负扩展继续按尺寸解析。独立审查从实际四个 TopPaste Fill 计算得 59.9922% 覆盖率。[QFN 复审](../tmp/phase4-binary-fixes/qfn-audit/audit_report.json)
- 新件只通过 `ComponentDescription` 写入 Description。AD23 重存首件时删掉了旧脚本写出的隐藏同值副本，并移动隐藏参数、重排参数及矩形的 `INDEXINSHEET`、更新实施链接的 `OWNERINDEX`。解析器将 `RECORD=1` 投影为 Description，回归比较按规范化记录重映射链接所有者。隐藏副本须与内建值相同且无子记录才视为冗余。其他参数仍比较名称、文字、可见性和字体。[原生库解析回归](../tests/test_phase3_auditor.py)
- 重存会改变 0603 的焊盘及 13 条 Track 的顺序，也会重写焊盘的钢网缓存有效位（103）和两个身份 GUID（126–157）。回归按图元内容及出现次数比较，将 Track 的端点按固定方向排列。原始记录保留几何、制造设置和其余字段，3D Body 保留位姿和 STEP 摘要。二进制回归验证图元倒序与轨迹反向可通过，移动一端一个内部单位仍被 R6-REG-005 拦截。[PcbLib 字段证据](https://github.com/embedded-society/altium-designer-mcp/blob/main/docs/PCBLIB_FORMAT.md) · [钢网缓存字段](https://github.com/issus/AltiumSharp/blob/master/src/OriginalCircuit.Altium/Serialization/Readers/PcbLibReader.cs) · [原生库解析回归](../tests/test_phase3_auditor.py)
- 先前 Phase 3 的离线夹具未经过这次 AD23 原生增量重存。使用同一已保存的 QFN 候选、0603 基线及 STEP 重跑 42 条规则，得到 39 PASS、3 NA、0 BLOCKER、0 WARNING、0 WAIVER。保持既有规则 ID、严重级别与阈值。[复审证据](../tmp/phase4-binary-fixes/qfn-audit/audit_report.json) · [ADR-006](DECISIONS.md#adr-006-phase-3-审查与发布)
- 从空库开始的隔离实机发布确认 0603 和 QFN 通过。追加排针时，既有 QFN 的 `PARTCOUNT` 从 1 变为 2，17 个引脚和全部归属记录仍在同一单元。R6 只在记录确认属于单单元时，将旧编码归一到包含公共单元的计数。真正的多单元变化继续阻断。复查第三件候选时，两条 R6 均通过，排针焊环和孔径余量分别为 0.224996 mm 和约 0.266610 mm。排针 STEP 缺少当前 Spec 要求的实体 Pin 1 标记，R4-3D-005 与 R5-XREF-004 仍阻断发布。[单元计数格式](https://docs.kicad.org/doxygen/sch__io__altium_8cpp_source.html) · [排针候选复审](../tmp/phase4-binary-fixes/recheck/HDR_1X04_254/audit_report.json)

### LL-0008 排针 STEP 的实体 Pin 1 标记

- HDR_1X04_254 的参考手册第 3 页图 1 把左端定义为 Pin 1。原参数化模型的平面基座和四根方针提供了正确包络和端子，STEP 回读找不到顶面可辨认的实体标记，R4-3D-005 和 R5-XREF-004 拦截了隔离发布。原 Phase 1 测试只验收排针尺寸与端子投影。[原候选报告](../tmp/phase4-binary-fixes/recheck/HDR_1X04_254/audit_report.json)
- Spec 显式要求实体标记。生成器在最左金属针外侧的塑胶顶面减去圆柱体，从可用宽度计算标记位置与尺寸。该样本回读孔径约 0.4750 mm、深度约 0.11875 mm，孔沿距最近金属针约 0.2375 mm，基座包络 10.16 × 2.54 × 2.50 mm，实测各轴误差均为 0 mm。[组件 Spec](../components/connector/HDR_1X04_254/spec.yaml) · [STEP 回读回归](../tests/test_phase1_spec_and_3d.py)
- AD23 23.8.1.32 在含 0603 与 QFN 的隔离双库中发布成功。归档和内嵌 STEP 均回读到相同的 Pin 1 标记，42 条审查为 40 PASS、2 NA、0 BLOCKER、0 WARNING、0 WAIVER。现行审查已正确拦截缺标记的模型，沿用各规则的适用条件及阈值。[隔离发布报告](../tmp/phase4-header-pin1/ad23-x_06xkd9/audit/publish-20261202-180920-f97vhgzm/audit_report.json) · [ADR-005](DECISIONS.md#adr-005-phase-1-的机械尺寸与-step-坐标)

### LL-0009 Mechanical 1 封装图元污染板框

- 2026-12-04 用户在 AD23 抽检 Phase 4 的 `library/Common.PcbLib`，发现 RC0603_10K、QFN16_3X3_EP_REF、HDR_1X04_254 的器件外形矩形位于 Mechanical 1。该层预留给板级板框，且没有层对，封装放置或翻到底面时均会污染整板制板外形。[0603 首发](../components/passive/RC0603_10K/audit/publish-20261202-181203-2ket0ke2/audit_report.json) · [QFN 首发](../components/ic/QFN16_3X3_EP_REF/audit/publish-20261202-181230-5o9hlmfu/audit_report.json) · [排针首发](../components/connector/HDR_1X04_254/audit/publish-20261202-181240-963dowba/audit_report.json)
- 三份 Demo 的旧 Spec 主动生成参考矩形。原 R3-PCB-011 比较该层 Track 外形与 Spec，未要求工程理由，也未统计其他图元，因此旧发布通过。ADR-003 现规定普通封装的 Mechanical 1 留空。Schema 要求板边或槽口特例有非空理由，R3-PCB-011 对未声明图元报 BLOCKER，并核对特例线段的数量、位置及线宽。装配与 3D Body 使用 13/12，Courtyard 使用 15/14。[ADR-003](DECISIONS.md#adr-003-ad23-机械层与层配对) · [审查规则](../rules/audit_rules.yaml)
- 三份 Demo 采用空参考外框，SOT23_6 历史夹具的 Spec 保留测试用途说明。回归覆盖缺失或空白理由、各类图元注入、特例错误几何及三个 Demo 的 dry-run 作业中无 `Mechanical1|`。正式双库待在主机桌面逐件重新 `publish` 并通过完整 R1–R6 后刷新台账。[Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py) · [作业回归](../tests/test_phase4_e2e_starters.py)
- `tools.cli check-env` 退出码为 0。`pytest -v` 使用工作区内独立临时目录复跑，145 项通过，2 项因当前 Windows 账户读取 `memory/CATALOG.yaml` 被拒而失败。本次新增回归均通过，SOT23_6 夹具的 42 条 R1–R6 审查为 0 BLOCKER。

### LL-0010 AD23 中文参数编码

- 2026-12-04 在 AD23 23.8.1.32 上用 DelphiScript 探针复现 `Chr($7C7B)` 将「类」截成 `{`。旧测试只在 Python 中往返 UTF-16 转义作业，未执行 DelphiScript 的字符转换。[原始探针](../tmp/ad23_cn_probe/probe.pas)
- 第二个原生探针使用 `TStringList.LoadFromFile` 读取带 BOM 的 UTF-8 文件。保存后，UTF-8 原文字段和 ANSI/GBK 回退字段以 `|||` 并列。空物料编码保留参数名并省略 `TEXT`。随测试归档的 `ProbeCn2.SchLib` 与探针输出的 SHA-256 均为 `1f2f1b95e1b388e5b33be01801d2e05d922d470f433de42189868b9f14324070`。[原生证据及复查办法](../tests/fixtures/ad23_sot23_6/README.md)
- 生成端直接传递 Unicode，仅解码 ASCII 控制字符和分隔符。回读端以 `%UTF8%` 为准，将存在但无 `TEXT` 的参数读作空字符串。R2-SCH-001 覆盖中文 BOM、缺失参数、严格枚举及位号。R2-SCH-007 核对本次同步定稿的矩形填充样式。R6 兼容含旧参数的既有条目，并比对保存样式。[ADR-009](DECISIONS.md#adr-009-原理图符号样式与中文-bom-参数) · [审查规则](../rules/audit_rules.yaml)
- 回归读取原生中文探针与合成的 UTF-8/GBK 保存记录。SOT23_6 派生候选通过 43 条 R1–R6，结果为 36 PASS、1 WAIVED、6 NA 和 0 BLOCKER。三个 Demo 从 Spec 验证到 UTF-8 作业生成。主机桌面正式发布后回读 Demo 样式、参数和台账证据。[审查回归](../tests/test_phase3_auditor.py) · [作业回归](../tests/test_phase4_e2e_starters.py)
- `tools.cli check-env` 退出码为 0。使用工作区内的独立 `--basetemp` 运行 `pytest -v`，163 项通过。两项 Phase 0 旧测试因 Windows ACL 拒绝读取正式 `memory/CATALOG.yaml` 而失败。

### LL-0011 原理图型号标签与参数明细

- 2026-12-04 核对三份 Demo 的生成路径。旧作业仅把 Designator 和 Comment 标为可见，自定义参数使用默认坐标。旧 R2-SCH-001 比对名称和值，未读取实际隐藏标志，也没有按器件类型校验明细格式。[ADR-010](DECISIONS.md#adr-010-规格型号可见与-bom-参数明细)
- 作业为可见参数传送坐标，AD23 脚本在添加自定义参数时写入位置。审查以保存库的矩形和最低底部引脚端为依据，检查型号的可见性和净距。按类型的必填格式及示例集中在设计规范中，由 Spec 验证和 R2-SCH-001 共用。[设计规范](../rules/design_standards.yaml) · [审查规则](../rules/audit_rules.yaml)
- 离线回归从 SOT23_6 原生库派生保存记录，验证十类明细的合法样例、缺填和格式错误，六类的空记录及自定义文本，以及型号隐藏、标签压线和多余参数。三个 Demo 从 Spec 走到 UTF-8 作业生成，桌面实机发布后再确认原生保存效果及全量 R1–R6 门禁。[保存库回归](../tests/test_phase3_auditor.py) · [Demo 回归](../tests/test_phase4_e2e_starters.py)

### LL-0012 原厂手册版本与低文本 CAD 图的身份核对

- 2026-12-04 核对批量盘点发现的样本。Awinic AW88166 手册第 1 页印有 `V1.3`，TI SN74LVC2T45 手册第 1 页印有 `SCES516I–DECEMBER 2003–REVISED MARCH 2007`，3PEAK TPA6582 手册第 3 页印有 `Rev.A.8`。[Awinic 手册](../Datasheet/Analog_Logic/AW88166FCR_Awinic.pdf) · [TI 手册](../Datasheet/Analog_Logic/SN74LVC2T45DCUR_TI.pdf) · [3PEAK 手册](../Datasheet/Analog_Logic/TPA6582-DF4R_3PEAK.pdf)
- Nexperia 手册第 1 页订货表使用 `74HC14D`。AFC24-S04FIA-00 工程图第 1 页提取到 56 个非空白字符，包括系列型号 `AFC24-S**F**-00`，该页还有矢量路径及图像。旧 R1 用三种英文版次前缀匹配正文，并要求以订货号原值匹配。既有合成 PDF 用的是 `Revision 1`，因此没有暴露非标准版次和工程图的问题。[Nexperia 手册](../Datasheet/Analog_Logic/74HC14D-653_Nexperia.pdf) · [AFC24 工程图](../Datasheet/Connector_Electromechanical/AFC24-S04FIA-00_JUSHUO.pdf) · [原审查夹具](../tests/test_phase3_auditor.py)
- R1-SPEC-002 保持 BLOCKER。回归用实际 PDF 提取验证中英文版次与完整令牌、基础料号与系列占位、厂家别名及封装变体。视觉路径覆盖矢量及扫描页、跨页累计 199/200 字符的边界、文件名身份、图号、物理页码及空白页拒绝。[ADR-011](DECISIONS.md#adr-011-原厂手册的文本与视觉溯源) · [审查规则](../rules/audit_rules.yaml) · [审查回归](../tests/test_phase3_auditor.py)
- 指定的 Phase 0、1、3 快速回归共 168 项通过。两项 Phase 0 台账测试因当前 Windows 沙箱账户读取 `memory/CATALOG.yaml` 被拒而失败。现有三个器件的 R1-SPEC-002 均通过。
- `tools.cli check-env` 通过，SOT23_6 派生夹具执行 43 条 R1–R6，结果为 36 PASS、1 WAIVED、6 NA、0 BLOCKER。`pytest -v` 使用工作区内独立临时目录，187 项通过，两项 Phase 0 旧测试因 Windows ACL 拒绝读取正式 `memory/CATALOG.yaml` 而失败。

### LL-0013 小型 DFN 外露焊盘间距与 WSON 钢网

- 2026-12-04，3PEAK DFN2X2-8 按第 25 页的资料采用 IPC-7351B 表 3-16。早先的 IPC 计算仅为 QFN 限制 EP 与周边铜皮的间距。以原 DFN 公式生成的 AD23 作业经 R3-PCB-003 测得最小铜距 0.11785 mm，低于 0.127 mm 阻断阈值。带 EP 的既有 IPC 回归覆盖 QFN。现将同一个 0.20 mm EP 目标应用于 IPC Nominal DFN，复核作业的最小铜距为 0.20000 mm，EP 仍为 0.90 × 1.70 mm。[3PEAK Spec](../components/ic/3PEAK_TPA6582_DF4R/spec.yaml) · [ADR-004](DECISIONS.md#adr-004-焊盘来源与-nominal-计算)
- TI DSG0008A 第 88 页的钢网示例注明 87% EP 覆盖，高于项目 70% 上限。保留双窗中心 Y = ±0.45 mm，把窗口高度从 0.70 mm 调整为 0.54 mm，R3-PCB-010 复核作业得到 67.5987%。原厂推荐铜焊盘按第 87 页录入。继续使用现行 R1-SPEC-005、R3-PCB-003 和 R3-PCB-010，现有规则覆盖溯源、铜距和钢网覆盖率，无需调整审查阈值。[TI Spec](../components/ic/TI_TLV9062IDSGR/spec.yaml) · [审查规则](../rules/audit_rules.yaml)
- Phase 1 测试 30 项通过，新增用例核对 DFN 的表 3-16 配置、EP 尺寸和两侧 0.20 mm 间距。七件的 AD23 作业几何通过所有适用 R3 检查，归档 STEP 通过 R4-3D-001 至 005。主机原生发布时继续核对保存结果和内嵌 STEP。[回归用例](../tests/test_phase1_spec_and_3d.py) · [DFN 叠图](../components/ic/3PEAK_TPA6582_DF4R/audit/DFN50P200X200X60-9N.overlay.png) · [WSON 叠图](../components/ic/TI_TLV9062IDSGR/audit/WSON50P200X200X80-9N.overlay.png)

### LL-0014 AD23 二次重存自定义阻焊扩展焊盘触发 R6-REG-005 误报

- 2026-12-04，在 `AWINIC_AW88166FCR`（`FCQFN22_200X250X55_P40`，手动阻焊扩展 `solder_mask_expansion_mm = 0.04`）实机发布后，后续发布 `TI_SN74LVC2T45DCUR`、`TI_TLV9062IDSGR`、`TI_TLV9064IPWR`、`TI_TLV9064IRUCR`、`3PEAK_TPA6582_DF4R` 时，新器件自身的全部 R1–R5 检查均通过，但 `R6-REG-005` 报未声明变更 `['FCQFN22_200X250X55_P40']`。
- 对照备份基线与 AD23 重存后的 `.PcbLib` 二进制记录发现：所有解析语义字段（坐标、尺寸、形状、阻焊/助焊扩展、3D 模型等）完全一致，仅 Pad 二进制块 `blocks[4]` 字节偏移 `121:125`（联动底层阻焊扩展槽位）由初次脚本创建时的 `0x00000000` 被 AD23 在首次重开并保存时自动镜像填充为与 `90:94` 相同的手动阻焊扩展值 `0x00003d84`（`15748` = `0.04 mm`）。既有 3 个 Demo 与 `74HC14D` 均为 `0.0 mm` 扩展，因此先前未暴露该差异。
- 在 `tools/auditor/pcblib_parser.py` 的 `_normalize_primitive_record` 中仅针对 `record_type == 2` 且手动阻焊模式（`data[102] == 2`）且 `data[121:125]` 为全零或与 `data[90:94]` 相等的场景将其归一化为 `data[90:94]`；若发生任意其他数值篡改仍严格触发 `R6-REG-005` 阻断。维持 `R6-REG-005` 为 `BLOCKER`，不放松未声明变更门禁。
- 经 33 条原语逐字节比对确认归一化后 `FCQFN22_200X250X55_P40` 与基线完全一致，并立即以实机 AD23 复发布上述 5 个 IC 验证全部 43 条 R1–R6 通过。

### LL-0015 连接器工程图与右侧 Pin 1

- XUNPU 的工程图第 1 页提取到 0 个非空白字符及 6,362 条矢量路径，整份审批资料有 3,714 个非空白字符。旧版以整份 PDF 判断低文本，覆盖不了此类审批资料。HCTL 和 HDGC 第 1 页能提取厂商、料号和 REV 标题，版次值仍需视觉核对。JST GH 系列目录的 `creationDate` 验证了正文未印出的 `2026-04-10`。[XUNPU 工程图](../Datasheet/Connector_Electromechanical/FPC-05FB-NPH20_XUNPU.pdf) · [HDGC 工程图](../Datasheet/Connector_Electromechanical/0.5K-A-60PBF_HDGC.pdf) · [JST 目录](../Datasheet/Connector_Electromechanical/GH-Series_JST.pdf)
- R1-SPEC-002 继续作为 BLOCKER。`visual_cad` 逐一核对所引图页的低文本和图形证据。`hybrid_cad` 同时验证正文身份、版次标题和视觉来源。系列触点数替换限一至两位数字，且固定料号字符至少四个。正文版次日期可由 PDF 创建或修改日期精确验证。[ADR-011](DECISIONS.md#adr-011-原厂手册的文本与视觉溯源) · [审查回归](../tests/test_phase3_auditor.py)
- Hirose FH34SRJ 第 4 页的 PCB 顶视图将 Pin 1 放在右上方。旧枚举限制导致 Spec 声明与已有焊盘及 STEP 标记不符。生成与审查现支持右上、右下及右端，沿用 R3-PCB-007 的 0.15 mm 净距下限。Hirose 离线作业的最小净距为 0.200001 mm，重新生成的 STEP 回读标记中心为 `(1.75, 0.9375)` mm。[Hirose Spec](../components/connector/HRS_FH34SRJ_8S_0_5SH/spec.yaml) · [STEP 回归](../tests/test_phase1_spec_and_3d.py)
- `pytest tests/test_phase1_spec_and_3d.py tests/test_phase3_auditor.py -q` 共 187 项通过。Group A 十份 Spec 通过 `validate-spec` 和 `build-3d`。离线 R1、R3、R4 每件 21 PASS、4 NA、0 BLOCKER、0 WARNING。R3 输入为序列化的 AD23 作业几何，R4 输入为 FreeCAD 重新打开的 STEP。[离线审查证据](../tmp/group-a-offline/summary.json)

### LL-0016 Group B/C/D 规格与 AD23 封装目录

- Hirose DF12NB 20DS、40DS 等 Description 含短破折号（U+2013）或中文的封装由 AD23 保存时，`Library/ComponentParamsTOC/Data` 会在 CRLF 后写入 `|UNICODE__DESCRIPTION=…|UNICODE=EXISTS`。旧解析器把每个物理行当作一个封装条目，读取续行的 `NAME` 时抛出 `KeyError`。现将以 `|` 开头的续行拼回前一条记录，并对缺少 `NAME` 的条目记录目录不一致。回归在原生 OLE 夹具中替换 TOC 数据流，覆盖续行和缺名条目。[审查回归](../tests/test_phase3_auditor.py)
- HROPARTS DP-02RP 使用已有 BOM 类型 `S:开关`。Spec 的类别枚举补齐 `switch`。R1-SPEC-002 对显式基础料号别名接受一组或多组由 ASCII 字母和数字组成的括号后缀，继续以 BLOCKER 核对手册身份。JST GH 目录第 3 页的订货表列出基础料号，标签脚注单列 `(LF)(SN)`。四份 JST Spec 用 `datasheet_mpn_match` 引用表中的基础料号，`mpn` 保留完整订货号。旧夹具覆盖了逗号和连字符后缀，本次补测括号后缀及格式错误。[Spec 回归](../tests/test_phase1_spec_and_3d.py) · [JST 目录](../Datasheet/Connector_Electromechanical/GH-Series_JST.pdf) · [ADR-011](DECISIONS.md#adr-011-原厂手册的文本与视觉溯源)
- AUGO、Bossie、HCTL RJ45 的 PCB 推荐图均在第 1 页，成品孔分别为 Ø1.00、Ø1.02、Ø0.89 mm。统一套用 IPC Nominal 余量会误挡部分原厂孔径。R3-PCB-009 保持 BLOCKER，按每个镀通孔检查。IPC Nominal 继续使用 0.20–0.30 mm 闭区间及现有容差。厂商推荐成品孔相对引脚最大插入包络的直径差须大于 `EPS`，测试覆盖相切、干涉和共用焊盘号。[AUGO Spec](../components/connector/AUGO_B01F_X_10P/spec.yaml) · [Bossie Spec](../components/connector/BOSSIE_BX_PM2_54_1_22PY/spec.yaml) · [HCTL Spec](../components/connector/HCTL_HC_RJ45_5224_1_6/spec.yaml) · [ADR-004](DECISIONS.md#adr-004-焊盘来源与-nominal-计算)
- 十份 Spec 的 `validate-spec` 和 `build-3d` 均通过。R1 使用 Spec 和手册，R3 使用序列化 AD23 作业几何，R4 使用 FreeCAD 独立回读的新 STEP。共 218 PASS、32 NA、0 BLOCKER、0 WARNING。AUGO、Bossie、HROPARTS、HCTL RJ45 的最小成品孔间隙依次为 0.05132、0.06732、0.22670、0.43000 mm。打开 `tmp/ad23_jobs/HRS_DF12NB_20DS_0_5V_51_20261204_211336_88ybotyf/Common.PcbLib` 时 Windows 返回 `PermissionError`，该候选库的原生回读待验证。
- `.venv\Scripts\python.exe -m pytest tests/test_phase1_spec_and_3d.py tests/test_phase3_auditor.py -q` 共 205 项通过。[Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py)
- 实机 AD23 复发布进一步发现两项原生存储细节：(1) 当库中任一封装的 `Description` 含非 ASCII 字符（如 `×`、`–` 或中文）时，AD23 不仅在末尾写 `|UNICODE__DESCRIPTION=...` 续行，还会在 `Library/ComponentParamsTOC/Data` 流首紧贴第一条 `Name=` 前写入无分隔竖线的 `|UNICODE=EXISTS`（如 `|UNICODE=EXISTSName=RESC1608X50N`），已在 `pcblib_parser.py` 剥离该前缀；(2) AD23 不允许对非金属化安装孔（`plated: false`）启用阻焊盖油（`IsTenting_Top=True` 会被自动清为 `False`），将 `AUGO_B01F_X_10P` 与 `HCTL_HC_RJ45_5224_1_6` 的 `MH1/MH2` 统一设为 `solder_mask_enabled: true`（孔径开窗不盖油）后实机复发布通过。

### LL-0017 SOD-323 矩形阴极带

- Diodes Incorporated 1N4148WS-7-F 手册物理第 1 页以矩形带标记阴极 1。旧版 R4-3D-005 只读取轴向圆柱面，矩形带缺少对应的证据字段；R5-XREF-004 复用同一检查。[手册](../Datasheet/Discrete_Passive/1N4148WS-7-F_Diodes.pdf)
- 在自定义 STEP 的矩形实体上显式声明极性带。复审核对标志与阴极端、本体顶面、独立矩形实体包络及体积。离线 STEP 回读通过，移除标志证据或反转声明的极性端均触发失败。SOD-323 名义脚底中心与推荐焊盘中心相差 0.045 mm，低于 0.05 mm 阈值。归档 STEP 及构建预览可复查。实际双库、内嵌 STEP 与 R6 由主机发布核对。[STEP 回读证据](../components/discrete/DIODES_1N4148WS_7_F/audit/SOD323_DIODES_1N4148WS.inspection.json) · [审查规则](../rules/audit_rules.yaml) · [ADR-005](DECISIONS.md#adr-005-phase-1-的机械尺寸与-step-坐标)

### LL-0017 Batch B1b/B2a 图纸公差和标题栏溯源

- 2026-12-07，HCTL 第 1 页方针边长 0.64 ±0.05 mm，最大插入对角约 0.97581 mm。按名义对角选用 Ø0.95 mm 会干涉。本批采用原厂孔径区间上限 Ø1.00 mm，R3-PCB-009 复核名义成品孔余量约 0.02419 mm。XFCN 第 1 页的 .XX 通用公差为 ±0.15 mm。若适用于 0.64 mm 方针，最大对角约 1.117 mm，大于原厂 Ø1.02 ±0.05 mm 孔径上限，暂缓封装。XINLAIYA 第 1 页仅有器件引脚视图，0.8 ±0.1 mm 方针配 Ø1.40 mm 孔的 IPC 余量为约 0.127 mm。保留 R3-PCB-009 的现行区间及原厂孔检查。[HCTL 图纸](../Datasheet/Connector_Electromechanical/HC-XH-4A-G_HCTL.pdf) · [XFCN 图纸](../Datasheet/Connector_Electromechanical/PZ254V-12-4P_XFCN.pdf) · [XINLAIYA 图纸](../Datasheet/Connector_Electromechanical/XY2500R-G-3.5-3P_XINLAIYA.pdf)
- YXT 第 4 页的信号铜长为 (0.50) mm，1.90 mm 尺寸线跨信号焊盘内缘。DIM C 定位实体固定脚，PCB 铜皮另由 1.45 与 0.90 mm 定位。按图重算得到信号行 Y=±1.20 mm 和固定铜皮 X=±3.20 mm。0.045 mm 阻焊扩展保留约 0.080 mm 阻焊桥。C0.30 外角用包围矩形，两排触点的奇偶编号为库约定，配对连接仍需核对。[YXT 图纸](../Datasheet/Connector_Electromechanical/YXT-BB10-24S-02_YXT.pdf) · [YXT 离线结果](../components/connector/YXT_YXT_BB10_24S_02/audit/offline_preflight.json)
- Hanxia 两张图的标题栏料号与订货号仅有分隔符差异，正文缺少可提取的 REV 字段，且图页超过低文本门槛。YIYUAN 第 1 页有 499 个非空白可提取字符，料号和版次位于矢量标题栏。现行 R1-SPEC-002 对这一类图纸不能自动核对身份。规则继续保持 BLOCKER。可评估让视觉来源引用明确的标题栏区域，并单独验证经过分隔符规范化的等价料号。需用正反例验证区域与料号对应，不能以整页存在图形作为身份依据。[Hanxia 图纸](../Datasheet/Connector_Electromechanical/HX-SH-1.0-5PWT_Hanxia.pdf) · [YIYUAN 离线结果](../components/switch/YIYUAN_YTS58L250DWS/audit/offline_preflight.json)
- 本批 13 件通过 `validate-spec` 和 `build-3d`。离线 R1、R3、R4 中 12 件共 259 PASS、41 NA、0 BLOCKER、0 WARNING。YIYUAN 的 R1-SPEC-002 保留 1 个阻断。R3 使用序列化 AD23 作业几何，R4 使用 FreeCAD 独立回读的归档 STEP。采用现有审查代码及阈值，验证范围为离线流程。

### LL-0018 混合引脚与偏心机械包络

- XT30(2+2) 有 Ø1.60 mm 电源针和 0.60 mm 方形信号针。旧 R3-PCB-009 将封装默认值用在每个成品孔上，导致 Ø1.10 mm 信号孔被误判为干涉。按焊盘号声明 0.848528 mm 信号针插入对角线后，电源和信号的直径差分别为 0.20 和 0.251472 mm。回归同时验证两类孔干涉时均会失败。[XT30 离线预检](../components/connector/AMASS_XT30_2_2_PB_M_G_B/audit/offline_preflight.json)
- XT30 图纸的 11.30 mm 从插合面量到电源针尾端。扣除 2.50 mm 焊尾后，PCB 上方高度为 8.80 mm。PCIE-52P52H 的定位孔连线与本体 Y 中心相差 0.40 mm。SMN-303 的 13.72 mm 本体轮廓居中，含端子的 14.50 mm 包络中心偏向端子侧 0.39 mm。坐标偏移在 Spec 中声明，归档 STEP 经独立回读通过。[PCIE 离线预检](../components/connector/XUNPU_PCIE_52P52H/audit/offline_preflight.json) · [SMN 离线预检](../components/connector/XUNPU_SMN_303/audit/offline_preflight.json)
- 三件的 R1、序列化作业 R3 和归档 STEP R4 均为 0 BLOCKER、0 WARNING。四个 NPTH 孔均按 LL-0016 保留阻焊开窗并关闭钢网。这批为离线预检，原生库及 R6 由主机发布流程核对。

### LL-0019 图片厂牌与非对称散热焊盘

- XINGLIGHT 三份手册的第 1 页厂牌是图片，正文可核对料号和封装，PDF 时间戳为 2025-09-08。R1-SPEC-002 核对视觉来源同页的厂牌图像 SHA-256，并继续校验料号、版次及封装。添加手册实际印出的 `-VB` 尾缀和 `-WS2812B` 对 `-2812B` 的受限别名，错误系列或相似尾缀仍会被拦截。[ADR-011](DECISIONS.md#adr-011-原厂手册的文本与视觉溯源) · [XINGLIGHT 预检](../components/discrete/XINGLIGHT_XL_2020RGBC_2812B/audit/offline_preflight.json)
- AOD2610 的 TO-252AA 图只给机械轮廓。旧 Spec 模型拒绝归为 IPC 的显式焊盘，且自定义 STEP 声明散热端后只检查该端的投影。手工推导记录在第 6 页来源，R1-SPEC-004 验证依据，R3 复核显式几何和四分窗钢网，R4-3D-004 核对全部三个电气端。实测 G、D、S 偏差分别为 0.040、0、0.040 mm，计划钢网覆盖 60.0010%。[ADR-004](DECISIONS.md#adr-004-焊盘来源与-nominal-计算) · [AOD2610 预检](../components/discrete/VBSEMI_AOD2610/audit/offline_preflight.json)
- SOD-123 STEP 采用手册允许的 0.40 mm 焊脚长度，在标称 3.65 mm 跨度下实测两个焊脚均偏 0.050 mm。Nationstar LED 保留 0.43 mm 端接金属和名义外形，使用 0.14 mm 外侧着座条使接触中心偏差为 0.045 mm。T 形标记的两段共边，避免重叠切割改变阴极带独立实体的体积。[SOD-123 预检](../components/discrete/DIODES_1N4148W_7_F/audit/offline_preflight.json) · [Nationstar 预检](../components/discrete/NATIONSTAR_NCD0603B1/audit/offline_preflight.json)
- 9 件分别通过 `validate-spec` 和 `build-3d`。225 条离线审查结果为 191 PASS、34 NA、0 BLOCKER、0 WARNING。R3 基于序列化 AD23 作业，R4 基于 FreeCAD 独立回读归档 STEP。相关 Phase 3 用例 72 项通过，覆盖图像证据缺失、错误别名、显式焊盘来源和散热端以外的电气端。[审查回归](../tests/test_phase3_auditor.py) · [审查规则](../rules/audit_rules.yaml)

### LL-0020 原生槽孔与 SHX 标题栏

- 原有 Spec 和作业仅传递圆孔直径，椭圆铜焊盘无法表达冲压外壳焊脚的真实成品槽。新增槽长、槽角、原生孔形、独立二进制回读和 2D 叠图。用竖直镀槽、水平非镀槽、180° 等价角度、越界尺寸、短轴或长轴焊环不足及旧作业验证。非镀定位槽采用阻焊开窗、关闭钢网。[ADR-012](DECISIONS.md#adr-012-ad23-原生成品槽孔) · [MC-107DMS 预检](../components/connector/HANBO_MC_107DMS/audit/offline_preflight.json) · [TYPEC-303 预检](../components/connector/XUNPU_TYPEC_303_ACP16/audit/offline_preflight.json)
- YIYUAN 第 1 页有 499 个可提取非空白字符及 1,920 条矢量路径，SHX 标题栏给出订货号和 Rev A1。MC-107DMS 同页有 6,011 条路径，XINLAIYA 有 298 条且图纸未标版次。R1-SPEC-002 依据匹配文件名、标题栏视觉核对来源和同页矢量路径门槛接受，回归覆盖错料号、199 条路径、缺失标题栏来源和正文模式。[YIYUAN 预检](../components/switch/YIYUAN_YTS58L250DWS/audit/offline_preflight.json) · [审查回归](../tests/test_phase3_auditor.py)
- MC-403L68-Z10 第 2 页的 6.68 mm 标注指向信号铜中心，换算 Y=+3.28 mm。TYPEC-503DSL 第 1 页底视图的定位柱与 B 排同侧，第 2 页顶视图定位孔在上排。顶视上排为 B1 至 B12，下排为 A12 至 A1。上槽比定位孔高 0.17 mm，两槽排相距 2.94 mm，中心 Y 为 +1.47 mm 和 -1.47 mm。[Hanbo Spec](../components/connector/HANBO_MC_403L68_Z10/spec.yaml) · [XUNPU Spec](../components/connector/XUNPU_TYPEC_503DSL_ACP24/spec.yaml)
- 九件连接器及 YIYUAN 完成 Spec、STEP 和离线预检。R1 读取原始 PDF，R3 读回序列化 AD23 作业，R4 用 FreeCAD 独立回读归档 STEP。共 225 PASS、25 NA、0 BLOCKER、0 WARNING。原生库的保存回读、内嵌 STEP 与 R6 由主机发布流程核验。[XINLAIYA 预检](../components/connector/XINLAIYA_XY2500R_G_3_5_3P/audit/offline_preflight.json) · [Hanxia 预检](../components/connector/HANXIA_HX_SH_1_0_5PWT/audit/offline_preflight.json)
- 本批全量 pytest 通过 336 项，另有两项 Phase 0 台账测试读取受保护的 `memory/CATALOG.yaml` 时返回 `PermissionError`。槽孔、孔余量及数据手册身份的最终定向回归通过 109 项。[定向回归](../tests/test_phase3_auditor.py)

### LL-0021 环形声孔焊盘与直插件伸出高度

- GSA3526 手册第 8–9 页把 GROUND 画成 Ø1.625/Ø1.025 mm 环形触点，并在中心留出声孔。实心圆焊盘或按圆心查询铜覆盖会误判。环铜、阻焊、四段钢网和 NPTH 现分别解算，圆头端点间的钢网桥宽为 0.20 mm。以 Ø0.60 mm NPTH 计算的铜净距为 0.2125 mm，阻焊桥为 0.1625 mm。[Spec](../components/sensor/INGHAI_GSA3526H10_B26_4P/spec.yaml)
- 同一 Z 切片可能出现与环形触点同心的基板岛。独立 R4 按实际铜环覆盖选择候选投影，回归同时注入中心填实、缺铜环、锚点局部覆盖和铜环碰到第二焊盘的故障。叠图用相反绕向绘制内外轮廓，保留孔洞。[回归](../tests/test_annular_smd.py)
- GSA3526 手册第 14 页印刷 Rev A。R1 支持抽取文本中先列三个版次表表头、再列版次值的顺序。厂牌仍由第一页的原嵌图哈希及视觉来源共同核对。[预检](../components/sensor/INGHAI_GSA3526H10_B26_4P/audit/offline_preflight.json)
- AD23 实机回读发现：`TopLayer` 贴片焊盘会忽略 DelphiScript 设置的 `Pad.IsTenting_Top := True`（仅 `MultiLayer` 孔焊盘生效），导致保存后的锚定焊盘仍带 `TopSolder` 开窗并触发 `R3-PCB-001` 与 `R3-PCB-005` 自碰撞。修复为锚定焊盘保留 `solder_mask_enabled`（扩展取 `min(0, exp)`，完全落入主 `TopSolder` 环内）并在 `mask_windows` 中与 `copper_clearance` 对称归并单一覆盖的锚定焊盘开窗。实机二次发布 43/43 PASS。[GSA3526 发布报告](../components/sensor/INGHAI_GSA3526H10_B26_4P/audit/publish-20261207-142448-668_chz2/audit_report.md)
- AUGO 手册第 1 页用户确认 H=4.20 mm，STEP 顶部在 7.20 mm，塑胶顶面在 3.00 mm。按侧视图 2.37 mm 刀片（18.36 pt）与 2.50 mm 间距（19.38 pt）精确标定 7.75 pt/mm 比例后，孔内尾针柄为 0.60 × 0.50 mm（名义对角线 0.781 mm，±0.10 mm 公差上限 0.922 mm，相对 Ø1.00 mm 推荐成品孔保留正余量），下方 0.89 mm 宽倒刺为过波峰焊防脱卡脚。GSA4030 四条外围 GND 铜带全部编号为 `5`（`multiple_pads: ['5']`），实现 AD23 原理图到 PCB 自动挂网无需手动 Pin Map。
- 三件（`INGHAI_GSA3526H10_B26_4P`、`INGHAI_GSA4030H10_F26_4P`、`AUGO_B01M_R1_10P`）均已通过宿主机 AD23 实机发布与全量 43/43 R1–R6 独立审查（0 BLOCKER、0 WARNING），总库达 108 件无损通过。105 个既有 Spec 重新解算与改动前逐字节一致。[ADR-013](DECISIONS.md#adr-013-ad23-环形贴片焊盘与非金属化声孔) · [GSA4030 发布报告](../components/sensor/INGHAI_GSA4030H10_F26_4P/audit/publish-20261207-142527-xrnec0s8/audit_report.md) · [AUGO 发布报告](../components/connector/AUGO_B01M_R1_10P/audit/publish-20261207-142542-bagd7yi1/audit_report.md)

### LL-0022 沉板 RJ45 的板边开槽参考线

- HCTL HC-RJ45-055-7 Rev. A 第 1 页的 `SECTION A-A` 与 `PAD AREA (TOP VIEW)` 给出 2.70 mm 沉板深度及板边定位依据。原参考框生成器只支持本体矩形，无法表达这款连接器的 14.50 × 10.40 mm U 形槽、板边对齐及外围避让。用户批准后，本器件在 Spec 中以八条中心线表达该图形。 [原厂图纸](../Datasheet/Connector_Electromechanical/HC-RJ45-055-7_HCTL.pdf) · [Spec](../components/connector/HCTL_HC_RJ45_055_7/spec.yaml)
- 自定义段须在 `include_reference_outline` 启用并填写 `reference_outline_reason` 时声明。R3-PCB-011 继续按现行阈值逐段双向匹配中心线和线宽，同时核对图元类型与数量。现有设计规范和审查规则已覆盖该特例。回归覆盖缺少启用标志、零长、默认及指定线宽、U 形槽、缺段及偏移段。108 份既有 Spec 的符号与封装解算摘要逐一一致。 [ADR-003](DECISIONS.md#adr-003-ad23-机械层与层配对) · [Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py)
- 以侧视图矢量量得屏蔽插脚约 0.60 mm 宽，结合材料注释的 0.20 mm 厚度，名义插入对角线为 0.63246 mm。图纸未单列插脚宽度公差。按原厂 Ø1.00 mm 成品孔，R3-PCB-009 得到名义直径差 0.36754 mm。离线 R1、R3、R4 共 23 PASS、2 NA、0 BLOCKER、0 WARNING。R3 输入为序列化作业的封装几何，R4 输入为 FreeCAD 独立回读的归档 STEP。 [预检](../components/connector/HCTL_HC_RJ45_055_7/audit/offline_preflight.json) · [叠图](../components/connector/HCTL_HC_RJ45_055_7/audit/RJ45_8P8C_MID_HCTL_055_7.overlay.png)
- 宿主机 AD23 实机发布与全量 43/43 R1–R6 独立审查通过（0 BLOCKER、0 WARNING），总库达 109 件无损通过（仅本沉板 RJ45 在 `Mechanical 1` 含经批准的 8 条板边开槽与避让线，其余 108 件均保持 `Mechanical 1 = 0`）。[实机发布报告](../components/connector/HCTL_HC_RJ45_055_7/audit/publish-20261207-145024-bimsge52/audit_report.md) · [实机叠图](../components/connector/HCTL_HC_RJ45_055_7/audit/publish-20261207-145024-bimsge52/overlay.png)

### LL-0023 多色 STEP 与正交配准

- 日期 2026-12-07。关联 USB Type-C MC-107DMS、沉板 HC-RJ45-055-7 和 Amass XT30(2+2) 展示模型。
- XT30 上下翻转后，整件包络与四个着座截面中心仍可同时匹配。翻到顶面的圆形焊尾还能通过通用 Pin 1 圆柱面筛选。独立 FreeCAD 测得主体底面偏离安装面 2.50 mm。候选排名增加主体坐面和主体顶面误差后，正确姿态排在首位。
- XCAF 通过父装配变换移动原有零件和面样式。CadQuery 输出可能包含同名父子装配，烘焙新增父级时为冗余源装配赋独立名称，避免再次读入时的名称冲突。器件脚本的 CAD 内核测量由独立 FreeCAD 进程复核。
- R4-3D-001–005 的判据与阈值沿用现行规则。新增离线上下文将 R4 用于独立 STEP 和解析出的 Spec 焊盘。三件样模各 5 PASS、0 BLOCKER。24 种正旋转逐一对比 FreeCAD 的 `_brep.placed`，并对 SMD、THT 和混装样本施加大偏移与正交旋转做回归。[ADR-014](DECISIONS.md#adr-014-cadquery-彩色全特征-3d-建模与外部-step-自动配准) · [回归](../tests/test_cadquery_and_align.py)

- MC-107DMS、HC-RJ45-055-7 和 XT30(2+2) 样模已迁入 `components/connector/*/model3d.py`。自第三批 `#101` 起的全工作区选型门禁已写入 `AGENTS.md` 和 ADR-014，同步 `.agents/rules/core-goal-and-gate.md`、`.agents/skills/add-component/SKILL.md` 的补丁随迁移交接。[ADR-014](DECISIONS.md#adr-014-cadquery-彩色全特征-3d-建模与外部-step-自动配准)

### LL-0024 Batch 3A 订货模板、齐平极性带与漏极焊盘

- Diodes 两份手册各在第 1 页给出订货模板，具体基础料号在第 2 页。旧别名校验拒绝拼接后的 `-7-F` 和 `Q-7-F`。R1-SPEC-002 在正文模式下核对显式基础料号和模板，并比较拼接后的完整 MPN。回归覆盖两个实际订货号、错误后缀和缺失模板。[订货号回归](../tests/test_phase3_auditor.py)
- CadQuery 的矩形阴极带缺少圆柱面，且旧矩形分支仅接受 `custom_primitives`。新增 `model3d.polarity_band` 声明，沿用离散实体位置、包络、体积和极性侧的核对。R4-3D-005 回读导出的 STEP，缺失和反向极性带回归均被拦截。[STEP 回读回归](../tests/test_cadquery_and_align.py) · [ADR-014](DECISIONS.md#adr-014-cadquery-彩色全特征-3d-建模与外部-step-自动配准)
- Infineon BSC030N08NS5 Rev. 2.3 第 10 页给出四个漏极端与裸露引线框，第 12 页以同一块铜覆盖四个端子及散热片，第 1 页注明其共同的 D 功能。Spec 将 D 接到单一 PCB 焊盘 5，STEP 保留四个漏极指形端子。第 12 页钢网窗口在漏极铜上的总覆盖率为 53.566%。离线作业图元已验证该映射，保存库中的网表映射由主机发布核对。[Infineon Spec](../components/discrete/INFINEON_BSC030N08NS5/spec.yaml)
- 2026-12-08，#108 `VISHAY_BZT52C16_E3_08`。Vishay 86342 Rev. 1.1 第 1 页印出 `BZT52C2V2-E3-08 to BZT52C75-E3-08`，第 2 页列出 `BZT52C16`。旧 R1-SPEC-002 仅查找逐字印出的 `(Type Number)` 模板。新增范围路径，要求独立印出的基础型号、两个相同订货后缀、至少四位共同系列前缀及不同的数字开头成员，并继续核对拼接后的完整 MPN。数字开头的限制区分同页使用相同后缀的 `BZT52B` 系列。[Vishay 数据手册](../Datasheet/Discrete_Passive/BZT52C16-E8-08_Vishay.pdf) · [ADR-011](DECISIONS.md#adr-011-原厂手册的文本与视觉溯源)
- 第 1 页的编号电路图将 Pin 1 定义为阳极，将 Pin 2 定义为阴极。旧 R4-3D-005 以 Pin 1 所在端核对矩形极性带。双引脚二极管现在按唯一阴极的同侧焊盘中心判定，位置、包络、体积及唯一性校验继续适用。回归覆盖两种编号、阳极端误置、同号焊盘跨侧或居中，以及错误订货后缀、相邻系列、缺失基础型号和缺失范围。[审查回归](../tests/test_phase3_auditor.py) · [ADR-014](DECISIONS.md#adr-014-cadquery-彩色全特征-3d-建模与外部-step-自动配准)
- #108 离线以 AD23 序列化作业检查符号和封装，以独立 FreeCAD 回读临时 STEP。R1–R4 共 28 PASS、4 NA、0 BLOCKER、0 WARNING，STEP 为 AP214 且含三种不同 RGB 颜色。阴极带位于右端，匹配一个实体。`python -m pytest -q tests/test_phase3_auditor.py tests/test_cadquery_and_align.py` 共 255 PASS，退出码 0。[Vishay Spec](../components/discrete/VISHAY_BZT52C16_E3_08/spec.yaml)

### LL-0025 结构化订货表的分段料号

- Littelfuse 0452 的第 1 页列出 Amp Code，第 3 页列出系列及后缀。STM32G473 的第 2 页表 1 列出基础型号，第 225 页表 119 列出封装、温度档位和包装代码。旧版整串、别名及模板路径无法验证这两种分栏写法，12 份保险丝及 3 份 MCU Spec 因此触发 R1-SPEC-002。[Littelfuse 手册](../Datasheet/Protection_ESD/0452-Series_Littelfuse.pdf#page=1) · [ST 手册](../Datasheet/MCU_SoC/STM32G473_ST.pdf#page=225)
- R1-SPEC-002 采用 `datasheet_mpn_tokens` 验证原文中的独立代码，保留前导或尾随小数点，按声明顺序拼接并忽略大小写核对完整料号。Spec 要求至少两段、首段至少四个字母或数字，且与料号别名及订货模板互斥。规则维持 BLOCKER。回归覆盖两份原厂 PDF、错拼、短前缀、缺失代码及相邻字符误匹配。[ADR-011](DECISIONS.md#adr-011-原厂手册的文本与视觉溯源) · [审查规则](../rules/audit_rules.yaml) · [Spec 回归](../tests/test_phase1_spec_and_3d.py) · [审查回归](../tests/test_phase3_auditor.py)
- 更新的 15 份 Spec 均通过 `validate-spec` 和 R1-SPEC-002。离线 R1–R4 共 408 PASS、72 NA、0 BLOCKER、0 WARNING。R2、R3 核对序列化作业，R2 字体采用构建脚本指定值。R4 由 FreeCAD 独立量测组件 STEP 或临时导出的保险丝 STEP。Phase 1 和 Phase 3 指定回归共 299 项通过，退出码 0。

### LL-0026 Group B 原厂超细间距焊盘

- 两件 GigaDevice 的 0.35 mm 节距及 0.23 mm 焊盘宽度使名义铜距为 0.120 mm。#156 图 5-10（PDF 第 110 页）为四边各 12 脚，#157 图 5-12（第 139 页）在左右各 10 脚、上下各 14 脚。采用原图长圆焊盘并设 0.02 mm 阻焊扩展，最小阻焊桥均为 0.080 mm。[#156 离线预检](../components/ic/GIGADEVICE_GD32E513CCO6/audit/offline_preflight.json) · [#157 离线预检](../components/ic/GIGADEVICE_GD32F503CEO7/audit/offline_preflight.json)
- #160 图 45（第 105 页）的八个单切角焊盘使用 AD23 原生长圆焊盘，保留图示中心及尺寸包络，实测角部铜距 0.124264 mm。R1-SPEC-002 从第 115 页订货信息核对 `STM32G031`、`G`、`8`、`U`、`6`。#285 AN-040001 图 6（第 5 页）给出 0.140 mm 名义铜距，使用通用下限并按用户批准豁免工艺裕量告警。[#160 离线预检](../components/ic/ST_STM32G031G8U6/audit/offline_preflight.json) · [#285 离线预检](../components/sensor/MDT_TMR4101/audit/offline_preflight.json)
- 原门禁无法用 WARNING 豁免保留铜距低于 0.127 mm 的原厂几何。R3-PCB-003 现在以 Spec 声明的下限审查已批准的推荐图，R3-PCB-004 保留独立的 0.15 mm 告警和用户批准记录。回归覆盖区间边界、来源限制、缺少理由、0.115 mm 缺口及 0.120 mm 在声明前后的结果。#157 与 #285 的机械端子中心和 PCB 焊盘中心不同，按物理端子包络核对独立 STEP 投影。[ADR-015](DECISIONS.md#adr-015-原厂超细间距焊盘的铜距工艺豁免) · [审查回归](../tests/test_phase3_auditor.py)
- 四件均通过 `validate-spec`。序列化 AD23 作业与独立 FreeCAD 1.0 回读的 R1–R4 预检共 111 PASS、13 NA、4 WAIVED、0 BLOCKER、0 未豁免 WARNING。313 份 Spec 的符号名和封装名无重复，四件的 TopLayer SMD 阻焊开窗均启用。Phase 1 与 Phase 3 回归共 315 项通过，退出码 0。主机发布时继续执行原生库保存验证、STEP 内嵌核验和 R5–R6。

### LL-0027 AD23 原生多单元符号的计数和归属

- 2026-12-08。主机 AD23 探针显示，新组件的 `Comp.PartCount` 初始为 0，代表一个隐式单元。首次调用 `AddPart` 后内存计数为 2，保存的 `RECORD=1` 为 `PARTCOUNT=3`。矩形和引脚通过 `OWNERPARTID` 区分各单元。此前只生成一个本体，单单元样本无法覆盖原生计数差异或单元间坐标重合。
- 沿用既有规则 ID，逐单元核对引脚属性、重叠、方向分组和矩形。离线回归覆盖单单元作业兼容、多单元二进制和文本引脚回读，以及计数、归属和本体故障。313 份现有 Spec 的完整作业与此次变更前逐字节一致。实机保存重开验收留待独立候选库执行。[ADR-016](DECISIONS.md#adr-016-ad23-原生多单元原理图符号) · [作业回归](../tests/test_phase2_ad_builder.py) · [保存库回归](../tests/test_phase3_auditor.py)

### LL-0028 核心板的跨边角端子和手册缺行

- 2026-12-08，#183 Industio IDO-SOM7609-S1 的六个订货型号。V1.0 手册第 40 页 §5.2 从 75 跳到 77。按引脚编号列和 Pin Name 单元格提取了 299 行并与 300 个物理端子清单比对。原厂载板参考原理图第 4 页 U7 标明 75 为 USB2_OTG1_DM、76 为 USB2_OTG1_DP。Spec 保留第 40 页已印的 USB2_HOST1_DM，并补录配对的 USB2_HOST1_DP。R1-SPEC-003 核对引用页，R1-SPEC-006 核对 Spec 与焊盘的完整映射。继续逐件核对上游手册缺行和独立原厂证据。 [规格书](../Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio.pdf#page=40) · [载板参考图](../Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Carrierboard-Ref-SCH-V1A.pdf#page=4)
- 0.650 mm 宽、1.00 mm 节距的 LCC 在同边铜距为 0.350 mm，0.050 mm 阻焊扩展时同边阻焊桥为 0.250 mm。四个跨边角部的最小铜距只有 0.169974 mm，原始阻焊扩展使其减至 0.069974 mm，R3-PCB-005 未通过。仅对 1/152、38/39、76/77、114/115 的八个端子减至 0.045 mm，阻焊桥增至 0.079974 mm。载板铜几何沿用原尺寸。现有 R3-PCB-003、004、005 已覆盖此条件。
- LCC 模块端子中心距原点 19.625 mm，载板端子中心距原点 19.800 mm。Spec 分别声明物理端子和载板焊盘，整件包络 40.50 mm 以本体为准，庭院计算再并入伸出至 20.750 mm 的载板铜。现有 R4-3D-002 和 004 可分别验证机械包络与 300 个端子投影。离线复现使用 Spec、序列化作业和独立 FreeCAD 回读。多单元及物理端子既有回归 11 项通过。 [样本 Spec](../components/ic/INDUSTIO_IDO_SOM7609_S1_D4E64_C/spec.yaml) · [原生多单元回归](../tests/test_phase2_ad_builder.py) · [物理端子回归](../tests/test_phase1_spec_and_3d.py)

### LL-0029 FCCSP698L 引脚溯源、方向与离线性能

- Table 2-1 的 `1AD20`–`1AD24` 在第 31 页断行，`1D15` 的信号名从第 35 页续至第 36 页。按文字流和表格列坐标分别提取，引脚号、信号名及起始页 698/698 一致。Fig.2-3 经底视镜像后，绿、蓝、品红三组分别核对 173、309、216 个图中圆心。跨组最小中心距为 0.500 mm。[RK3576 手册](../Datasheet/MCU_SoC/RK3576_Rockchip.pdf) · [RK3576 Spec](../components/ic/ROCKCHIP_RK3576/spec.yaml)
- 原解算从首个符号引脚推断字母数字 Pin 1，导致多单元作业把 A1 丝印放到下半区，R3-PCB-013 当时仍通过。显式声明 `pin1_designator: A1` 后，作业的 A1 焊盘为 (−7.70, +8.25) mm，丝印点为 (−8.625, +8.25) mm。R3-PCB-002 按声明查焊盘，R3-PCB-013 增加象限或侧边核对。[ADR-017](DECISIONS.md#adr-017-字母数字-pin-1-与密集焊球阵列) · [回归](../tests/test_phase3_auditor.py)
- 初版 STEP 在 FreeCAD 180 s 限时内未完成回读。使用可解析的球面肩部和柱面赤道，单一 Compound 保留 698 个独立焊球。取消 CadQuery 端重复切片，FreeCAD 继续从导出件切取真实 BRep。密集阵列使用绝对偏差网格，R3 间距计算保留实际轮廓并筛除远端候选。适用的工艺与 R4 几何阈值沿用既有规则。[CadQuery 回归](../tests/test_cadquery_and_align.py)
- 最终离线预检 25 PASS、4 NA、0 BLOCKER、0 WARNING、0 WAIVER。AP214 含 3 种颜色和 700 个有效实体，698 个接触中心最大 XY 偏差为 0.00000000 mm。CadQuery 建模及导出 5.947 s，FreeCAD 独立回读 39.977 s，全程含预览 79.300 s。指定回归 18 项通过。原生 AD23 保存重开、内嵌核验和 R5–R6 留待正式候选库发布。

### LL-XXXX 问题标题

- 日期（YYYY-MM-DD）
- 关联器件（`<category>/<part_id>`）或受影响范围
- 现象与复现证据（日志、手册页码、库版本、审查报告或叠图）
- 根因与漏检原因
- 代码或规范修复及验证结果
- 新增或升级的规则 ID，或维持现行规则的依据
- 回归测试路径、执行命令和结果
- 关联 ADR 或工程目标变更（适用时）

### LL-0030 Wave 4 细间距端子、连体固定件与侧拨 DIP

- Panasonic AXE530127 的旧信号焊脚中心为 Y = ±1.16 mm，铜图中心为 ±1.20 mm。旧模型以简单长方体表示焊尾，允许偏差内的中心偏移仍可能通过 R4-3D-004。本波目标为 0.000 mm，在 Spec 外部几何中按既定器件跨度确定脚尖，并以焊盘中心镜像求出焊踵。焊脚底部保留 0.02 mm 等截面直段，避免弯折从 Z = 0 起始时使有限厚度的着座切片中心随之偏移。原厂未标注的局部成形尺寸采用图纸近似。[BTB 成形截面](../components/connector/HRS_DF12NB_20DS_0_5V_51/btb.py) · [共用折弯截面](../components/connector/HRS_DF12NB_20DS_0_5V_51/mechanics.py)
- Panasonic A4S 每端两个焊脚属于同一固定件实体。按实际 STEP 的 Z = 0 截面逐个匹配机械焊盘。DP-02RP 和 SMQP-04B-TP 保留现有 Spec 的含拨杆包络，由相邻的导向筋达到规定 XY 边界，壳体底面保持在名义着座基准。[DIP 模型](../components/switch/HROPARTS_DP_02RP/dip.py)
- 既有规则已覆盖包络、着座、信号对位与 Pin 1。机械固定脚与电气端子适用范围不同，在本波离线预检中补测固定脚，通用 R4 规则及阈值保持原样。16 件独立回读结果为 0 BLOCKER、0 WARNING，所有电气端子与固定脚的最大中心偏差均为 0.000 mm。[独立预检报告](../components/connector/HRS_DF12NB_20DS_0_5V_51/audit/wave4_adr014_preflight.json)

### LL-0031 ADR-018 原生图元与 Windows 原子替换

- 2026-12-09，ADR-018 试发布与线宽实机核验。AD23 DelphiScript 中 `TSize` 的四个枚举依次为 `eZeroSize`（`LINEWIDTH=0`，1 px 极细线）、`eSmall`（`LINEWIDTH=1`，10 mil，与原理图引脚等宽）、`eMedium`（`LINEWIDTH=2`，30 mil，在 200 mil 分立符号上会过粗糊连）、`eLarge`（`LINEWIDTH=3`）；`eSmallest` 在 AD23 脚本中未声明。用 `MapSchLineWidth` 的 `if … else if` 依次映射，并避免 `case … else` 多语句缺少 `begin … end`。全套 27 类图元模板统一为：所有主体轮廓/连线/圆环/二极管三角/阴极条/极板/开关拨片统一使用 `1`（`eSmall`，与引脚无缝等粗衔接），仅实心深色小箭头与节点圆点使用 `0`（`eZeroSize`，避免圆角端帽变钝），BJT/MOSFET 外圆半径设为 `100 mil` 令引脚直接贴合圆周无悬空缝隙，杜绝使用 `2`（`eMedium`）。
- `SchPrimitiveCount` 用 `Obj : Variant` 接收迭代器返回的对象。原生矢量图元可能不实现 `ISch_BasicContainer`，用该接口接收会使保存重开验证失败。图元创建同样使用 `Variant`。五件试发布均取得 43/43 规则结果。离线解析回归覆盖四种保存图元及 ASCII 脚本，原生接口兼容性由重开核对验证。[ADR-018](DECISIONS.md#adr-018-ad23-原生矢量图形符号) · [图形回归](../tests/test_adr018_symbol_graphics.py)
- 约 66 MB 的 PcbLib 在原子替换时偶遇 `[WinError 5] Access is denied`，与 Defender 或索引器短时占用相符。替换及回滚共用 `_replace_with_retry`，仅对 `PermissionError` 每隔 0.4 s 重试，最多 8 次尝试，耗尽后传播原错误。R2 与 R6 沿用现行规则 ID 和判据。批量原理图发布仅扩展 R6 的声明变更集合，R6-REG-005 覆盖全部既有封装。[替换和 R6 回归](../tests/test_batch_sch_publish.py)

### LL-0032 旧版封装同名焊盘拼接

- 2026-12-09。Phase 1 任务盘点指出 45 个历史封装受影响，代表样本为 MPS MP4582GQVE-Z。单个矩形铜焊盘被拆成同编号重叠的小矩形；L、U、T 形铜及 0.15 × 45° 倒角由矩形重叠和 0.05 mm 阶梯细条近似。旧流程缺少独立的 `dimensions.physical_terminals`，曾通过移动或拆分铜焊盘迁就 R4-3D-004。此前同编号铜间距有意跳过，焊盘匹配只确认保存结果符合 Spec，因此同名拼接可通过门禁。[代表 Spec](../components/power/MPS_MP4582GQVE_Z/spec.yaml)
- 使用物理端子声明提供 STEP 对位基准。单矩形恢复为一个 Pad。异形焊盘以 ADR-019 的原生铜、阻焊和钢网区域保存真实多边形。新增永久门禁 R3-PCB-014，对同层同编号重叠及相接的原生 Pad 阻断发布，并核对自定义焊盘的定位 Pad 开窗标记及区域覆盖。旧版环形铜继续按圆弧规则审查。[ADR-019](DECISIONS.md#adr-019-ad23-原生多边形焊盘与批量封装发布) · [审查实现](../tools/auditor/pcb_rules.py)
- AD23 实机探针确认 `eRegionObject`、`PCBContourFactory` 和保存重开的图元计数，并解码 type 11 的 V7 层名和双精度坐标。自动回归以该格式构造区域记录，复现重叠、相接、合法分离端子、倒角、开窗、R4 接触、R6 未声明图元修改及批量回滚。[ADR-019 回归](../tests/test_adr019_custom_pad_regions.py)
- `MPS_MP4582GQVE_Z` 实机保存后，AD23 的 SMD 定位 Pad 需要通过手动阻焊扩展缓存禁用开窗。`solder_mask_enabled=false` 时，`ad23_builder.pas` 设置 `PadCache.SolderMaskExpansion := MilsToCoord(-99999)`。`pcblib_parser.py` 将原始扩展值 `<= -990_000_000` 识别为 `mask_disabled`，按 `tenting_top = bool(data[1] & 32) or mask_disabled` 回读，并将 `solder_mask_exp_mm` 归零。由此 R3-PCB-014 可核对定位 Pad，仅保留原生阻焊 Region 作为开窗。实机发布结果为 17 个 Pad、18 个 Region，Pin 1 的 0.15 × 45° 倒角最大匹配偏差为 0.0000015 mm，44 条 R1–R6 通过。现有 R3-PCB-014 已核对定位 Pad 的开窗标记，无需修改规则阈值。回归涵盖实际哨兵值、阈值及阈值上方的普通扩展。[AD23 构建脚本](../tools/ad_builder/scripts/ad23_builder.pas) · [PcbLib 解析](../tools/auditor/pcblib_parser.py) · [边界值回归](../tests/test_adr019_custom_pad_regions.py)

### LL-0033 二极管系列表头、串联中点与端子定位

- 2026-12-09。ES2DF 的全码在 JSCJ Rev. 1.1 第 1 页由 ES2 合并表头与 DF 列共同给出。PDF 正文没有完整的独立 ES2DF 字串。R1-SPEC-002 增加按页检验分组表头和所属后缀列的证据，继续核对完整 MPN、厂家、封装和版次。回归覆盖正确变体、标记占位符、额定值误作后缀、错页及无关表头。[手册](../Datasheet/Discrete_Passive/ES2DF_JSCJ.pdf#page=1) · [审查回归](../tests/test_phase3_auditor.py)
- BAT54S 的第 1 页串联图显示 1=A1、2=K2、3=K1/A2。新增原生模板，现有 R2-SCH-007 可核对两颗二极管、连接线和中点圆点。首轮 STEP 预检因把第 3 页的 e=0.95 mm 填入 `pitch`，将两颗同排端子的中心错置在 Y=±0.475 mm。更正为 e1=1.90 mm 后回读通过。三脚 SOT-23 的标准解算以同排两脚距离为 `pitch`。[手册](../Datasheet/Discrete_Passive/BAT54S_JSCJ.pdf#page=3) · [图形回归](../tests/test_adr018_symbol_graphics.py)
- Diodes SOD123 的原厂典型几何把金属接触中心放在 X=±1.675 mm，推荐铜中心是 X=±1.575 mm。JSCJ SMAF 对应 X=±1.800 mm 与 X=±1.825 mm。分别声明物理端子和推荐焊盘，使独立回读以接触中心对位并核验其所在铜区。现有 R4-3D-004 和铜图规则已覆盖，几何阈值沿用现行值。三件 STEP 预检均通过。[SOD123 Spec](../components/discrete/DIODES_BZT52C5V6_7_F/spec.yaml) · [SMAF Spec](../components/discrete/JSCJ_ES2DF/spec.yaml)
- Windows 上候选库全量门禁通过后，正式 `Common.PcbLib` 的 `ReadOnly` 属性仍会使原子替换报 `WinError 5`。检查了该属性及 Git LFS 的 `lockable` 状态，并通过写前备份的 SHA-256 核对双库回滚。针对本次获授权的本机写库，在重试期间临时赋予该文件写属性，结束时恢复原属性。R6 仍核对候选库结构与双库基线，发布后校验实际写入字节。重试无需放宽门禁或延长瞬时占用重试时间。[BAT54S 首次事务结果](../components/discrete/JSCJ_BAT54S/audit/publish-20261209-204044-w15yg8mj/publish_failure.json)
- 三件最终发布均通过 44 条 R1–R6 门禁，结果均为 0 BLOCKER、0 WARNING，且正式库内嵌 STEP 与各自归档 STEP 一致。全量 pytest 通过 696 项。[BAT54S](../components/discrete/JSCJ_BAT54S/audit/publish-20261209-204450-te4s4snc/audit_report.md) · [BZT52C5V6-7-F](../components/discrete/DIODES_BZT52C5V6_7_F/audit/publish-20261209-204548-891hf5o5/audit_report.md) · [ES2DF](../components/discrete/JSCJ_ES2DF/audit/publish-20261209-204651-s7x0dmu0/audit_report.md)

### LL-0034 小尺寸双脚器件丝印裁切与误标

- 2026-12-10。旧算法沿陶瓷本体边缘绘制丝印，以焊盘及阻焊开窗扩展后的避让框裁切，短于一线宽的余段也被丢弃。0201、0402、0603 和 C_0805 的丝印线段被裁至零，独立放置的 Pin 1 圆点却保留下来，`Mechanical 13` 也带有方向斜线。旧 `R3-PCB-013` 验证圆点存在、位置及避让，`R3-PCB-006/007` 仅检查现有图元的工艺尺寸，因而未拦截这种缺线。
- 按 ADR-022 从本体、铜和阻焊开窗的总包络外移生成丝印。贴片电容采用六线括号，其余无极性双脚 SMD 采用四线矩形。省去方向圆点和装配斜线。强化既有 `R3-PCB-013`，使误留圆点、缺线、裁短、错样式或阻焊开窗相交均触发 BLOCKER。[ADR-022](DECISIONS.md#adr-022-无极性双脚-smd-丝印外框)
- 从 345 份 Spec 复算旧版和修订版作业，290 个非目标封装的 PCB 记录一致。54 个生产封装的五项 R3 离线审查共 270 PASS，3 件与 51 件批量作业均可回读且无圆弧记录，作业回读的最小净距为 0.200000 mm。回归另覆盖 RC0603_10K、仍需方向标记的器件及故障注入。主机发布时按实际保存的候选库执行全量 R1–R6。[回归测试](../tests/test_adr022_nonpolarized_silkscreen.py)
