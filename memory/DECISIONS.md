# 架构决策

## ADR-001 单一总库

状态为已定稿。统一使用 `library/Common.SchLib` 和 `library/Common.PcbLib`，将 STEP 源归档于 `library/3d_models/`，同时在 PcbLib 中内嵌对应模型。每次写入前为两份库保留同批次滚动备份，并以它们为写入后 R6 回归基线。首次建库需要明确记录空基线。既有器件只允许发生本次 Spec 所声明的变更，涉及共享封装时要列明受影响对象。

## ADR-002 分阶段生成与独立审查

状态为已定稿。建库优先使用 AD23 原生 DelphiScript，审查通过独立 Python 工具解析 OLE2 库及 STEP，验证实际交付产物。纯 Python 无头写入按后续需求评估，仍受相同的兼容性和 R1–R6 门禁约束。

## ADR-003 AD23 机械层与层配对

状态为已定稿。Mechanical 1 预留给 PCB 板级板框，无器件翻面层对，普通封装在该层必须留空。Mechanical 13 存放顶面装配外框与内嵌 STEP 的 3D Body，与底面 Mechanical 12 成对。Mechanical 15 存放顶面 Courtyard，与底面 Mechanical 14 成对。在承载库器件的 AD23 PCB 设计或模板中配置并验证 Layer Pair 类型及翻面行为。 [Altium 机械层分配说明](https://www.altium.com/documentation/knowledge-base/altium-designer/assign-footprint-information-to-mechanical-layer-in-a-pcb-library)

2026-12-04 定稿的特例口径仅适用于确需板边或异形槽口参考的特殊连接器。审批时依据手册或工程图核对板边或槽口及其定位用途，在 `land_pattern` 中显式启用 `include_reference_outline`，并以 `reference_outline_reason` 记录可追溯的工程依据。R3-PCB-011 从保存的库统计 Mechanical 1 全部已解析图元，未经声明的任意图元均为 BLOCKER。已声明的特例仅允许与解算结果一致的参考线段。SOT23_6 的只读历史测试夹具保留旧图元用于解析回归。[设计规范](../rules/design_standards.yaml) · [审查规则](../rules/audit_rules.yaml) · [LL-0009](LESSONS_LEARNED.md#ll-0009-mechanical-1-封装图元污染板框)

AD23 23.8.1.32 增量建库时复用已存在的机械层配对，只有新建配对使用返回的索引设置类型。发布门禁以保存后的 PcbLib 核对机械层配对的顶底顺序和类型。[LL-0006 实机复盘](LESSONS_LEARNED.md#phase-4-增量入库的机械层配对)

2026-12-07，异形板边开槽及避让参考线可在用户批准后通过 `reference_outline_segments` 声明。Spec 须显式启用 `include_reference_outline` 并填写 `reference_outline_reason`。每段使用 PCB 顶视图的毫米坐标，两个端点须不同，线宽缺省时沿用原参考框线宽。已启用参考框且未声明线段的 Spec 继续生成本体矩形。R3-PCB-011 逐段双向核对中心线和线宽。[LL-0022](LESSONS_LEARNED.md#ll-0022-沉板-rj45-的板边开槽参考线)

## ADR-004 焊盘来源与 Nominal 计算

状态为已定稿。优先采用匹配订货封装的厂商 Recommended Land Pattern，并在 Spec 中记录页码、图号和尺寸。手册未提供推荐图时，按任务书所称 IPC-7351B/C Nominal 中等密度路线计算，Spec 记录实际使用的已发布版次、封装族、表号、输入尺寸、公差和推导结果。IPC 公开版本表列出 IPC-7351 Rev B 和独立发布的 IPC-7352，现阶段以 IPC-7351B 为计算基准。Phase 0 参数表覆盖已列出的封装族，应用到具体器件时以对应标准表和工艺公差校准。 [IPC 版本登记表](https://www.electronics.org/ipc-document-revision-table) · [IPC-7351B 目录](https://www.ipc.org/TOC/IPC-7351B.pdf)

Phase 1 使用 §3.1.5 的 RSS 公式计算 `Z`、`G`、`X`，保留解算精度。密度 A/B/C、短鸥翼焊踵以及 QFN/DFN 和内缩端接参数集中配置。QFN 散热焊盘按表 3-15 注释与周边焊盘保留 0.20 mm 目标间距。排针钻径使用方针最大插入对角线加项目工艺余量，焊环按制程下限计算。[设计规范](../rules/design_standards.yaml) · [IPC-7351B §3.1.5 与表 3-2 至 3-18](https://studylib.net/doc/27656506/ipc-7351b---generic-requirements-for-surface-mount-design...)

2026-12-04 将相同的 0.20 mm 目标作为项目工艺要求应用于带外露焊盘的 IPC Nominal DFN。保留所选封装的 IPC 配置、手册端子尺寸及外露焊盘名义尺寸，从端子焊盘的焊踵侧调整间距。原厂推荐图继续走显式焊盘路径。[LL-0013](LESSONS_LEARNED.md#ll-0013-小型-dfn-外露焊盘间距与-wson-钢网)

R3-PCB-009 对 IPC Nominal 镀通成品孔执行 0.20–0.30 mm 的直径差闭区间。厂商推荐图有明确成品孔径时，按图纸录入，成品孔径减去引脚最大插入包络必须大于零，比较采用现有几何容差。孔径与 Spec 的一致性仍由 R3-PCB-001 核对。[LL-0016](LESSONS_LEARNED.md#ll-0016-group-bcd-规格与-ad23-封装目录)

混合尺寸镀通引脚在 `land_pattern.tht_lead_diameters` 按焊盘号声明插入直径或方针最大对角线。R3-PCB-009 优先使用该焊盘号的值，其余孔使用 `dimensions.tht_lead_diameter`。每个实际镀通孔继续独立核对。[LL-0018](LESSONS_LEARNED.md#ll-0018-混合引脚与偏心机械包络)

2026-12-07，自定义 SMD 可在缺少原厂推荐图时使用显式 IPC 焊盘。Spec 须填写缺图原因和手册物理页码，并以 `IPC nominal calculation` 条目记录 IPC-7351B 推导、输入公差和使用的工程焊缝余量。R1-SPEC-004 核对该来源，R1-SPEC-005 适用于内置计算族。R3 继续核对全部适用工艺阈值。自定义散热器件的 R4-3D-004 同时核对散热端和其余电气端的投影。[LL-0019](LESSONS_LEARNED.md#ll-0019-图片厂牌与非对称散热焊盘)

## ADR-005 Phase 1 的机械尺寸与 STEP 坐标

状态为已采用。PCB 顶视图使用 +X 向右、+Y 向上。SMD 的 `body_height` 从安装面量到本体顶面，`standoff` 是本体底面高度。鸥翼引脚所在轴使用 `lead_span_x` 或 `lead_span_y` 表示脚尖间整件跨度。`pitch` 是同一侧相邻端子的间距。四边封装的 `rows` 和 `cols` 分别是沿 Y 与沿 X 的单边引脚数。IPC 焊盘中心按焊缝余量解算，物理端子中心按标称端子尺寸解算，回读证据保存落点及对标称位置的误差。

直插排针的 `body_height` 是塑胶基座高度，`tht_lead_diameter` 是方针的插入对角线。`tht_pin_above_body_length` 标明上方伸出长度，省略时采用 `lead_length` 或四倍方针边长。`tht_pin_1` 使用 Pin 1 为坐标原点。自定义直插件用 `body_center_mm` 记录基座中心。

自定义封装的图纸原点可取定位特征的几何中心。`body_center_mm` 可在该基准下声明本体中心，`component_center_mm` 可单独声明含端子的整件中心。整件包络须覆盖本体，PCB 图元、Courtyard 和 STEP 共用同一坐标系。[LL-0018](LESSONS_LEARNED.md#ll-0018-混合引脚与偏心机械包络)

需要实体 Pin 1 标记的直插排针在塑胶基座顶面布置凹坑。其深度和直径按 Pin 1 端头的可用塑胶区域计算，凹坑完全位于金属针外侧并保留基座包络。[LL-0008](LESSONS_LEARNED.md#ll-0008-排针-step-的实体-pin-1-标记)

顶视图 Pin 1 允许右上、右下及右端。右侧标注按 Spec 的方向布置丝印点和装配角标，右端的角标位于侧边中点。参数化 STEP 同步布置实体标识，自定义封装按显式焊盘及 3D 图元核对。各方向共用 0.15 mm 丝印净距下限。[LL-0015](LESSONS_LEARNED.md#ll-0015-连接器工程图与右侧-pin-1)

参数化模型将 Spec 的 XYZ 旋转和平移写入 STEP，外部 STEP 保留原文件并按 Spec 变换检查坐标。`step_placement` 记录实际采用的方式。STEP 通过 FreeCAD Part 复合体导出，预览按 Spec 着色。狭小 Z 切片与全量三角网格均从重新导入的 BRep 计算。[FreeCAD 配置说明](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Start_up_and_Configuration.md)

轴对齐的自定义 STEP 可用带 `polarity_band: true` 的无引脚矩形实体表示封装端部的极性带，并在 `pin1_reference` 中引用极性标志。R4-3D-005 按 Spec 核对极性带所在端、本体顶面位置和归档及内嵌 STEP 中的独立实体包络与体积。原圆形标志继续按圆柱面检查。[LL-0017](LESSONS_LEARNED.md#ll-0017-sod-323-矩形阴极带)

## ADR-006 Phase 3 审查与发布

审查直接读取候选双库 OLE2 的目录、图元、模型和原始内嵌 STEP，独立调用 FreeCAD 检查归档与提取的 STEP。R3 从保存的图元计算铜距、阻焊桥和 TopPaste 开窗交集的并集。已有条目按规范化内容和模型 SHA256 回归，更新共享封装时在 `shared_footprint_users` 声明受影响符号。

发布在同一库锁内核对已审候选的文件摘要和写入前双库摘要，随后提交双库、归档 STEP 与台账并校验已写入的字节。审查失败会保留候选和报告。替换失败会按写入前字节恢复。单独运行审查须给出可验证的 `--backup-dir`。

Spec 沿用旧字段的缺省值，并可补充 `package_variant`、`pin1_reference` 和 `no_recommended_pattern_reason`。R1 核对本地手册文本身份、版次和物理页范围。R2-SCH-005 保留 Arial 10 pt 的规范要求，真实 SOT23_6 测试样本对其原生 Times New Roman 字体登记了范围限定的 WARNING 豁免。[审查用例](../tests/test_phase3_auditor.py)

增量发布按 AD23 保存语义解释钢网禁用哨兵与内建 Description。R6 保留原理图图元的相对绘制顺序和链接归属，按无向线段与图元多重集比较 PCB 封装，忽略已确认会随保存变化的焊盘缓存标记和身份 GUID。[LL-0007 多器件实机证据](LESSONS_LEARNED.md#phase-4-多器件增量保存)

## ADR-007 Phase 4 参考样本与符号字体

三份通用样本的订货代号和机械参数用于基础库验收。PDF 由仓库维护，物理第 1 页记录身份与版次，第 2 页记录引脚，第 3 页记录机械尺寸，QFN 第 4 页记录焊盘及四分窗钢网。0603 采用 IPC-7351B 表 3-5 的 Nominal 推导，QFN 与排针采用各自参考手册的明确尺寸。[手册生成脚本](../datasheets/generate_phase4_references.py)

SchLib 库级字体表允许保留 AD23 的默认条目。R2-SCH-005 读取符号文字的实际字体，R6-REG-004 比对既有符号引用的字体定义。新增样本使用 Arial 10 pt，无字体豁免。[LL-0007](LESSONS_LEARNED.md#ll-0007-schlib-符号的实际字体引用) · [Phase 4 回归](../tests/test_phase4_e2e_starters.py)

## ADR-008 器件资料命名规范与索引校验

历史资料统一使用 `Datasheet/<Category>/[<SubFolder>/]<PartNumber>_<Manufacturer>[_<Notes>].<ext>`。下划线只分隔文件名字段，字段和可选子目录采用 ASCII 字母、数字、连字符和点，首尾为字母或数字，禁用 `--` 和 `..`。扩展名必须为小写并在允许列表内。完整主手册省略 `Notes`，简报和配套资料可用该字段标注文档类型及版本。复杂器件的配套资料可放在以型号命名的子目录中。

[命名规则](../rules/datasheet_naming.yaml)集中维护路径语法、字符规则、扩展名、推荐附注和厂商规范短名表。脚本对厂商别名忽略大小写和标点进行匹配，发现别名时给出规范拼写。仅在无法确认厂商时使用 `Unknown`。

`scripts/update_datasheet_index.py` 在写入前校验全部资料文件名，并从新文件名提取型号和厂商。迁移既有资料时先更新 JSON 索引中的路径，使说明、标签和其他元数据随条目保留。`--check-naming` 只校验命名，`--check` 同时校验 JSON 和 Markdown 索引，任一项失败时返回非零退出码。两种检查模式均为只读。

## ADR-009 原理图符号样式与中文 BOM 参数

2026-12-04 定稿。原理图矩形本体使用实体填充，填充为 AD 淡黄色 `#FFFFB0`（BGR 11599871），边框为深红色 `#800000`（BGR 128）。样式从设计规范经符号解算传入 AD23 作业。`R2-SCH-007` 从保存的 `RECORD=14` 独立回读三项值，并将缺少矩形或样式不符判为 BLOCKER。全量门禁为 43 条 R1–R6。[设计规范](../rules/design_standards.yaml) · [审查规则](../rules/audit_rules.yaml)

本决策确立了 11 项参数的 BOM 结构。当前字段与可见性以 [ADR-010](#adr-010-规格型号可见与-bom-参数明细) 为准。物料编码须有实际参数记录，允许空字符串。是否空贴仅取「否」或「是」，默认「否」。类型采用设计规范的 16 项严格枚举，Spec 中的位号前缀必须等于半角冒号前的字母，SchLib 位号由该字母和问号组成。排针用 `P?`。R2-SCH-001 独立比对 Spec、保存参数、位号和 `footprint_name`。R5 校验「封装」与当前 PCB 链接。R6 增量迁移兼容既有条目的英文 `Footprint` 链接参数。

AD23 作业以带 BOM 的 UTF-8 传递中文，仅转义 ASCII 控制字符与 `%`、`|`。DelphiScript 用 `TStringList.LoadFromFile` 读取，`Chr()` 只处理这些 ASCII 转义。独立审查按字节拆分保存记录，严格解码 `%UTF8%` 值并覆盖同名回退字段，保留省略 `TEXT` 的空物料编码。R6 比较保存的中文参数及矩形样式。[LL-0010](LESSONS_LEARNED.md#ll-0010-ad23-中文参数编码) · [原生探针及审查回归](../tests/test_phase3_auditor.py)

## ADR-010 规格型号可见与 BOM 参数明细

2026-12-04 定稿。符号保留 11 项。Designator、Comment、规格型号可见。Description 保存为 `RECORD=1` 的内建属性。类型、物料编码、参数、封装、厂家、是否空贴和 Datasheet 隐藏。「参数」替代「物料名称」，Spec 字段为 `metadata.parameter_detail`。所有器件均保存「参数」记录，允许空值的器件在 AD23 省略 `TEXT` 时仍保留该条目。[设计规范](../rules/design_standards.yaml)

普通电阻、检流电阻、NTC、贴片电容、铝电解电容、钽电容、电感、磁珠、保险丝和晶振按各自模板填写明细，字段用单个空格分隔。其余六类可留空或填写自定义明细。Spec 和 R2-SCH-001 共用规范中的正则并各自校验输入。R2-SCH-001 同时核对实存字段、可见性和型号位置。[审查规则](../rules/audit_rules.yaml)

规格型号左对齐于矩形本体。有底部引脚时，标签位于最低引脚电气端下方 160 mil，否则位于本体底边下方 180 mil。作业显式携带可见参数坐标。R2-SCH-001 与 R2-SCH-005 从保存的坐标、矩形、引脚和文字引用验证位置与净距。[LL-0011](LESSONS_LEARNED.md#ll-0011-原理图型号标签与参数明细) · [保存库回归](../tests/test_phase3_auditor.py)

## ADR-011 原厂手册的文本与视觉溯源

2026-12-04 定稿。`datasheet_text_mode` 默认为 `text`，从 PDF 正文核对厂商、料号、封装变体及手册版次。版次支持中英文标记和紧接数字的 `V`，至少三个字符的原厂文档编号或版次可在正文中按完整令牌匹配。`datasheet_manufacturer_match` 记录正文采用的原厂名。`datasheet_mpn_match` 记录省略单个逗号或连字符包装后缀的基础料号，或正文实际印出的系列占位。系列占位每个 `*` 对应订货号中的一个 ASCII 字母或数字，固定字符须与订货号一致。[审查规则](../rules/audit_rules.yaml) · [LL-0012](LESSONS_LEARNED.md#ll-0012-原厂手册版本与低文本-cad-图的身份核对)

基础料号也可省略一个或多个只含 ASCII 字母和数字的括号订货后缀，如 `(LF)(SN)(N)`。R1-SPEC-002 仍按完整订货号核对声明的别名，并在手册中匹配该别名。[LL-0016](LESSONS_LEARNED.md#ll-0016-group-bcd-规格与-ad23-封装目录)

转曲或扫描图纸可显式选择 `visual_cad`。全份 PDF 可提取的非空白字符数须小于 200，混合文档也可按每个视觉核对图页分别验证同一阈值。文件名须包含规范化的订货号或经校验的料号别名。核对图纸上的厂商、料号、封装变体和版次后，在 `sources` 写明物理页码、实际图号及视觉核对说明。所引视觉核对图页均须含矢量路径或图像。

版次值需从图纸视觉读取时，`hybrid_cad` 要求 PDF 正文匹配厂商、料号和版次标题，并至少有一条具体图号和有效图形的视觉核对引用。系列料号可用一个 `n`、`N`、`x`、`X` 或 `XX` 匹配一至两位 ASCII 数字，料号其余部分须保留至少四个固定字母或数字。正文模式缺少匹配的印刷版次时，ISO 日期可用 PDF `creationDate` 或 `modDate` 的同一天验证。R1-SPEC-002 为 BLOCKER，R1-SPEC-003 独立核对引脚、尺寸和焊盘的来源页码。[LL-0015](LESSONS_LEARNED.md#ll-0015-连接器工程图与右侧-pin-1) · [设计规范](../rules/design_standards.yaml) · [审查回归](../tests/test_phase3_auditor.py)

2026-12-07，厂牌只出现在图片中时，`datasheet_manufacturer_logo` 记录 PDF 的物理页码和人工确认的嵌入图像 SHA-256，同页来源须注明视觉核对厂牌图像。R1-SPEC-002 验证同页实际渲染到页面的图像，继续执行适用的料号、封装与版次检测。允许两类已核验的手册料号写法，在料号尾部追加 `-VB`，或在末段将 `-2812B` 写成 `-WS2812B`。其余字符须保持一致，手册中仍须匹配完整别名。[LL-0019](LESSONS_LEARNED.md#ll-0019-图片厂牌与非对称散热焊盘)

2026-12-07，补充 SHX 转曲标题栏的 `hybrid_cad` 证据路径。文件名的料号段须与规范化的订货号或已验证别名相等，具体标题栏视觉核对来源须引用有效物理页，且同页至少含 200 条矢量路径。此模式允许仅分隔符不同的料号别名。正文模式继续执行既有厂商、料号、封装和版次核对，显式厂牌图像继续要求原有哈希证据。[LL-0020](LESSONS_LEARNED.md#ll-0020-原生槽孔与-shx-标题栏)

2026-12-08。R1-SPEC-002 在正文缺少逐字订货模板时接受原厂印出的同后缀系列范围。两端与独立印出的基础型号须共享至少四位字母或数字，范围两端的数字开头成员须不同。基础型号与声明的后缀仍须拼接成完整订货号。[LL-0024](LESSONS_LEARNED.md#ll-0024-batch-3a-订货模板齐平极性带与漏极焊盘) · [审查规则](../rules/audit_rules.yaml)

2026-12-08。原厂订货表逐项列出代码时，在 `datasheet_mpn_tokens` 中按顺序声明各段，并在 `sources` 引用对应图表。首段至少含四个字母或数字，全部代码拼接后须与完整订货号一致。R1-SPEC-002 按原文独立匹配每段，忽略大小写，并将位于边界的小数点计入代码。此路径与 `datasheet_mpn_match`、`datasheet_order_code_template` 互斥。[LL-0025](LESSONS_LEARNED.md#ll-0025-结构化订货表的分段料号) · [审查规则](../rules/audit_rules.yaml)

## ADR-012 AD23 原生成品槽孔

2026-12-07 定稿。Spec 的 `hole_mm` 是成品槽宽，`slot_length_mm` 是含两个半圆端部的总长，`slot_rotation_deg` 以焊盘局部 +X 为 0°、+Y 为 90°。Spec 校验胶囊形槽在焊盘内，镀槽要求正铜边余量。非镀槽可与名义焊盘同尺寸，按 LL-0016 开启阻焊开窗并关闭钢网。

AD23 作业在 `PCB_PAD` 尾部携带槽长及旋转角，旧作业缺省为圆孔。DelphiScript 使用 `eSlotHole = 2`、`HoleSize`、`HoleWidth` 和 `HoleRotation`。竖直椭圆铜使用 `TopXSize < TopYSize` 和 `eRounded`，其槽独立设置 90°。保存库的 pad stack 在 262 读取孔形字节，在 263–266 读取槽长坐标，在 267–274 读取小端双精度角度，275 起仍为孔 X 偏置。[Altium 焊盘 API](https://docs.developer.altium.com/ad-sdk-docs/reference/pcb/IPCB_Pad/) · [Altium 孔形枚举](https://docs.developer.altium.com/ad-sdk-docs/reference/pcb/TExtendedHoleType/) · [KiCad 二进制格式](https://dev-docs.kicad.org/en/import-formats/altium/index.html)

R3-PCB-001 按 0.01 mm 尺寸差和 0.5° 槽轴角度差核对，角度按 180° 等价。R3-PCB-008 保留 0.15 mm 最小镀孔环宽，槽端和槽侧均须满足。R3-PCB-009 对没有独立插入包络的原厂推荐机械槽采用 R3-PCB-001 的成品图尺寸核对。已声明的逐孔插入包络继续执行余量检查。R3 铜距仍按椭圆铜外缘测量，阻焊按已声明开窗测量，叠图显示成品槽形。[审查规则](../rules/audit_rules.yaml) · [二进制和规则回归](../tests/test_phase3_auditor.py)

补充 ADR-004。只有引脚坐标和截面的自定义 THT 图纸可以采用显式 IPC Nominal 焊盘，须记录物理页码、推导、无推荐图的原因及插入尺寸依据，R3-PCB-009 使用现行 0.20–0.30 mm 余量区间。[XINLAIYA Spec](../components/connector/XINLAIYA_XY2500R_G_3_5_3P/spec.yaml)

## ADR-013 AD23 环形贴片焊盘与非金属化声孔

2026-12-07。Spec 用圆形贴片焊盘的 `width_mm` 和 `annular_inner_diameter_mm` 定义铜环。TopLayer 360° 圆弧形成铜环，顶部中心线上的同编号圆形贴片焊盘承接网络。锚定焊盘直径等于径向铜宽，关闭钢网；因 AD23 对 TopLayer 贴片焊盘忽略 `IsTenting_Top := True`，锚定焊盘保持 `solder_mask_enabled` 与主环一致（扩展取 `min(0, exp)`，100% 落入 TopSolder 环形开窗内）。圆心和半径先按作业精度量化，锚点随保存的中心线计算。TopSolder 以原生圆弧按指定线宽开窗，TopPaste 支持整环或圆头端点补偿分段。分段补偿以两端圆帽中心弦长减去两个帽半径得到实际桥宽，跨零度的角在作业中按 360° 取模。[Altium 自定义焊盘](https://www.altium.com/documentation/knowledge-base/altium-designer/custom-pad-shape) · [Altium 圆弧接口](https://docs.developer.altium.com/ad-sdk-docs/reference/pcb/IPCB_Arc/)

中心 NPTH 单独编号并声明为机械特征。Spec 和保存库核对孔壁到环内铜边的净距，采用通用铜距硬下限与工艺目标中的较大值，当前为 0.15 mm。环形铜进入 Courtyard 包络和丝印避让，阻焊桥从实际开窗边缘计量。R3 按图层、圆心、半径、线宽和角度一对一核对保存圆弧。只有完全覆盖贴片锚点且未接触其他编号时，TopLayer 铜图元与 TopSolder 开窗图元才归入锚点编号。

自定义 STEP 圆柱可指定 `inner_radius_mm` 生成空心触点。装配预检按圆心和外径核对，独立 R4 比对着座切片与保存铜环的重叠和覆盖。自定义图元可用 `cutout: true` 在先前图元中扣除体积，用于声孔和 Pin 1 凹坑。自定义 THT 和混装器件显式声明 `tht_pin_above_body_length` 时，将其加到整件顶部高度。塑料本体仍按 `body_height` 及安装面核对。[审查规则](../rules/audit_rules.yaml) · [回归](../tests/test_annular_smd.py) · [LL-0021](LESSONS_LEARNED.md#ll-0021-环形声孔焊盘与直插件伸出高度)

## ADR-014 CadQuery 彩色全特征 3D 建模与外部 STEP 自动配准

2026-12-07。自第三批 `#101` 起全工作区默认强制执行以下 3D 建模选型优先级。

1. 优先使用与手册版次一致的官方或立创原厂 STEP（`external_step`）。运行 `.\.venv\Scripts\python.exe -m tools.cli align-step <spec.yaml> <vendor.step> --apply --bake`，自动搜索 24 种姿态并配准着座面和焊盘，保留 XCAF 色彩。
2. `chip`、`sot23`、`soic`、`qfp`、`qfn`、`dfn`、`pin_header` 等标准封装族沿用 `freecad_parametric` 或使用对齐后的官方 STEP。
3. 无官方 STEP 时，连接器、开关、继电器、屏蔽壳及沉板、卧贴、带插口腔体、倒角防呆、加强筋、弯折焊脚或卡扣定位柱等复杂 `family: custom` 器件必须用器件目录的 `model3d.py` 和 `model3d.generator: cadquery_script`，输出按材质分色的全特征 STEP AP214。禁止用单方块外包络或 `custom_primitives` 简化堆叠方块代替。
4. CadQuery 和配准后的外部 STEP 都须经独立 FreeCAD 1.0 进程量测并复核 R4-3D-001–005。CadQuery 2.8.0 使用 `E:\` 盘项目 `.venv`，禁止向 `C:\` 安装依赖或写入大型缓存。

`cadquery_script` 执行器件目录内可信的 Python 建模脚本，默认文件名为 `model3d.py`。脚本实现 `build_model(spec, footprint, model)` 并用 `model.add` 声明 Solid、RGB 和可选的焊盘编号。脚本与 `custom_primitives` 互斥。CadQuery 2.8.0 以 `Assembly.export` 输出带颜色的 STEP AP214。脚本模型使用先外旋 X、再 Y、再 Z、最后平移的顺序将姿态写入文件。独立 FreeCAD 进程从实际 STEP 回读实体数量、体积、包络、着座切片和三角网格，再执行 `_verify` 和既有 R4 几何规则。正式发布仍走双库备份和全量 R1–R6 门禁。[建模入口](../tools/model3d/cadquery_gen.py) · [CadQuery STEP 文档](https://cadquery.readthedocs.io/en/latest/importexport.html)

`align-step` 在 PCB 坐标系内对 24 个正交右手旋转执行包络初筛，用安装面或整件顶部确定 Z，用实际 BRep 截面做一对一焊盘配准，并用主体坐面和顶面 Pin 1 辅助区分对称方向。离线报告对首选方向调用 FreeCAD 并输出 R4 证据。`--apply` 要求首选方向通过独立校验且无并列歧义，暂存 STEP、Spec 和预览，校验后一起替换。默认保留输入 STEP 字节并写入 Spec 姿态，`--apply --bake` 通过 XCAF 将变换写入彩色 STEP，并将 Spec 位姿设为零。若同名器件目录 STEP 会覆盖归档输入，应用阶段会给出明确错误。XCAF 保存零件与面的配色信息，当前预览的着色粒度为每个 Solid。[配准入口](../tools/model3d/align.py) · [OCCT XCAF 文档](https://dev.opencascade.org/doc/refman/html/class_x_c_a_f_doc___shape_tool.html) · [回归](../tests/test_cadquery_and_align.py)

Type-C、沉板 RJ45 和 XT30 的样模已迁入各器件的 `model3d.py`，由生产 Spec 和 `build-3d` 直接生成。Spec 提供名义包络、焊盘坐标和已量化的焊尾参数。手册未量化的钣金、塑胶、插合和倒角局部特征沿用已验证的工程近似。离线 R4 使用解析出来的 Spec 焊盘与独立回读件，正式库内嵌后的 R4/R5 证据由发布流程获取。[MC-107DMS](../components/connector/HANBO_MC_107DMS/model3d.py) · [HC-RJ45-055-7](../components/connector/HCTL_HC_RJ45_055_7/model3d.py) · [XT30(2+2)](../components/connector/AMASS_XT30_2_2_PB_M_G_B/model3d.py) · [LL-0023](LESSONS_LEARNED.md#ll-0023-多色-step-与正交配准)

仓库指南规定选型门禁，常驻规则和建库技能对应此门禁。[AGENTS.md](../AGENTS.md#不可违背的门禁) · [常驻规则](../.agents/rules/core-goal-and-gate.md) · [add-component](../.agents/skills/add-component/SKILL.md)

2026-12-07。CadQuery 自定义二极管的齐平矩形阴极带通过 `model3d.polarity_band` 声明 PCB 坐标下的包络。R4-3D-005 沿用矩形带的独立实体位置、体积和唯一性检查，R5-XREF-004 复用该检查。正文模式下，手册分别列出基础型号和 `(Type Number)` 订货模板时，R1-SPEC-002 同时核对两处原文和完整订货号。规则 ID 与阈值保持不变。[LL-0024](LESSONS_LEARNED.md#ll-0024-batch-3a-订货模板齐平极性带与漏极焊盘) · [审查规则](../rules/audit_rules.yaml)

2026-12-08。R4-3D-005 的矩形带对双引脚二极管按唯一阴极定位。对应的预期焊盘中心均须在本体中心线同一侧方可确定阴极端，否则沿用 Pin 1 端。#108 的 Pin 2 为右端阴极，离线 STEP 回读匹配一个阴极带实体。[LL-0024](LESSONS_LEARNED.md#ll-0024-batch-3a-订货模板齐平极性带与漏极焊盘) · [审查规则](../rules/audit_rules.yaml)

## ADR-015 原厂超细间距焊盘的铜距工艺豁免

2026-12-08。默认铜距硬下限为 0.127 mm，工艺告警线为 0.15 mm。用户批准保留原厂推荐铜图时，Spec 可在 `land_pattern` 声明 `fine_pitch_copper_clearance_mm`，范围为 0.10 mm 至小于 0.127 mm。配套的 `fine_pitch_clearance_reason` 记录手册图号、PDF 页码及用户批准。该声明只适用于 `datasheet_recommended`。

R3-PCB-003 按适用下限执行 BLOCKER 检查并在报告中显示批准值。细间距特例采用已有的 AD23 坐标量化容差，量化容差以 0.10 mm 绝对下限为界。R3-PCB-004 对达到适用下限但低于 0.15 mm 的实测值继续告警，须在 `audit_waivers` 按件登记工艺依据及批准人。BLOCKER 的严重程度与豁免门禁保持原定义。阻焊桥继续执行 0.075 mm 下限，TopLayer SMD 焊盘保留开窗。

Group B #156、#157 和 #160 各采用 0.12 mm 原厂铜距下限，#285 按通用 0.127 mm 下限核验。四件均登记 R3-PCB-004 用户豁免。自定义 SMD 的 `dimensions.physical_terminals` 可按原厂机械图记录端子着座面的标称包络，R4 依据该包络匹配独立回读的接触面并核对与 PCB 铜的投影重叠。#157 和 #285 分别使用该字段记录向本体内偏移的金属接触位置。[审查规则](../rules/audit_rules.yaml) · [LL-0026](LESSONS_LEARNED.md#ll-0026-group-b-原厂超细间距焊盘)

## ADR-016 AD23 原生多单元原理图符号

2026-12-08。Spec 用 `symbol.part_count` 声明原生单元数，以 `pins[].part_id` 指定各引脚归属，两字段默认均为 1。单元编号须连续，每个单元至少有一个引脚。`symbol.part_names` 可为解算结果提供名称。YAML 沿用字符串键规范，例如 `part_names: {"1": Control, "2": Power}`。Spec 加载后以整数编号索引名称，AD23 仍按原生编号显示单元。

各单元按相同网格、引脚分组和标签留白规则独立解算，以各自的原点为中心。共享的 Designator 和 Comment 左对齐于所有本体的联合边界，分别位于上边界上方 300 和 160 mil。规格型号沿用同一左边界，有底部引脚时以所有单元中最低的底部引脚端为基准，否则以联合边界底边为基准。净距沿用设计规范。若较矮单元的底部引脚未伸出较高单元的底边，保存库审查仍会检查型号净距。

多单元作业为每个单元发送一条 `SCH_PART`，并在 `SCH_PIN` 追加单元编号。DelphiScript 调用 `Comp.AddPart` 恰好 N−1 次，按 `OwnerPartId` 写入引脚和矩形，并在重开后校验本体计数。单单元保留原作业格式。SchLib 回读按 `max(1, PARTCOUNT - 1)` 转为单元数，R6 保留对原生单元及归属记录的比较。

R2-SCH-002 核对单元数和引脚归属，R2-SCH-005 在单元内检查重叠，R2-SCH-006 按单元和方向检查分组，R2-SCH-007 要求每个单元有一个样式正确的矩形。全量门禁仍为 43 条。[审查规则](../rules/audit_rules.yaml) · [LL-0027](LESSONS_LEARNED.md#ll-0027-ad23-原生多单元符号的计数和归属) · [作业回归](../tests/test_phase2_ad_builder.py) · [保存库回归](../tests/test_phase3_auditor.py)

## ADR-017 字母数字 Pin 1 与密集焊球阵列

2026-12-08。FCCSP698L 的 A1 位于 PCB 顶视左上角，原理图按功能排序。采用可选的 `package.pin1_designator` 声明源图标识的焊盘，要求唯一显式焊盘和 `pin1_reference`。封装解算和 R3-PCB-002 使用该标识，R3-PCB-013 独立核对声明的象限或侧边。[审查规则](../rules/audit_rules.yaml) · [LL-0029](LESSONS_LEARNED.md#ll-0029-fccsp698l-引脚溯源方向与离线性能)

密集焊球阵列可声明 `dimensions.substrate_thickness`，用总高、着座高度和基板厚度解算模顶厚度。CadQuery 对同材质端子输出一个 Compound 节点，并记录各实体的焊盘编号。独立 FreeCAD 从导出 STEP 量测实际 BRep 的包络、有效性和着座切片，密集阵列采用绝对公差网格生成预览和切片投影。R3 阻焊桥和丝印间距基于轮廓计算距离，使用包围盒筛选和空间索引降低大阵列的计算量。沿用现行 R3/R4 阈值。[CadQuery 输出](../tools/model3d/cadquery_gen.py) · [FreeCAD 回读](../tools/model3d/freecad_inspect.py) · [PCB 几何](../tools/auditor/pcb_geometry.py)

## ADR-018 AD23 原生矢量图形符号

2026-12-09。Spec 可通过 `symbol.graphic_template` 选择 27 种无源器件、晶体、二极管及 TVS、晶体管和开关模板。AD23 保存原生 Polygon（RECORD=7）、Ellipse（8）、Arc（12）和 Line（13），逐图元记录所有者单元。描边采用深蓝 `#000080`（BGR 8388608），本体填充采用淡黄 `#FFFFB0`（BGR 11599871），箭头与节点使用深蓝实体填充。[图形模板](../tools/spec/symbol_graphics.py)

模板默认引脚长 100 mil，电气端和本体端均落在 100 mil 网格。模板保持 Spec 的引脚方向及属性，并验证分组连续性。并联 MOSFET 端子沿网格布置，偶数个端子时总线保留经过主干的零点。位号、注释和规格型号左对齐于各单元图形的联合包络，圆弧计入实际扫过的极值。位号与注释位于图形和顶部引脚上方。规格型号沿用 ADR-010 的底部留白，低矮符号按字体高度抬高注释和位号以保留净距。

模板默认隐藏引脚名，矩形默认显示。两者均可通过 `symbol.show_pin_names` 覆盖。AD23 继续保存完整 Name 并显示引脚编号。原有矩形 Spec 保留深红 `#800000` 边框、淡黄填充、默认 200 mil 引脚和原有 8/9 字段作业。隐藏名称时使用包含单元编号和可见性标记的 10 字段作业。

保存重开核对原生图元计数。R2-SCH-001 与 R2-SCH-005 从矩形或原生图形的保存坐标检查规格型号布局。R2-SCH-004 按单元及脚号核对实际长度。R2-SCH-007 核对几何、归属和样式，容差为 0.05 mil 与 0.1°。R6 对保存时重排的图形索引采用与矩形相同的归一化，继续比较原生图元内容。Phase 1 的改动限于工具、规则、决策记录与测试。[审查规则](../rules/audit_rules.yaml) · [回归用例](../tests/test_adr018_symbol_graphics.py)

`publish-sch` 用于已有总库和归档 STEP 的批量符号变更。持锁创建一次双库 SHA-256 备份后，AD23 构建、保存并重开同一份 SchLib 候选库。逐件执行全部 43 条独立审查，R6-REG-003–006 按整批符号声明核对条目、未声明内容和全库封装链接。封装变更声明为空，逐一比较全部封装及内嵌模型。审查通过后以原子替换发布 SchLib，并核对 PcbLib 文件的 SHA-256。报告与台账随 SchLib 提交，写入失败时一并回滚。[批量发布实现](../tools/auditor/publish.py) · [LL-0031](LESSONS_LEARNED.md#ll-0031-adr-018-原生图元与-windows-原子替换)

## ADR-019 AD23 原生多边形焊盘与批量封装发布

2026-12-09。连续矩形焊盘使用单个原生 Pad。L、U、T 形和倒角焊盘在 Spec 中以 `custom_outline_mm` 声明 PCB 顶视铜轮廓，保留一个由该轮廓完整覆盖的原生 SMD 定位焊盘承载编号与电气连接。定位焊盘关闭顶部阻焊与钢网开窗。AD23 以原生区域保存 TopLayer 铜、TopSolder 开窗和 TopPaste 开窗。自动开窗采用斜接偏移保留直角及 45° 倒角。可用 `paste_polygons_mm` 声明独立钢网开窗。区域轮廓按 0.0001 mm 作业坐标保存。铜轮廓纳入封装与庭院范围，铜和阻焊轮廓用于丝印避让。STEP 实体包络继续使用手册的本体和端子范围。[Spec 解算](../tools/spec/geometry.py) · [AD23 作业](../tools/ad_builder/job.py)

R3-PCB-001 按层和保存轮廓核对原生区域。R3-PCB-003–005 通过完整覆盖定位焊盘的铜区域确定编号，独立比较不同编号的铜和阻焊间距。R3-PCB-007、010、012 读取实际区域核对丝印、钢网覆盖率和庭院。R4-3D-004 按物理端子坐标核对 STEP 接触区和该引脚的全部铜。R3-PCB-014 将同层同名焊盘间距 ≤ 0.0001 mm 和定位焊盘开窗或覆盖不合格判为 BLOCKER。原厂明确分离的同编号端子继续允许使用多个焊盘。全量门禁增至 44 条。R6 比较未声明封装的区域轮廓及其他图元，轮廓起点和遍历方向等价。[审查规则](../rules/audit_rules.yaml) · [LL-0032](LESSONS_LEARNED.md#ll-0032-旧版封装同名焊盘拼接)

`publish-pcb <spec>... [--spec-list <file>] [--timeout 300]` 使用已有归档 STEP 和一次双库备份。AD23 对候选 PcbLib 执行一次批量构建、保存和重开，验证逐件图元计数及内嵌 STEP。每件通过全量审查、R6 和警告处置后，原子替换 PcbLib，核对 SchLib 的 SHA-256，并提交报告和台账。写入失败则回滚批次替换。Phase 1 交付工具和门禁，器件 Spec 迁移与实库批量发布分别在后续阶段实施。[批量发布](../tools/auditor/publish.py) · [回归](../tests/test_adr019_custom_pad_regions.py)

## ADR-020 原理图符号 `<型号>_<厂家简称>` 命名规范与原位原子更名门禁

2026-12-09。原理图 `symbol.name` / `LibReference` 采用 `<型号>_<厂家简称>`。厂家简称取 `part_id` 第一个下划线前的部分并大写，只允许 ASCII 字母和数字。型号通常取 MPN。若 Comment 的字母数字标识匹配 `part_id` 中厂家简称之后的部分，也可用 Comment 表达完整订货号或额定值。保留型号内的连字符 `-` 和小数点 `.`，将其他非 ASCII 字母数字字符归一化为 `_`，并去掉首尾及与连字符相邻的下划线。多封装变体可在厂家简称前加 `-<Variant>`，变体用大写字母、数字及分隔连字符，其字母数字标识须匹配 `part_id` 的末尾。

`R:普通电阻` 与 `C:贴片电容` 沿用通用符号命名，`Common Library Reference` 离线夹具豁免。NTC 仍执行命名规范。Spec 校验和 `R2-SCH-001`（BLOCKER）执行同一门禁，规则共 44 条。[设计规范](../rules/design_standards.yaml) · [审查规则](../rules/audit_rules.yaml)

更名时，`publish-sch --delete-symbols-file <file>` 与新名 Spec 一同提交。文件用 UTF-8，可带 BOM，每行一个旧名，跳过空行及以 `#` 开头的注释行。作业以 `SCH_DELETE` 声明旧名，并按不区分大小写的方式拒绝重复旧名或与写入符号重名。AD23 在同一份候选库先写入新名，再删除旧名，完成一次保存并重开核对。R6 验证声明删除的旧名存在于备份且已从候选库移除，未声明变更的条目保持完整，保留及新建符号的封装链接有效。独立审查通过后，按既有事务发布 SchLib、报告和台账。Phase 2 执行 320 个符号的 Spec 和总库迁移。[回归用例](../tests/test_adr020_symbol_naming.py)

## ADR-021 分组料号表头与串联肖特基符号

2026-12-09。手册把系列前缀放在合并表头、把变体后缀放在下一行时，Spec 可用 `metadata.datasheet_series_table` 声明 PDF 物理页、前缀、后缀。R1-SPEC-002 从该页提取实际表格，核对后缀列属于指定表头，并校验拼接结果等于 MPN。版次、厂家及封装核验沿用正文模式。ES2DF 对应 JSCJ Rev. 1.1 第 1 页的 ES2 表头及 DF 列。[审查规则](../rules/audit_rules.yaml) · [原厂手册](../Datasheet/Discrete_Passive/ES2DF_JSCJ.pdf#page=1) · [审查回归](../tests/test_phase3_auditor.py)

`symbol.graphic_template: diode_schottky_series` 表达两颗同向串联肖特基，阳极在左、阴极在右，中点 MID 从下方引出并以实心节点标识。BAT54S 的物理脚号由 Spec 指定为 1、2、3，串联中点是 K1/A2。原生图元沿用 ADR-018 样式及 R2-SCH-007 回读校验。[符号回归](../tests/test_adr018_symbol_graphics.py) · [LL-0033](LESSONS_LEARNED.md#ll-0033-二极管系列表头串联中点与端子定位)

## ADR-022 无极性双脚 SMD 丝印外框

2026-12-10。仅当 Spec 声明 `mount_type: smd`、`dimensions.pin_count: 2` 且 `polarity_mark_required: false` 时采用此规范。`C:贴片电容` 在 `TopOverlay` 使用六条线绘制左右括号 `[  ]`，中央两处净空均至少为 0.30 mm。普通电阻、NTC、保险丝、双向 TVS 等使用四条线绘制闭合矩形。`TopOverlay` 省去 Pin 1 圆点，`Mechanical 13` 装配外框为四条本体边线。

以本体、焊盘铜和阻焊开窗的合并包络为基准。丝印中心线向外偏移 `max(0.20 mm, 工艺最小丝印间距) + 半线宽`，保证名义墨迹与焊盘及阻焊开窗净距至少 0.20 mm。线宽取工艺最小丝印线宽，当前为 0.15 mm。

`R3-PCB-013` 禁止全圆 Pin 1 图元并核对外框线段的数量、中心线、线宽及阻焊开窗避让。`R3-PCB-011` 核对装配层轮廓，`R3-PCB-006/007` 继续核对工艺线宽和丝印净距。门禁共 44 条。[审查规则](../rules/audit_rules.yaml) · [LL-0034](LESSONS_LEARNED.md#ll-0034-小尺寸双脚器件丝印裁切与误标) · [回归测试](../tests/test_adr022_nonpolarized_silkscreen.py)
