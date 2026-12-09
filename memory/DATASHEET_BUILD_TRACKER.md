# `Datasheet/` 全量建库进度与问题跟踪台账（`#01` ~ `#287`，共 288 份 PDF）

- **范围**：`Datasheet/` 目录下全部 **288 份 PDF**（其中 `#55` 归档直插手册与补入真 SMT 手册计入同号两件，台账编号 `#01` ~ `#287` 共 287 行覆盖全库 288 份 PDF；前三批 `#01` ~ `#150` 已 100% 清零闭环，第四至六批 `#151` ~ `#287` 已 100% 全量闭环：第四至六批已完成 115 份手册共 158 件入库 + 21 份配套参考文档核销 + 1 份缺封装暂缓登记（`#283 MLS3042-B27-DF08`），待处理与待确认项均已清零）。
- **门禁标准**：所有入库器件均须通过完整 43 条 R1–R6 自动审查（`BLOCKER == 0`），符合 `ADR-001` ~ `ADR-017`（含 `Mechanical 1` 留空、`#FFFFB0` 淡黄填充、`规格型号` 可见、16 类 `类型` 与位号强绑定、10 类统一格式 `参数` 明细、原生 AD23 槽孔、原生 AD23 环形声孔焊盘与内嵌一致的 3D STEP；自第三批 `#101` 起复杂 `custom` 器件默认强制采用 `CadQuery` 全特征彩色 3D 标准或原厂配准 STEP）。
- **状态说明**：
  - `✅ 已建库`：已通过 43/43 规则正式 `publish` 入 `Common.SchLib` / `Common.PcbLib` 并登记 `memory/CATALOG.yaml`
  - `📎 参考文档`：EVB 原理图、硬件设计指南、应用笔记、2D 机械图、软件/寄存器手册等配套资料，非独立器件封装
  - `⚠️ 需用户协助`：多封装/多料号选型、极窄间距（< 0.127 mm）工艺决策、超大规模 BGA/核心板多单元需求或手册缺图
  - `⏭️ 已跳过`：用户明确确认无需建 PCB 封装的机壳/非板载件
  - `⏸️ 缺封装暂缓`：手册缺少关键封装/推荐焊盘尺寸，按用户指令暂缓建库并登记缺图明细

---

## 实时进度汇总

| 状态 | 数量 |
| :--- | ---: |
| ✅ 已建库 | **263 份手册**（前三批 148 份共 162 件 + 第四至六批 **115 份共 158 件**，总计 **320 个真实器件**；总库含 3 个 Demo 共 **323 件**，其中 **238 件**内嵌 `CadQuery` 多色 AP214 STEP（全库 100% `family: custom` 均已升级为全特征彩色 `CadQuery` 3D，早期前两批 99 件单色堆叠模型已清零），**7 件**为原生 AD23 多单元符号） |
| 📎 参考文档 | **21 份**（`IDO-SOM7609` 5 份、`LKD3576/RK3576` 4 份、`GD30BM2016` 6 份、`SC8808` 6 份） |
| ⏭️ 已跳过 | **2 份**（`#62` 面板开孔翘板开关、`#97` AGM1030MBP，用户确认跳过） |
| ⏸️ 缺封装暂缓 | **1 份**（`#283 MLS3042-B27-DF08`，手册缺端脚长度与底部金属框焊盘说明，已登记于下方缺封装记录） |
| ⚠️ 需用户协助 | **0**（全库 288 份 PDF 已 100% 闭环清零） |
| ⏳ 待处理 | **0** |
| **合计** | **287 行（覆盖全库 288 份 PDF，100% 扫描闭环）** |

---

## 缺封装暂缓记录（1 项）

| # | 型号 | 手册文件 | 封装 | 缺失项与暂缓说明 |
|---:|:---|:---|:---|:---|
| 283 | `MLS3042-B27-DF08` | `Datasheet/Sensor/MLS3042-B27-DF08_Matrixopto.pdf` | DFN-0811 | 手册第 9 页缺少端脚长度及底部未编号金属框 PCB 焊盘处理说明（无推荐封装焊盘图）。2026-12-08 按用户确认暂缓建库，待后续补齐原厂完整封装/推荐焊盘图后再入库。 |

---

## 首批 50 份手册明细台账

| # | 状态 | 分类 | 手册文件 | 目标料号 / 封装 | `part_id` / 备注 |
|---:|:---:|:---|:---|:---|:---|
| 01 | ✅ 已建库 | Analog_Logic | `Datasheet/Analog_Logic/74HC14D-653_Nexperia.pdf` | `74HC14D,653` (SO14 / SOT108-1) | `NEXPERIA_74HC14D_653` · `SOIC127P600X175-14N` (43/43 PASS) |
| 02 | ✅ 已建库 | Analog_Logic | `Datasheet/Analog_Logic/AW88166FCR_Awinic.pdf` | `AW88166FCR` (FCQFN-22L 2.0×2.5) | `AWINIC_AW88166FCR` · `FCQFN22_200X250X55_P40` (43/43 PASS) |
| 03 | ✅ 已建库 | Analog_Logic | `Datasheet/Analog_Logic/SN74LVC2T45DCUR_TI.pdf` | `SN74LVC2T45DCUR` (VSSOP-8 / DCU) | `TI_SN74LVC2T45DCUR` · `SOP50P310X90-8N` (43/43 PASS) |
| 04 | ✅ 已建库 | Analog_Logic | `Datasheet/Analog_Logic/TLV906x_TI.pdf` | `TLV9062IDSGR` / `TLV9064IPWR` / `TLV9064IRUCR` | 3 件全入库：`TI_TLV9062IDSGR` / `TI_TLV9064IPWR` / `TI_TLV9064IRUCR` (43/43 PASS) |
| 05 | ✅ 已建库 | Analog_Logic | `Datasheet/Analog_Logic/TPA6582-DF4R_3PEAK.pdf` | `TPA6582-DF4R` (DFN2x2-8 + EP) | `3PEAK_TPA6582_DF4R` · `DFN50P200X200X60-9N` (43/43 PASS) |
| 06 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/0.5K-A-60PBF_HDGC.pdf` | `0.5K-A-60PBF` (0.5mm 60P FPC) | `HDGC_0_5K_A_60PBF` · `FPC_050_60P_HDGC_05K_A_60PBF` (43/43 PASS) |
| 07 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/504050_Molex.pdf` | `504050-0891` (8P 1.5mm Pico-Lock) | `MOLEX_504050_0891` · `PICOLOCK_150_8P_MOLEX_504050_0891` (43/43 PASS) |
| 08 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFC01-S24FCA-00_JUSHUO.pdf` | `AFC01-S24FCA-00` (24P FPC) | `JUSHUO_AFC01_S24FCA_00` · `FPC_050_24P_JUSHUO_AFC01` (43/43 PASS) |
| 09 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFC07-S24ECA-00_JUSHUO.pdf` | `AFC07-S24ECA-00` (24P FPC) | `JUSHUO_AFC07_S24ECA_00` · `FPC_050_24P_JUSHUO_AFC07` (43/43 PASS) |
| 10 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFC07-S32ECA-00_JUSHUO.pdf` | `AFC07-S32ECA-00` (32P FPC) | `JUSHUO_AFC07_S32ECA_00` · `FPC_050_32P_JUSHUO_AFC07` (43/43 PASS) |
| 11 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFC24-S04FIA-00_JUSHUO.pdf` | `AFC24-S04FIA-00` (4P FPC) | `JUSHUO_AFC24_S04FIA_00` · `FPC_050_4P_JUSHUO_AFC24` (43/43 PASS) |
| 12 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFC24-S08FIA-00_JUSHUO.pdf` | `AFC24-S08FIA-00` (8P FPC) | `JUSHUO_AFC24_S08FIA_00` · `FPC_050_8P_JUSHUO_AFC24` (43/43 PASS) |
| 13 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFC24-S10FIA-00_JUSHUO.pdf` | `AFC24-S10FIA-00` (10P FPC) | `JUSHUO_AFC24_S10FIA_00` · `FPC_050_10P_JUSHUO_AFC24` (43/43 PASS) |
| 14 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFC24-S20FIA-00_JUSHUO.pdf` | `AFC24-S20FIA-00` (20P FPC) | `JUSHUO_AFC24_S20FIA_00` · `FPC_050_20P_JUSHUO_AFC24` (43/43 PASS) |
| 15 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AFH34-S08FIA-1H_JUSHUO.pdf` | `AFH34-S08FIA-1H` (8P 0.5mm FPC) | `JUSHUO_AFH34_S08FIA_1H` · `FPC_050_8P_JUSHUO_AFH34` (43/43 PASS) |
| 16 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AUGO-B01F-X-10P_AUGO.pdf` | `AUGO-B01F-X-10P` (10P 2.5mm BTB 母座) | `AUGO_B01F_X_10P` · `BTB_THT_250_10P_AUGO_B01F` (43/43 PASS) |
| 17 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AUGO-B01M-R1-10P_AUGO.pdf` | `AUGO-B01M-R1-10P` (10P 2.5mm BTB 公座, H=4.2mm) | `AUGO_B01M_R1_10P` · `BTB_THT_250_10P_H42_AUGO_B01M` (43/43 PASS) |
| 18 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AXE530127_Panasonic.pdf` | `AXE530127` (30P BTB) | `PANASONIC_AXE530127` · `BTB_040_30P_AXE530127` (43/43 PASS) |
| 19 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/AXE530127D_Panasonic.pdf` | `AXE530127D` (30P BTB) | `PANASONIC_AXE530127D` · `BTB_040_30P_AXE530127D` (43/43 PASS) |
| 20 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/BTB0.408-10PLBDR-G41_XUNPU.pdf` | `BTB0.408-10PLBDR-G41` (10P 0.4mm BTB) | `XUNPU_BTB0_408_10PLBDR_G41` · `BTB_040_10P_XUNPU_G41` (43/43 PASS) |
| 21 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/BTB0.408-10PLBDR-M41_XUNPU.pdf` | `BTB0.408-10PLBDR-M41` (10P 0.4mm BTB) | `XUNPU_BTB0_408_10PLBDR_M41` · `BTB_040_10P_XUNPU_M41` (43/43 PASS) |
| 22 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/BWIPX-1-001E_BATWireless.pdf` | `BWIPX-1-001E` (IPEX 射频座) | `BATWIRELESS_BWIPX_1_001E` · `RF_IPEX_GEN1_BATWIRELESS_BWIPX_1_001E` (43/43 PASS) |
| 23 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/BX-PM2.54-1-22PY_Bossie.pdf` | `BX-PM2.54-1-22PY` (1x22 2.54mm 排母/针) | `BOSSIE_BX_PM2_54_1_22PY` · `HDR_F_254_1X22_BOSSIE_BX_PM` (43/43 PASS) |
| 24 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/DB250S-3.5-2P-GY_DORABO.pdf` | `DB250S-3.5-2P-GY` (3.5mm 2P 接线端子) | `DORABO_DB250S_3_5_2P_GY` · `TERM_350_2P_DORABO_DB250S` (43/43 PASS) |
| 25 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/DF12-Series_HRS.pdf` | `DF12` 系列 (20P/40P 公母座共 4 件) | 4 件全入库：`HRS_DF12NB_4_0_20DP_0_5V_51` / `40DP` / `20DS` / `40DS` (43/43 PASS) |
| 26 | ✅ 已建库 | Switch | `Datasheet/Connector_Electromechanical/DP-02RP_Hroparts.pdf` | `DP-02RP` (2 位拨码开关 `S:开关`) | `HROPARTS_DP_02RP` · `SW_DIP_2P_254_HROPARTS_DP_02RP` (43/43 PASS) |
| 27 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/FH34SRJ-8S-0.5SH_HRS.pdf` | `FH34SRJ-8S-0.5SH` (8P 0.5mm FPC) | `HRS_FH34SRJ_8S_0_5SH` · `FPC_050_8P_HRS_FH34SRJ` (43/43 PASS) |
| 28 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/FPC-0.5AD-20PB_XUNPU.pdf` | `FPC-0.5AD-20PB` (20P 0.5mm FPC) | `XUNPU_FPC_0_5AD_20PB` · `FPC_050_20P_XUNPU_05AD` (43/43 PASS) |
| 29 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/FPC-0.5AD-24PB_XUNPU.pdf` | `FPC-0.5AD-24PB` (24P 0.5mm FPC) | `XUNPU_FPC_0_5AD_24PB` · `FPC_050_24P_XUNPU_05AD` (43/43 PASS) |
| 30 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/FPC-0.5AL-10PB_XUNPU.pdf` | `FPC-0.5AL-10PB` (10P 0.5mm FPC) | `XUNPU_FPC_0_5AL_10PB` · `FPC_050_10P_XUNPU_05AL` (43/43 PASS) |
| 31 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/FPC-05FB-NPH20_XUNPU.pdf` | `FPC-05FB-20PH20` / `FPC-05FB-60PH20` | 2 件全入库：`XUNPU_FPC_05FB_20PH20` / `XUNPU_FPC_05FB_60PH20` (43/43 PASS) |
| 32 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/GH-Series_JST.pdf` | `BM02B/04B/05B-GHS-TBT` / `SM04B-GHS-TB` | 4 件全入库：`JST_BM02B_GHS_TBT` / `BM04B` / `BM05B` / `SM04B` (43/43 PASS) |
| 33 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/GH1.25-4PWB_BOOMELE.pdf` | `GH1.25-4PWB` (4P 1.25mm 卧贴) | `BOOMELE_GH1_25_4PWB` · `GH_125_4P_BOOMELE_4PWB` (43/43 PASS) |
| 34 | ✅ 已建库 | Sensor | `Datasheet/Connector_Electromechanical/GSA3526H10-B26-4P_INGHAi.pdf` | `GSA3526H10-B26-4P` (底部收音硅麦 `U:集成电路`, 原生环形声孔) | `INGHAI_GSA3526H10_B26_4P` · `MIC_MEMS_350X265_BP_INGHAI_GSA3526` (43/43 PASS) |
| 35 | ✅ 已建库 | Sensor | `Datasheet/Connector_Electromechanical/GSA4030H10-F26-4P_INGHAi.pdf` | `GSA4030H10-F26-4P` (顶部收音硅麦 `U:集成电路`) | `INGHAI_GSA4030H10_F26_4P` · `MIC_MEMS_400X300_TP_INGHAI_GSA4030` (43/43 PASS) |
| 36 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-1.25-2PWT_HCTL.pdf` | `HC-1.25-2PWT` (2P 1.25mm 卧贴) | `HCTL_HC_1_25_2PWT` · `WAFER_125_2P_HCTL_PWT` (43/43 PASS) |
| 37 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-1.25-4PLT_HCTL.pdf` | `HC-1.25-4PLT` (4P 1.25mm 立贴) | `HCTL_HC_1_25_4PLT` · `WAFER_125_4P_HCTL_PLT` (43/43 PASS) |
| 38 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-1.25-5PLT_HCTL.pdf` | `HC-1.25-5PLT` (5P 1.25mm 立贴) | `HCTL_HC_1_25_5PLT` · `WAFER_125_5P_HCTL_PLT` (43/43 PASS) |
| 39 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-1.25-6PWT_HCTL.pdf` | `HC-1.25-6PWT` (6P 1.25mm 卧贴) | `HCTL_HC_1_25_6PWT` · `WAFER_125_6P_HCTL_PWT` (43/43 PASS) |
| 40 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-0.3-15P-FHH10_HongCheng.pdf` | `HC-FPC-0.3-15P-FHH10` (15P 0.3mm FPC) | `HONGCHENG_HC_FPC_0_3_15P_FHH10` · `FPC_030_15P_HONGCHENG_FHH10` (43/43 PASS) |
| 41 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-0.3-25P-FHH10_HongCheng.pdf` | `HC-FPC-0.3-25P-FHH10` (25P 0.3mm FPC) | `HONGCHENG_HC_FPC_0_3_25P_FHH10` · `FPC_030_25P_HONGCHENG_FHH10` (43/43 PASS) |
| 42 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-0.5-40P-CSH20_HongCheng.pdf` | `HC-FPC-0.5-40P-CSH20` (40P 0.5mm FPC) | `HONGCHENG_HC_FPC_0_5_40P_CSH20` · `FPC_050_40P_HONGCHENG_CSH20` (43/43 PASS) |
| 43 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-05-09-10RLTAG_HCTL.pdf` | `HC-FPC-05-09-10RLTAG` (10P 0.5mm FPC) | `HCTL_HC_FPC_05_09_10RLTAG` · `FPC_050_10P_HCTL_05_09` (43/43 PASS) |
| 44 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-05-09-12RLTAG_HCTL.pdf` | `HC-FPC-05-09-12RLTAG` (12P 0.5mm FPC) | `HCTL_HC_FPC_05_09_12RLTAG` · `FPC_050_12P_HCTL_05_09` (43/43 PASS) |
| 45 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-05-09-24RLTAG_HCTL.pdf` | `HC-FPC-05-09-24RLTAG` (24P 0.5mm FPC) | `HCTL_HC_FPC_05_09_24RLTAG` · `FPC_050_24P_HCTL_05_09` (43/43 PASS) |
| 46 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-05-09-30RLTAG_HCTL.pdf` | `HC-FPC-05-09-30RLTAG` (30P 0.5mm FPC) | `HCTL_HC_FPC_05_09_30RLTAG` · `FPC_050_30P_HCTL_05_09` (43/43 PASS) |
| 47 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-05-09-5RLTAG_HCTL.pdf` | `HC-FPC-05-09-5RLTAG` (5P 0.5mm FPC) | `HCTL_HC_FPC_05_09_5RLTAG` · `FPC_050_5P_HCTL_05_09` (43/43 PASS) |
| 48 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-FPC-05-10-30RLTAG_HCTL.pdf` | `HC-FPC-05-10-30RLTAG` (30P 0.5mm FPC) | `HCTL_HC_FPC_05_10_30RLTAG` · `FPC_050_30P_HCTL_05_10` (43/43 PASS) |
| 49 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-RJ45-055-7_HCTL.pdf` | `HC-RJ45-055-7` (沉板式 RJ45, `Mechanical 1` 含 U 形开槽与避让) | `HCTL_HC_RJ45_055_7` · `RJ45_8P8C_MID_HCTL_055_7` (43/43 PASS · `CadQuery` 全特征彩色 3D) |
| 50 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-RJ45-5224-1-6_HCTL.pdf` | `HC-RJ45-5224-1-6` (标准全塑直插 RJ45) | `HCTL_HC_RJ45_5224_1_6` · `RJ45_8P8C_THT_HCTL_5224_1_6` (43/43 PASS) |

---

## 第二批 50 份手册明细台账（`#51` ~ `#100`）

| # | 状态 | 分类 | 手册文件 | 目标料号 / 封装 | `part_id` / 备注 |
|---:|:---:|:---|:---|:---|:---|
| 51 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HC-XH-4A-G_HCTL.pdf` | `HC-XH-4A-G` (2.5mm 4P XH) | `HCTL_HC_XH_4A_G` · `XH_250_4P_V_THT_HCTL_4A_G` (43/43 PASS) |
| 52 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HX-SH-1.0-5PLT_Hanxia.pdf` | `HX-SH-1.0-5PLT` (1.0mm 5P 立贴) | `HANXIA_HX_SH_1_0_5PLT` · `WAFER_SH100_5P_V_HANXIA_5PLT` (43/43 PASS) |
| 53 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/HX-SH-1.0-5PWT_Hanxia.pdf` | `HX-SH-1.0-5PWT` (1.0mm 5P 卧贴) | `HANXIA_HX_SH_1_0_5PWT` · `WAFER_SH100_5P_R_HANXIA_5PWT` (43/43 PASS) |
| 54 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/JL212R-35002B01_JILN.pdf` | `JL212R-35002B01` (3.5mm 2P 端子) | `JILN_JL212R_35002B01` · `TERM_350_2P_R_THT_JILN_JL212R` (43/43 PASS) |
| 55 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/JL212V-SMT-35002BP1_JILN.pdf` & 归档 `JL212V-35002B01_JILN.pdf` | `JL212V-SMT-35002BP1` (SMT) & `JL212V-35002B01` (THR) | 2 件全入库：`JILN_JL212V_SMT_35002BP1` · `TERM_350_2P_V_SMT_JILN_JL212V`；`JILN_JL212V_35002B01` · `TERM_350_2P_V_THT_JILN_JL212V` (43/43 PASS) |
| 56 | ✅ 已建库 | Switch | `Datasheet/Connector_Electromechanical/KH-BM2.54-2P_Kinghelm.pdf` | `KH-BM2.54-2P` (2P 拨码开关) | `KINGHELM_KH_BM2_54_2P` · `SW_DIP_2P_254_THT_KINGHELM_KH_BM` (43/43 PASS) |
| 57 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/MC-107DMS_Hanbo.pdf` | `MC-107DMS` (Type-C 16P 原生槽孔) | `HANBO_MC_107DMS` · `USBC_16P_R_HYB_HANBO_MC107DMS` (43/43 PASS · `CadQuery` 全特征彩色 3D) |
| 58 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/MC-403L68-Z10_Hanbo.pdf` | `MC-403L68-Z10` (Type-C 8P 原生槽孔) | `HANBO_MC_403L68_Z10` · `USBC_8P_R_HYB_HANBO_MC403L68_Z10` (43/43 PASS) |
| 59 | ✅ 已建库 | Discrete | `Datasheet/Connector_Electromechanical/NCD0603B1_Nationstar.pdf` | `NCD0603B1` (0603 LED) | `NATIONSTAR_NCD0603B1` · `LED_0603_NATIONSTAR_NCD0603B1` (43/43 PASS) |
| 60 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/PCIE-52P52H_XUNPU.pdf` | `PCIE-52P52H` (52P Mini-PCIe) | `XUNPU_PCIE_52P52H` · `MINIPCIE_080_52P_H52_XUNPU_52P52H` (43/43 PASS) |
| 61 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/PZ254V-12-4P_XFCN.pdf` | `PZ254V-12-4P` (2.54mm 2x2 排针) | `XFCN_PZ254V_12_4P` · `HDR_M_254_2X2_V_XFCN_PZ254V` (43/43 PASS) |
| 62 | ⏭️ 已跳过 | Switch | `Datasheet/Connector_Electromechanical/RS601HL-1010011BB_HCTL.pdf` | `RS601HL-1010011BB` (翘板开关) | 面板开孔卡扣式非板载件，用户确认跳过 |
| 63 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/SH-Series_JST.pdf` | `BM06B/SM02B/SM06B-SRSS-TB` (JST SH 系列) | 3 件全入库：`JST_BM06B_SRSS_TB` / `SM02B` / `SM06B` (43/43 PASS) |
| 64 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/SMN-303_XUNPU.pdf` | `SMN-303` (SIM 卡座) | `XUNPU_SMN_303` · `SIM_NANO_PUSHPUSH_XUNPU_SMN303` (43/43 PASS) |
| 65 | ✅ 已建库 | Switch | `Datasheet/Connector_Electromechanical/SMQP-04B-TP_SMSwitch.pdf` | `SMQP-04B-TP` (4P 拨码开关) | `SMSWITCH_SMQP_04B_TP` · `SW_DIP_4P_254_THT_SMSWITCH_SMQP_04B` (43/43 PASS) |
| 66 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/SUR-Series_JST.pdf` | `SM06B/SM08B-SURS-TF` (JST SUR 系列) | 2 件全入库：`JST_SM06B_SURS_TF` / `SM08B` (43/43 PASS) |
| 67 | ✅ 已建库 | Switch | `Datasheet/Connector_Electromechanical/TS-1101-C-W_XKB.pdf` | `TS-1101-C-W` (贴片轻触开关) | `XKB_TS_1101_C_W` · `SW_TACT_2P_605X370_XKB_TS1101` (43/43 PASS) |
| 68 | ✅ 已建库 | Switch | `Datasheet/Connector_Electromechanical/TS3315A_ShouHan.pdf` | `TS3315A` (3.3×3.3×1.5mm 贴片轻触开关) | `SHOUHAN_TS3315A` · `SW_TACT_4P_330X330_SHOUHAN_TS3315A` (43/43 PASS) |
| 69 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/TYPE-C6P-073_ShouHan.pdf` | `TYPE-C6P(073)` (Type-C 6P 原生槽孔) | `SHOUHAN_TYPE_C6P_073` · `USBC_6P_R_HYB_SHOUHAN_073` (43/43 PASS) |
| 70 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/TYPEC-303-ACP16_XUNPU.pdf` | `TYPEC-303-ACP16` (Type-C 16P 原生槽孔) | `XUNPU_TYPEC_303_ACP16` · `USBC_16P_V_HYB_XUNPU_303` (43/43 PASS) |
| 71 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/TYPEC-501S-ACP24H92_XUNPU.pdf` | `TYPEC-501S-ACP24H92` (Type-C 24P 原生定位槽) | `XUNPU_TYPEC_501S_ACP24H92` · `USBC_24P_V_HYB_XUNPU_501S_H92` (43/43 PASS) |
| 72 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/TYPEC-503DSL-ACP24_XUNPU.pdf` | `TYPEC-503DSL-ACP24` (Type-C 24P 原生槽孔) | `XUNPU_TYPEC_503DSL_ACP24` · `USBC_24P_V_HYB_XUNPU_503DSL` (43/43 PASS) |
| 73 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-10PLB_XUNPU.pdf` | `WAFER-GH1.25-10PLB` (1.25mm 10P 立贴) | `XUNPU_WAFER_GH1_25_10PLB` · `WAFER_GH125_10P_V_XUNPU_PLB` (43/43 PASS) |
| 74 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-10PWB_XUNPU.pdf` | `WAFER-GH1.25-10PWB` (1.25mm 10P 卧贴) | `XUNPU_WAFER_GH1_25_10PWB` · `WAFER_GH125_10P_R_XUNPU_PWB` (43/43 PASS) |
| 75 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-2PLB_XUNPU.pdf` | `WAFER-GH1.25-2PLB` (1.25mm 2P 立贴) | `XUNPU_WAFER_GH1_25_2PLB` · `WAFER_GH125_2P_V_XUNPU_PLB` (43/43 PASS) |
| 76 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-3PLB_XUNPU.pdf` | `WAFER-GH1.25-3PLB` (1.25mm 3P 立贴) | `XUNPU_WAFER_GH1_25_3PLB` · `WAFER_GH125_3P_V_XUNPU_PLB` (43/43 PASS) |
| 77 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-4PLB_XUNPU.pdf` | `WAFER-GH1.25-4PLB` (1.25mm 4P 立贴) | `XUNPU_WAFER_GH1_25_4PLB` · `WAFER_GH125_4P_V_XUNPU_PLB` (43/43 PASS) |
| 78 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-4PWB_XUNPU.pdf` | `WAFER-GH1.25-4PWB` (1.25mm 4P 卧贴) | `XUNPU_WAFER_GH1_25_4PWB` · `WAFER_GH125_4P_R_XUNPU_PWB` (43/43 PASS) |
| 79 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-5PLB_XUNPU.pdf` | `WAFER-GH1.25-5PLB` (1.25mm 5P 立贴) | `XUNPU_WAFER_GH1_25_5PLB` · `WAFER_GH125_5P_V_XUNPU_PLB` (43/43 PASS) |
| 80 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-GH1.25-5PWB_XUNPU.pdf` | `WAFER-GH1.25-5PWB` (1.25mm 5P 卧贴) | `XUNPU_WAFER_GH1_25_5PWB` · `WAFER_GH125_5P_R_XUNPU_PWB` (43/43 PASS) |
| 81 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-SH1.0-2PLB_XUNPU.pdf` | `WAFER-SH1.0-2PLB` (1.0mm 2P 立贴) | `XUNPU_WAFER_SH1_0_2PLB` · `WAFER_SH100_2P_V_XUNPU_PLB` (43/43 PASS) |
| 82 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-SH1.0-2PWB_XUNPU.pdf` | `WAFER-SH1.0-2PWB` (1.0mm 2P 卧贴) | `XUNPU_WAFER_SH1_0_2PWB` · `WAFER_SH100_2P_R_XUNPU_PWB` (43/43 PASS) |
| 83 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/WAFER-SH1.0-3PLB_XUNPU.pdf` | `WAFER-SH1.0-3PLB` (1.0mm 3P 立贴) | `XUNPU_WAFER_SH1_0_3PLB` · `WAFER_SH100_3P_V_XUNPU_PLB` (43/43 PASS) |
| 84 | ✅ 已建库 | Discrete | `Datasheet/Connector_Electromechanical/WS2812B-2020_Worldsemi.pdf` | `WS2812B-2020` (2020 智能 RGB LED) | `WORLDSEMI_WS2812B_2020` · `LED_RGB_2020_WS2812B_WORLDSEMI` (43/43 PASS) |
| 85 | ✅ 已建库 | Switch | `Datasheet/Connector_Electromechanical/XKB5858-W-TP-75_XKB.pdf` | `XKB5858-W-TP-75` (自锁开关) | `XKB_XKB5858_W_TP_75` · `SW_PUSH_6P_580X580_XKB_5858_75` (43/43 PASS) |
| 86 | ✅ 已建库 | Discrete | `Datasheet/Connector_Electromechanical/XL-1010RGBC-WS2812B_XINGLIGHT.pdf` | `XL-1010RGBC-WS2812B` (1010 智能 RGB LED) | `XINGLIGHT_XL_1010RGBC_WS2812B` · `LED_RGB_1010_XINGLIGHT_WS2812B` (43/43 PASS) |
| 87 | ✅ 已建库 | Discrete | `Datasheet/Connector_Electromechanical/XL-2020RGBC-2812B_XINGLIGHT.pdf` | `XL-2020RGBC-2812B` (2020 智能 RGB LED) | `XINGLIGHT_XL_2020RGBC_2812B` · `LED_RGB_2020_XINGLIGHT_2812B` (43/43 PASS) |
| 88 | ✅ 已建库 | Discrete | `Datasheet/Connector_Electromechanical/XL-5050RGBC-WS2812B_XINGLIGHT.pdf` | `XL-5050RGBC-WS2812B` (5050 智能 RGB LED) | `XINGLIGHT_XL_5050RGBC_WS2812B` · `LED_RGB_5050_XINGLIGHT_WS2812B` (43/43 PASS) |
| 89 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/XT30-2-2-PB-M.G.B_Amass.pdf` | `XT30(2+2)PB-M.G.B` (XT30 2+2 电源座) | `AMASS_XT30_2_2_PB_M_G_B` · `PWR_XT30_2P2_R_THT_AMASS_PB_M` (43/43 PASS · `CadQuery` 全特征彩色 3D) |
| 90 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/XY2500R-G-3.5-3P_XINLAIYA.pdf` | `XY2500R-G-3.5-3P` (3.5mm 3P 接线端子) | `XINLAIYA_XY2500R_G_3_5_3P` · `TERM_350_3P_R_THT_XINLAIYA_XY2500R` (43/43 PASS) |
| 91 | ✅ 已建库 | Switch | `Datasheet/Connector_Electromechanical/YTS58L250DWS_YIYUAN.pdf` | `YTS58L250DWS` (自锁开关) | `YIYUAN_YTS58L250DWS` · `SW_PUSH_6P_580X580_YIYUAN_YTS58L` (43/43 PASS) |
| 92 | ✅ 已建库 | Connector | `Datasheet/Connector_Electromechanical/YXT-BB10-24S-02_YXT.pdf` | `YXT-BB10-24S-02` (24P BTB) | `YXT_YXT_BB10_24S_02` · `BTB_040_24P_YXT_BB10_24S_02` (43/43 PASS) |
| 93 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/1N4148W-7-F_Diodes.pdf` | `1N4148W-7-F` (SOD-123 二极管) | `DIODES_1N4148W_7_F` · `SOD123_DIODES_1N4148W` (43/43 PASS) |
| 94 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/1N4148WS-7-F_Diodes.pdf` | `1N4148WS-7-F` (SOD-323 二极管) | `DIODES_1N4148WS_7_F` · `SOD323_DIODES_1N4148WS` (43/43 PASS) |
| 95 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/1N4148WT_RO.pdf` | `1N4148WT` (SOD-523 二极管) | `RO_1N4148WT` · `SOD523_RO_1N4148WT` (43/43 PASS) |
| 96 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/2N7002KT1G_onsemi.pdf` | `2N7002KT1G` (SOT-23 NMOS) | `ONSEMI_2N7002KT1G` · `SOT23_3_ONSEMI_2N7002KT1G` (43/43 PASS) |
| 97 | ⏭️ 已跳过 | Discrete | `Datasheet/Discrete_Passive/AGM1030MBP_AGM.pdf` | `AGM1030MBP` (PDFN-8 MOSFET) | 用户确认忽略跳过 |
| 98 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/AO3400A_BORN.pdf` | `AO3400A` (SOT-23 NMOS) | `BORN_AO3400A` · `SOT23_3_BORN_AO3400A` (43/43 PASS) |
| 99 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/AO3401A_AOS.pdf` | `AO3401A` (SOT-23 PMOS) | `AOS_AO3401A` · `SOT23_3_AOS_AO3401A` (43/43 PASS) |
| 100 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/AOD2610_VBsemi.pdf` | `AOD2610` (TO-252 NMOS) | `VBSEMI_AOD2610` · `TO252_3_VBSEMI_AOD2610` (43/43 PASS) |

---

## 第三批 50 份手册明细台账（`#101` ~ `#150`，自本批起强制执行 `ADR-014`）

| # | 状态 | 分类 | 手册文件 | 目标料号 / 封装 | `part_id` / 备注 |
|---:|:---:|:---|:---|:---|:---|
| 101 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/B16WS_RO.pdf` | `B16WS` (SOD-323 肖特基) | `RO_B16WS` · `SOD323_RO_B16WS` (43/43 PASS · `CadQuery`) |
| 102 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/B340A_MDD.pdf` | `B340A` (SMA/DO-214AC 肖特基) | `MDD_B340A` · `DO214AC_SMA_MDD_B340A` (43/43 PASS · `CadQuery`) |
| 103 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/B5819W_RO.pdf` | `B5819W` (SOD-123 肖特基) | `RO_B5819W` · `SOD123_RO_B5819W` (43/43 PASS · `CadQuery`) |
| 104 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/BAS316-115_Nexperia.pdf` | `BAS316,115` (SOD-323 开关二极管) | `NEXPERIA_BAS316_115` · `SOD323_NEXPERIA_BAS316_115` (43/43 PASS · `CadQuery`) |
| 105 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/BSC030N08NS5_Infineon.pdf` | `BSC030N08NS5` (PG-TDSON-8 NMOS) | `INFINEON_BSC030N08NS5` · `PG_TDSON8_INFINEON_BSC030N08NS5` (43/43 PASS · `CadQuery`) |
| 106 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/BZT52C15_RO.pdf` | `BZT52C15` (SOD-123 稳压管) | `RO_BZT52C15` · `SOD123_RO_BZT52C15` (43/43 PASS · `CadQuery`) |
| 107 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/BZT52C16-7-F_Diodes.pdf` | `BZT52C16-7-F` (SOD-123 稳压管) | `DIODES_BZT52C16_7_F` · `SOD123_DIODES_BZT52C16_7_F` (43/43 PASS · `CadQuery`) |
| 108 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/BZT52C16-E8-08_Vishay.pdf` | `BZT52C16-E3-08` (SOD-123 稳压管, 1=A/2=K) | `VISHAY_BZT52C16_E3_08` · `SOD123_VISHAY_BZT52C16_E3_08` (43/43 PASS · `CadQuery`) |
| 109 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/BZT52C3V3S_BORN.pdf` | `BZT52C3V3S` (SOD-323 稳压管) | `BORN_BZT52C3V3S` · `SOD323_BORN_BZT52C3V3S` (43/43 PASS · `CadQuery`) |
| 110 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/BZT52C4V7SQ-7-F_Diodes.pdf` | `BZT52C4V7SQ-7-F` (SOD-323 稳压管) | `DIODES_BZT52C4V7SQ_7_F` · `SOD323_DIODES_BZT52C4V7SQ_7_F` (43/43 PASS · `CadQuery`) |
| 111 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/CJAC70P06_JSCJ.pdf` | `CJAC70P06` (PDFNWB5×6-8L PMOS) | `JSCJ_CJAC70P06` · `PDFNWB5X6_8L_JSCJ_CJAC70P06` (43/43 PASS · `CadQuery`) |
| 112 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/DSK110_RO.pdf` | `DSK110` (SOD-123FL 肖特基) | `RO_DSK110` · `SOD123FL_RO_DSK110` (43/43 PASS · `CadQuery`) |
| 113 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/INN100EBD035DAD_Innoscience.pdf` | `INN100EBD035DAD` (En-FCLGA 5×6 GaN) | `INNOSCIENCE_INN100EBD035DAD` · `EN_FCLGA_5X6_INN100EBD035DAD` (43/43 PASS · `CadQuery`) |
| 114 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/IRFR3607TRPBF_VBsemi.pdf` | `IRFR3607TRPBF` (TO-252AA NMOS) | `VBSEMI_IRFR3607TRPBF` · `TO252_3_VBSEMI_IRFR3607TRPBF` (43/43 PASS · `CadQuery`) |
| 115 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/IRFR5410TRPBF_VBsemi.pdf` | `IRFR5410TRPBF` (TO-252AA PMOS) | `VBSEMI_IRFR5410TRPBF` · `TO252_3_VBSEMI_IRFR5410TRPBF` (43/43 PASS · `CadQuery`) |
| 116 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/ISC0702NLSATMA1_Infineon.pdf` | `ISC0702NLS` / `ISC0702NLSATMA1` (PG-TDSON-8-46) | `INFINEON_ISC0702NLSATMA1` · `TDSON8_46_ISC0702NLSATMA1` (43/43 PASS · `CadQuery`) |
| 117 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/LRB520S-30T1G_LRC.pdf` | `LRB520S-30T1G` (SOD-523 肖特基) | `LRC_LRB520S_30T1G` · `SOD523_LRC_LRB520S_30T1G` (43/43 PASS · `CadQuery`) |
| 118 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/MMBT5401_RO.pdf` | `MMBT5401` (SOT-23-3 PNP) | `RO_MMBT5401` · `SOT23_3_RO_MMBT5401` (43/43 PASS) |
| 119 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/MMBT5551LT1G_onsemi.pdf` | `MMBT5551LT1G` (SOT-23 NPN) | `ONSEMI_MMBT5551LT1G` · `SOT23_3_ONSEMI_MMBT5551LT1G` (43/43 PASS) |
| 120 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/MMSZ4685T1G_onsemi.pdf` | `MMSZ4685T1G` (SOD-123 稳压管) | `ONSEMI_MMSZ4685T1G` · `SOD123_ONSEMI_MMSZ4685T1G` (43/43 PASS · `CadQuery`) |
| 121 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/MSHM60N29D_Bruckewell.pdf` | `MSHM60N29D` (PDFN 3.3×3.3 双 NMOS) | `BRUCKEWELL_MSHM60N29D` · `PDFN3P3_DUAL_8L_BRUCKEWELL_MSHM60N29D` (43/43 PASS · `CadQuery`) |
| 122 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/MSK4005_Shikues.pdf` | `MSK4005` (SOD-523 肖特基) | `SHIKUES_MSK4005` · `SOD523_SHIKUES_MSK4005` (43/43 PASS · `CadQuery`) |
| 123 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/MSK4010_Shikues.pdf` | `MSK4010` (SOD-523 肖特基) | `SHIKUES_MSK4010` · `SOD523_SHIKUES_MSK4010` (43/43 PASS · `CadQuery`) |
| 124 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/NCEP6090AGU_NCEPower.pdf` | `NCEP6090AGU` (DFN5×6-8L NMOS) | `NCEPOWER_NCEP6090AGU` · `DFN5X6_8L_NCEPOWER_NCEP6090AGU` (43/43 PASS · `CadQuery`) |
| 125 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/PMEG6030ELPX-JSM_JSMSEMI.pdf` | `PMEG6030ELPX-JSM` (SOD-128 肖特基) | `JSMSEMI_PMEG6030ELPX_JSM` · `SOD128_JSMSEMI_PMEG6030ELPX_JSM` (43/43 PASS · `CadQuery`) |
| 126 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/RB521SM-60FHT2R_ROHM.pdf` | `RB521SM-60FHT2R` (EMD2/SOD-523 肖特基) | `ROHM_RB521SM_60FHT2R` · `EMD2_ROHM_RB521SM_60FHT2R` (43/43 PASS · `CadQuery`) |
| 127 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/S25V06D_HL.pdf` | `HLS25V06D` (PDFN3×3-8L 双 MOS) | `HL_S25V06D` · `PDFN3P3_DUAL_8L_HL_S25V06D` (43/43 PASS · `CadQuery`) |
| 128 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/SMAZ15-13-F_Diodes.pdf` | `SMAZ15-13-F` (SMA 稳压管) | `DIODES_SMAZ15_13_F` · `DO214AC_SMA_DIODES_SMAZ15_13_F` (43/43 PASS · `CadQuery`) |
| 129 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/SS210_RO.pdf` | `SS210` (SMA/DO-214AC 肖特基) | `RO_SS210` · `DO214AC_SMA_RO_SS210` (43/43 PASS · `CadQuery`) |
| 130 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/SS34_MDD.pdf` | `SS34` (SMA/DO-214AC 肖特基) | `MDD_SS34` · `DO214AC_SMA_MDD_SS34` (43/43 PASS · `CadQuery`) |
| 131 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/SS8050_RO.pdf` | `SS8050` (SOT-23 NPN) | `RO_SS8050` · `SOT23_3_RO_SS8050` (43/43 PASS) |
| 132 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/SS8550_RO.pdf` | `SS8550` (SOT-23 PNP) | `RO_SS8550` · `SOT23_3_RO_SS8550` (43/43 PASS) |
| 133 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/ST56C_MDD.pdf` | `ST56C` (SMC/DO-214AB 肖特基) | `MDD_ST56C` · `DO214AB_SMC_MDD_ST56C` (43/43 PASS · `CadQuery`) |
| 134 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/VS-30BQ060-M3-9AT_Vishay.pdf` | `VS-30BQ060-M3/9AT` (SMC/DO-214AB 肖特基) | `VISHAY_VS_30BQ060_M3_9AT` · `DO214AB_SMC_VISHAY_VS30BQ060M39AT` (43/43 PASS · `CadQuery`) |
| 135 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/XRS100N06LD_XNRUSEMI.pdf` | `XRS100N06LD` (PDFN3333-8L NMOS) | `XNRUSEMI_XRS100N06LD` · `PDFN65P330X330_XNRUSEMI_XRS100N06LD` (43/43 PASS · `CadQuery`) |
| 136 | ✅ 已建库 | Discrete | `Datasheet/Discrete_Passive/ZXTN10150DZTA_Diodes.pdf` | `ZXTN10150DZTA` (SOT-89-3L NPN) | `DIODES_ZXTN10150DZTA` · `SOT89_3_DIODES_ZXTN10150DZTA` (43/43 PASS · `CadQuery`) |
| 137 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/AP6256_AMPAK.pdf` | `AP6256` (12×12mm WiFi/BT 屏蔽模组, 47 脚) | `AMPAK_AP6256` · `LCC90P1200X1200_AMPAK_AP6256` (43/43 PASS · `CadQuery` 50 实体) |
| 138 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/CA-IF4820HD_Chipanalog.pdf` | `CA-IF4820HD` (DFN-8 RS-485) | `CHIPANALOG_CA_IF4820HD` · `DFN65P300X300X75_CHIPANALOG_CA_IF4820HD` (43/43 PASS) |
| 139 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/CH482D_WCH.pdf` | `CH482D` (QFN-20 模拟开关) | `WCH_CH482D` · `QFN50P250X450X75_WCH_CH482D` (43/43 PASS) |
| 140 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/FCS960KAAMD_Quectel.pdf` | `FCS960KAAMD` (12×12mm WiFi/BT 屏蔽模组, 44 脚) | `QUECTEL_FCS960KAAMD` · `LCC90P1200X1200_QUECTEL_FCS960KAAMD` (43/43 PASS · `CadQuery` 47 实体) |
| 141 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/HUSB253_Hynetek.pdf` | `HUSB253` (QFN4×4-24 USB PD) | `HYNETEK_HUSB253` · `QFN50P400X400X80-25N_HUSB253` (43/43 PASS) |
| 142 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/HUSB253_Hynetek_Product-Brief.pdf` | `HUSB253` (1 页产品简介，与 `#141` 同器件) | 并入 `#141 HYNETEK_HUSB253`（无额外封装变体） |
| 143 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/HUSB311BLA_Hynetek.pdf` | `HUSB311_BLA` (QFN-14L USB PD) | `HYNETEK_HUSB311BLA` · `QFN50P250X250X80-15N_HUSB311BLA` (43/43 PASS) |
| 144 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/LSF0102DQER_TI.pdf` | `LSF0102DQER` (X2SON-8 电平转换) | `TI_LSF0102DQER` · `X2SON35P100X140X40-8N_DQE` (43/43 PASS · `CadQuery`) |
| 145 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/LTV-357T-C_Lite-On.pdf` | `LTV-357T-C` (SOP-4 光耦) | `LITEON_LTV_357T_C` · `SOP254P700X210-4N_LTV357T` (43/43 PASS · `CadQuery`) |
| 146 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/PCA9539PW_TI.pdf` | `PCA9539PW` (TSSOP-24 I2C GPIO) | `TI_PCA9539PW` · `SOP65P640X120-24N_PCA9539PW` (43/43 PASS) |
| 147 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/PCA9539_NXP.pdf` | `PCA9539D` (SO24) / `PCA9539PW` (TSSOP24) / `PCA9539BS` (HVQFN24) | 3 封装全入库：`NXP_PCA9539D` / `NXP_PCA9539PW` / `NXP_PCA9539BS` (各独立符号+封装，43/43 PASS) |
| 148 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/SIT1044TK-3_SIT.pdf` | `SIT1044TK/3` (DFN3×3-8 CAN 收发器) | `SIT_SIT1044TK_3` · `DFN65P300X300X80-9N_SIT1044TK3` (43/43 PASS) |
| 149 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/TP75176E-FR_3PEAK.pdf` | `TP75176E-FR` (DFN-8 RS-485, EP 脚+0.85mm 高档) | `3PEAK_TP75176E_FR` · `DFN65P300X300X90-9N_3PEAK_TP75176E_FR` (43/43 PASS) |
| 150 | ✅ 已建库 | Interface | `Datasheet/Interface_Comm/TPI3USB4000AZMEX_TechPublic.pdf` | `TPI3USB4000AZMEX` (QFN1418-10L USB 开关) | `TECHPUBLIC_TPI3USB4000AZMEX` · `QFN40P140X180X55-10N_TPI3USB4000AZMEX` (43/43 PASS · `CadQuery`) |

---

## 第四至六批 137 份手册明细台账（`#151` ~ `#287`，全量执行 `ADR-014`）

| # | 状态 | 分类 | 手册文件 | 目标料号 / 封装 | `part_id` / 备注 |
|---:|:---:|:---|:---|:---|:---|
| 151 | ✅ 已建库 | Interface_Comm | `Datasheet/Interface_Comm/TPT75176H_3PEAK.pdf` | `TPT75176HL1-SO1R` / `VS1R` / `DF6R` (3 封装全入库) | 3 件全入库：`3PEAK_TPT75176HL1_SO1R` / `VS1R` / `DF6R` (43/43 PASS) |
| 152 | ✅ 已建库 | Interface_Comm | `Datasheet/Interface_Comm/TUSB211RWBR_TI.pdf` | `TUSB211RWBR` (RWB0012A) | `TI_TUSB211RWBR` · `X2QFN40P160X160X40-12N_TUSB211RWBR` (43/43 PASS · `CadQuery`) |
| 153 | ✅ 已建库 | Interface_Comm | `Datasheet/Interface_Comm/TUSB501DRFR_TI.pdf` | `TUSB501DRFR` (WSON (DRF)) | `TI_TUSB501DRFR` · `WSON50P200X200X80-9N_TUSB501DRFR` (43/43 PASS · `CadQuery`) |
| 154 | ✅ 已建库 | Interface_Comm | `Datasheet/Interface_Comm/YT8531C_Motorcomm.pdf` | `YT8531C-CA` (QFN 40 5x5 mm) | `MOTORCOMM_YT8531C_CA` · `QFN40P500X500X90-41N_YT8531C_CA` (43/43 PASS) |
| 155 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/GD32E512CXYX_GigaDevice.pdf` | `GD32E512CBY7TR` / `CCY7TR` / `CEY7TR` (FCCSP49 × 3) | 3 件全入库：`GIGADEVICE_GD32E512CBY7TR` / `CCY7TR` / `CEY7TR` (43/43 PASS · `CadQuery`) |
| 156 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/GD32E513CCO6_GigaDevice.pdf` | `GD32E513CCO6` (QFN48 0.35mm) | `GIGADEVICE_GD32E513CCO6` · `QFN35P500X500X55-49_GD32E513CCO6` (43/43 PASS · `ADR-015` 保留原图 0.120mm 铜距 + `R3-PCB-004` 用户工艺豁免) |
| 157 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/GD32F503CEO7_GigaDevice.pdf` | `GD32F503CEO7` (QFN48 0.35mm 10/14 交替脚) | `GIGADEVICE_GD32F503CEO7` · `QFN35P500X500X75-49_GD32F503CEO7` (43/43 PASS · `CadQuery` · `ADR-015` 保留原图 0.120mm 铜距 + `R3-PCB-004` 用户工艺豁免) |
| 158 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/MM32SPIN580C_MindMotion.pdf` | `MM32SPIN580C` (QFN48) | `MINDMOTION_MM32SPIN580C` · `QFN40P600X600X75-49N_MM32SPIN580C` (43/43 PASS) |
| 159 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/RK3576_Rockchip.pdf` | `RK3576` (FCCSP698L 698 球 3 区混合间距) | `ROCKCHIP_RK3576` · `FCCSP698L_1610X1720X100_RK3576` (43/43 PASS · `ADR-016` 12 单元原生多单元符号 · `CadQuery` 700 实体 3D) |
| 160 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/STM32G031G8U6_ST.pdf` | `STM32G031G8U6` (UFQFPN28 4×4mm) | `ST_STM32G031G8U6` · `UFQFPN50P400X400X55-28_STM32G031G8U6` (43/43 PASS · `CadQuery` · `ADR-015` 保留 ST 图 45 原尺寸 0.1243mm 角距 + `R3-PCB-004` 用户工艺豁免) |
| 161 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/STM32G473_ST.pdf` | `STM32G473` 全部 9 种封装 (QFP/QFN × 6 + BGA/WLCSP × 3) | 9 件全入库：`CEU6` / `CET6` / `RET6` / `MET6` / `VET6` / `QET6` / `MEY6TR` / `VEH6` / `PEI6` (43/43 PASS · BGA/WLCSP 均 `CadQuery`) |
| 162 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/STM32H523RCT6_ST.pdf` | `STM32H523RCT6` (LQFP64) | `ST_STM32H523RCT6` · `LQFP50P1200X1200X160-64N_STM32H523RCT6` (43/43 PASS) |
| 163 | ✅ 已建库 | MCU_SoC | `Datasheet/MCU_SoC/STM32H723VGT6_ST.pdf` | `STM32H723VGT6` (LQFP100) | `ST_STM32H723VGT6` · `LQFP50P1600X1600X160-100N_STM32H723VGT6` (43/43 PASS) |
| 164 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/GD25Q32E_GigaDevice.pdf` | `GD25Q32E` 全部 7 种封装 (`TIG`/`SIG`/`EIG`/`NIG`/`WIG`/`ZIG`/`BIG`) | 7 件全入库（含 2 款 `CadQuery` TFBGA-24，43/43 PASS） |
| 165 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/HYM8563S_HAOYU.pdf` | `HYM8563S` (MSOP8) | `HAOYU_HYM8563S` · `MSOP65P490X110-8N_HYM8563S` (43/43 PASS) |
| 166 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/M24C64-DFCT6TP-K_ST.pdf` | `M24C64-DFCT6TP/K` (WLCSP8 thin) | `ST_M24C64_DFCT6TP_K` · `WLCSP8_107X096_ST_CT` (43/43 PASS · `CadQuery`) |
| 167 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/OT2EL4C4JI-111OLP-16M_YXC.pdf` | `OT2EL4C4JI-111OLP-16M` (YSO110TR 3225-4P) | `YXC_OT2EL4C4JI_111OLP_16M` · `OSC_3225_4P_YXC_OT2_16M` (43/43 PASS · `CadQuery`) |
| 168 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/OT3EL89CJI-111YLC-12M_YXC.pdf` | `OT3EL89CJI-111YLC-12M` (YSO110TR 2520-4P) | `YXC_OT3EL89CJI_111YLC_12M` · `OSC_2520_4P_YXC_OT3_12M` (43/43 PASS · `CadQuery`) |
| 169 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/SX1M32.768KM10F30TNN_SCTF.pdf` | `SX1M32.768KM10F30TNN` (1CKM 2016-4P) | `SCTF_SX1M32_768KM10F30TNN` · `OSC_2016_4P_SCTF_SX1M` (43/43 PASS · `CadQuery`) |
| 170 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/SX3B37.400F1610F30_SCTF.pdf` | `SX3B37.400F1610F30` (3B 3225-4P) | `SCTF_SX3B37_400F1610F30` · `XTAL_3225_4P_SCTF_SX3B` (43/43 PASS · `CadQuery`) |
| 171 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/X322520MSB4SI_YXC.pdf` | `X322520MSB4SI` (YSX321SL 3225-4P) | `YXC_X322520MSB4SI` · `XTAL_3225_4P_YXC_20MSB4SI` (43/43 PASS · `CadQuery`) |
| 172 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/X322525MOB4SI_YXC.pdf` | `X322525MOB4SI` (YSX321SL 3225-4P) | `YXC_X322525MOB4SI` · `XTAL_3225_4P_YXC_25MOB4SI` (43/43 PASS · `CadQuery`) |
| 173 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/XKXGI-SUA-32.768K_YXC.pdf` | `XKXGI-SUA-32.768K` (YST310S 3215-2P) | `YXC_XKXGI_SUA_32_768K` · `XTAL_3215_2P_YXC_XKXGI` (43/43 PASS · `CadQuery`) |
| 174 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/XL2EL89CSI-111YLC-25M_YXC.pdf` | `XL2EL89CSI-111YLC-25M` (YSX321SL) | `YXC_XL2EL89CSI_111YLC_25M` · `XTAL_3225_4P_YXC_25M_YLC` (43/43 PASS · `CadQuery`) |
| 175 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/XL2EL89CSI-KPIYLC-8M_YXC.pdf` | `XL2EL89CSI-KPIYLC-8M` (YSX321SL 3225-4P) | `YXC_XL2EL89CSI_KPIYLC_8M` · `XTAL_3225_4P_YXC_8M_KPIYLC` (43/43 PASS · `CadQuery`) |
| 176 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/XL2SI-111-20M_YXC.pdf` | `XL2SI-111-20M` (YSX321SL 3225-4P) | `YXC_XL2SI_111_20M` · `XTAL_3225_4P_YXC_XL2SI_20M` (43/43 PASS · `CadQuery`) |
| 177 | ✅ 已建库 | Memory_Clock | `Datasheet/Memory_Clock/XL7LI-111-20M_YXC.pdf` | `XL7LI-111-20M` (YSX211SL 2016-4P) | `YXC_XL7LI_111_20M` · `XTAL_2016_4P_YXC_XL7LI` (43/43 PASS · `CadQuery`) |
| 178 | ✅ 已建库 | Motor_Driver | `Datasheet/Motor_Driver/DRV8311PQRRWRQ1_TI.pdf` | `DRV8311PQRRWRQ1` (RRW0024A) | `TI_DRV8311PQRRWRQ1` · `WQFN40P300X300X80-25N_DRV8311PQRRWRQ1` (43/43 PASS · `CadQuery`) |
| 179 | ✅ 已建库 | Motor_Driver | `Datasheet/Motor_Driver/DRV8316RRGFR_TI.pdf` | `DRV8316RRGFR` (RGF0040E) | `TI_DRV8316RRGFR` · `VQFN50P500X700X100-41N_DRV8316RRGFR` (43/43 PASS) |
| 180 | ✅ 已建库 | Motor_Driver | `Datasheet/Motor_Driver/DRV8328BRUYR_TI.pdf` | `DRV8328BRUYR` (RUY0028A) | `TI_DRV8328BRUYR` · `WQFN40P400X400X80-29N_DRV8328BRUYR` (43/43 PASS) |
| 181 | ✅ 已建库 | Motor_Driver | `Datasheet/Motor_Driver/MX27517_Maxinmicro.pdf` | `MX27517` (SOT23-6L) | `MAXINMICRO_MX27517` · `SOT95P280X292X145-6_MX27517` (43/43 PASS) |
| 182 | ✅ 已建库 | Motor_Driver | `Datasheet/Motor_Driver/ZH639D0NU_Semiment.pdf` | `ZH639D0NU` (QFN-24 Option 1 / 2 / 3) | 3 件全入库：`SEMIMENT_ZH639D0NU_OPT1` / `OPT2` / `OPT3` (43/43 PASS) |
| 183 | ✅ 已建库 | Other | `Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio.pdf` | `IDO-SOM7609-S1` 全部 6 款配置 (`D4E64-C`/`D8E64-C`/`D8E128-C`/`D4E32-I`/`D8E64-I`/`D8E128-I`) | 6 件全入库（每件 300 脚 152 LCC + 148 LGA、`ADR-016` 6 单元原生多单元符号、`CadQuery` 796 实体 9 色核心板 3D，43/43 PASS） |
| 184 | 📎 参考文档 | Other | `Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_2D-Drawing.pdf` | 配套参考资料 | IDO-SOM7609 2D 机械图（配套 `#183`） |
| 185 | 📎 参考文档 | Other | `Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Carrierboard-2D-Drawing.pdf` | 配套参考资料 | IDO-SOM7609 底板 2D 图（配套 `#183`） |
| 186 | 📎 参考文档 | Other | `Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Carrierboard-Ref-SCH-V1A.pdf` | 配套参考资料 | IDO-SOM7609 底板参考原理图（配套 `#183`） |
| 187 | 📎 参考文档 | Other | `Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Hardware-Design-Guide.pdf` | 配套参考资料 | IDO-SOM7609 硬件设计指南（配套 `#183`） |
| 188 | 📎 参考文档 | Other | `Datasheet/Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_SMT-Production-Guide.pdf` | 配套参考资料 | IDO-SOM7609 SMT 生产指南（配套 `#183`） |
| 189 | 📎 参考文档 | Other | `Datasheet/Other/LKD3576/LKD3576_Lingdi_2D-Drawing-LCH201-V01.pdf` | 配套参考资料 | LKD3576/LCH201-V01 2D 图（配套核心板参考） |
| 190 | 📎 参考文档 | Other | `Datasheet/Other/LKD3576/LKD3576_Lingdi_Carrierboard-Ref-SCH-V1.0.pdf` | 配套参考资料 | LKD3576 底板参考原理图（配套核心板参考） |
| 191 | 📎 参考文档 | Other | `Datasheet/Other/LKD3576/LKD3576_Lingdi_Hardware-Design-Guide-V1.0-CN.pdf` | 配套参考资料 | LKD3576 硬件设计指南（配套核心板参考） |
| 192 | 📎 参考文档 | Other | `Datasheet/Other/LKD3576/RK3576_Rockchip_Hardware-Design-Guide-V1.3-CN.pdf` | 配套参考资料 | RK3576 硬件设计指南 V1.3（配套 `#159`） |
| 193 | ✅ 已建库 | Power | `Datasheet/Power/AP74502HQTA8-7_Diodes.pdf` | `AP74502HQTA8-7` (SOT28) | `DIODES_AP74502HQTA8_7` · `SOT28_65P280X290X110_DIODES_AP74502HQ` (43/43 PASS · `CadQuery`) |
| 194 | ✅ 已建库 | Power | `Datasheet/Power/BL8072CLTR33_Belling.pdf` | `BL8072CLTR33` (SOT-223) | `BELLING_BL8072CLTR33` · `SOT223_650X350X180_BL8072CLTR33` (43/43 PASS · `CadQuery` · `LL-0025` 分段料号校验) |
| 195 | ✅ 已建库 | Power | `Datasheet/Power/BL8079AGCB5TR_Belling.pdf` | `BL8079AGCB5TR` (SOT-23-5) | `BELLING_BL8079AGCB5TR` · `SOT95P280X303X125-5N_BL8079AG` (43/43 PASS) |
| 196 | ✅ 已建库 | Power | `Datasheet/Power/BL9342_Belling.pdf` | `BL9342` (SOT23-6L) | `BELLING_BL9342` · `SOT95P280X322X135-6N_BL9342` (43/43 PASS) |
| 197 | ✅ 已建库 | Power | `Datasheet/Power/DIO5010_DIOO.pdf` | `DIO5010QL6` (0.75mm) / `DIO5010QH6` (0.55mm) | 2 件全入库：`DIOO_DIO5010QL6` / `DIOO_DIO5010QH6` (43/43 PASS · `CadQuery`) |
| 198 | ✅ 已建库 | Power | `Datasheet/Power/ETA6280S2F_ETA.pdf` | `ETA6280S2F` (SOT23-5) | `ETA_ETA6280S2F` · `SOT95P280X302X125-5N_ETA6280S2F` (43/43 PASS) |
| 199 | ✅ 已建库 | Power | `Datasheet/Power/GD30BM2016/GD30BM2016_GigaDevice.pdf` | `GD30BM2016CTTR-I` / `I01` / `I02` / `I03` / `I04` (TQFP-48 × 5) | 5 件全入库：`GIGADEVICE_GD30BM2016CTTR_I` ~ `I04` (43/43 PASS) |
| 200 | 📎 参考文档 | Power | `Datasheet/Power/GD30BM2016/GD30BM2016_GigaDevice_App-Note-Commands-RevB.pdf` | 配套参考资料 | GD30BM2016 命令应用笔记 RevB（配套 `#199`） |
| 201 | 📎 参考文档 | Power | `Datasheet/Power/GD30BM2016/GD30BM2016_GigaDevice_App-Note-Migration-RevD.pdf` | 配套参考资料 | GD30BM2016 迁移应用笔记 RevD（配套 `#199`） |
| 202 | 📎 参考文档 | Power | `Datasheet/Power/GD30BM2016/GD30BM2016_GigaDevice_App-Note-Register-Maps-RevC.pdf` | 配套参考资料 | GD30BM2016 寄存器映射 RevC（配套 `#199`） |
| 203 | 📎 参考文档 | Power | `Datasheet/Power/GD30BM2016/GD30BM2016_GigaDevice_EVB-User-Guide-RevA.pdf` | 配套参考资料 | GD30BM2016 EVB 用户手册 RevA（配套 `#199`） |
| 204 | 📎 参考文档 | Power | `Datasheet/Power/GD30BM2016/GD30BM2016_GigaDevice_EVB-User-Guide-RevB-Sch-PCB.pdf` | 配套参考资料 | GD30BM2016 EVB 原理图与 PCB RevB（配套 `#199`） |
| 205 | 📎 参考文档 | Power | `Datasheet/Power/GD30BM2016/GD30BM2016_GigaDevice_Software-User-Guide-RevC.pdf` | 配套参考资料 | GD30BM2016 软件用户手册 RevC（配套 `#199`） |
| 206 | ✅ 已建库 | Power | `Datasheet/Power/JW5026_JoulWatt.pdf` | `JW5026SOTB#TRPBF` (SOT23-6) | `JOULWATT_JW5026SOTB_TRPBF` · `SOT23_6_JOULWATT_JW5026SOTB_TRPBF` (43/43 PASS) |
| 207 | ✅ 已建库 | Power | `Datasheet/Power/LGS5145_Legend-Si.pdf` | `LGS5145` (SOT23-6) | `LEGENDSI_LGS5145` · `SOT23_6_LEGENDSI_LGS5145` (43/43 PASS) |
| 208 | ✅ 已建库 | Power | `Datasheet/Power/LM5122MHX-NOPB_TI.pdf` | `LM5122MHX/NOPB` (HTSSOP) | `TI_LM5122MHX_NOPB` · `HTSSOP_20_EP_TI_LM5122MHX_NOPB` (43/43 PASS · `CadQuery`) |
| 209 | ✅ 已建库 | Power | `Datasheet/Power/LM5164DDAR_TI.pdf` | `LM5164DDAR` (SO PowerPAD) | `TI_LM5164DDAR` · `SOIC_8_EP_TI_LM5164DDAR` (43/43 PASS · `CadQuery`) |
| 210 | ✅ 已建库 | Power | `Datasheet/Power/ME6211C33M5G-N_Microne.pdf` | `ME6211C33M5G-N` (SOT23-5) | `MICRONE_ME6211C33M5G_N` · `SOT23_5_MICRONE_ME6211C33M5G_N` (43/43 PASS) |
| 211 | ✅ 已建库 | Power | `Datasheet/Power/MK9019GAD_Meraki.pdf` | `MK9019GAD` (ESOP-8) | `MERAKI_MK9019GAD` · `ESOP_8_EP_MERAKI_MK9019GAD` (43/43 PASS · `CadQuery`) |
| 212 | ✅ 已建库 | Power | `Datasheet/Power/MP2459_MPS.pdf` | `MP2459GJ-Z` (TSOT23-6) | `MPS_MP2459GJ_Z` · `TSOT23_6_MPS_MP2459GJ_Z` (43/43 PASS) |
| 213 | ✅ 已建库 | Power | `Datasheet/Power/MP2665AGQB-0000-P_MPS.pdf` | `MP2665AGQB-0000` (QFN-12) | `MPS_MP2665AGQB_0000` · `QFN_12_2P5X3_MPS_MP2665AGQB_0000` (43/43 PASS · `CadQuery`) |
| 214 | ✅ 已建库 | Power | `Datasheet/Power/MP2797_MPS.pdf` | `MP2797DFP-0000-T` (TQFP-48) | `MPS_MP2797DFP_0000_T` · `TQFP_48_7X7_MPS_MP2797DFP_0000_T` (43/43 PASS) |
| 215 | ✅ 已建库 | Power | `Datasheet/Power/MP4201_MPS.pdf` | `MP4201GQJ-0000` (QFN-32) | `MPS_MP4201GQJ_0000` · `QFN_32_5X6_EP_MPS_MP4201GQJ_0000` (43/43 PASS · `CadQuery`) |
| 216 | ✅ 已建库 | Power | `Datasheet/Power/MP4582_MPS.pdf` | `MP4582GQVE-Z` (QFN-19) | `MPS_MP4582GQVE_Z` · `QFN_19_3X5_WF_MPS_MP4582GQVE_Z` (43/43 PASS · `CadQuery`) |
| 217 | ✅ 已建库 | Power | `Datasheet/Power/MPM4710GPA-P_MPS.pdf` | `MPM4710GPA-P` (ECLGA-14) | `MPS_MPM4710GPA_P` · `ECLGA_14_2P5X2P5_MPS_MPM4710GPA_P` (43/43 PASS · `CadQuery`) |
| 218 | ✅ 已建库 | Power | `Datasheet/Power/MX74700T_Maxinmicro.pdf` | `MX74700T` (SOT23-6) | `MAXINMICRO_MX74700T` · `SOT23_6_MAXINMICRO_MX74700T` (43/43 PASS) |
| 219 | ✅ 已建库 | Power | `Datasheet/Power/SC8808/SC88040_Southchip.pdf` | `SC88040QDGR` (QFN 5x6-36) | `SOUTHCHIP_SC88040QDGR` · `QFN50P500X600X95_36EP_SC88040` (43/43 PASS) |
| 220 | ✅ 已建库 | Power | `Datasheet/Power/SC8808/SC8808_Southchip.pdf` | `SC8808QDGR` (QFN 5x6-36) | `SOUTHCHIP_SC8808QDGR` · `QFN50P500X600X95_36EP_SC8808` (43/43 PASS) |
| 221 | 📎 参考文档 | Power | `Datasheet/Power/SC8808/SC8808_Southchip_App-Note-v0.0.4.pdf` | 配套参考资料 | SC8808 应用笔记 v0.0.4（配套 `#220`） |
| 222 | 📎 参考文档 | Power | `Datasheet/Power/SC8808/SC8808_Southchip_EVM-C198-PDFN5x6-Ref-SCH.pdf` | 配套参考资料 | SC8808 EVM C198 PDFN5×6 参考图（配套 `#220`） |
| 223 | 📎 参考文档 | Power | `Datasheet/Power/SC8808/SC8808_Southchip_EVM-C198.1-TOLL-Ref-SCH.pdf` | 配套参考资料 | SC8808 EVM C198.1 TOLL 参考图（配套 `#220`） |
| 224 | 📎 参考文档 | Power | `Datasheet/Power/SC8808/SC8808_Southchip_EVM-User-Guide-v0.0.3.pdf` | 配套参考资料 | SC8808 EVM 用户手册 v0.0.3（配套 `#220`） |
| 225 | 📎 参考文档 | Power | `Datasheet/Power/SC8808/SC8808_Southchip_I2C-Guide-v0.1.pdf` | 配套参考资料 | 南芯 I2C 调试指南 v0.1（配套 `#220`） |
| 226 | 📎 参考文档 | Power | `Datasheet/Power/SC8808/SC8808_Southchip_Promotion-Slides-v1.1.5.pdf` | 配套参考资料 | SC8808 产品推广资料 v1.1.5（配套 `#220`） |
| 227 | ✅ 已建库 | Power | `Datasheet/Power/SCT2400TVBR_SCT.pdf` | `SCT2400TVBR` (TSOT23-6) | `SCT_SCT2400TVBR` · `TSOT95P280X290X95_6_SCT2400TVBR` (43/43 PASS) |
| 228 | ✅ 已建库 | Power | `Datasheet/Power/SGM2036S-ADJXN5G-TR_SGMICRO.pdf` | `SGM2036S-ADJXN5G/TR` (SOT-23-5) | `SGMICRO_SGM2036S_ADJXN5G_TR` · `SOT95P280X290X145_5_SGM2036S_ADJ` (43/43 PASS) |
| 229 | ✅ 已建库 | Power | `Datasheet/Power/SGM2047A-3.3XN5G-TR_SGMICRO.pdf` | `SGM2047A-3.3XN5G/TR` (SOT-23-5) | `SGMICRO_SGM2047A_3P3XN5G_TR` · `SOT95P280X290X145_5_SGM2047A_3P3` (43/43 PASS) |
| 230 | ✅ 已建库 | Power | `Datasheet/Power/SGM6061XTD10G-TR_SGMICRO.pdf` | `SGM6061XTD10G/TR` (TDFN-3×3-10L) | `SGMICRO_SGM6061XTD10G_TR` · `DFN50P300X300X80_10EP_SGM6061` (43/43 PASS) |
| 231 | ✅ 已建库 | Power | `Datasheet/Power/SGM61163XTRI14G-TR_SGMICRO.pdf` | `SGM61163XTRI14G/TR` (TQFN-3.5×3.5-14L) | `SGMICRO_SGM61163XTRI14G_TR` · `TQFN50P350X350X80_14EP_SGM61163` (43/43 PASS · `CadQuery`) |
| 232 | ✅ 已建库 | Power | `Datasheet/Power/SGM61235_SGMICRO.pdf` | `SGM61235BXTN6G/TR` (TSOT-23-6) | `SGMICRO_SGM61235BXTN6G_TR` · `TSOT95P280X294X110_6_SGM61235B` (43/43 PASS) |
| 233 | ✅ 已建库 | Power | `Datasheet/Power/SGM61720_SGMICRO.pdf` | `SGM61720YPS8G/TR` (SOIC-8 (Exposed Pad)) | `SGMICRO_SGM61720YPS8G_TR` · `SOIC127P600X490X170_8EP_SGM61720` (43/43 PASS · `CadQuery`) |
| 234 | ✅ 已建库 | Power | `Datasheet/Power/SP1117V33TC_Siliup.pdf` | `SP1117V33TC` (SOT-223) | `SILIUP_SP1117V33TC` · `SOT223_230P695X630X180_4_SILIUP_1117` (43/43 PASS · `CadQuery`) |
| 235 | ✅ 已建库 | Power | `Datasheet/Power/SQ27000SXC_Silergy.pdf` | `SQ27000SXC` (DFN4×4-8) | `SILERGY_SQ27000SXC` · `DFN80P400X400X75_9_SQ27000SXC` (43/43 PASS) |
| 236 | ✅ 已建库 | Power | `Datasheet/Power/SY6280AAC_Silergy.pdf` | `SY6280AAC` (SOT23-5) | `SILERGY_SY6280AAC` · `SOT95P285X295X115_5_SY6280AAC` (43/43 PASS) |
| 237 | ✅ 已建库 | Power | `Datasheet/Power/SY8089A1AAC_Silergy.pdf` | `SY8089A1AAC` (SOT23-5) | `SILERGY_SY8089A1AAC` · `SOT95P285X295X120_5_SY8089A1AAC` (43/43 PASS) |
| 238 | ✅ 已建库 | Power | `Datasheet/Power/SY8511B_Silergy.pdf` | `SY8511BADC` (TSOT23-6) | `SILERGY_SY8511BADC` · `TSOT95P285X295X100_6_SY8511BADC` (43/43 PASS) |
| 239 | ✅ 已建库 | Power | `Datasheet/Power/TPL903233-DF1R_3PEAK.pdf` | `TPL903233-DF1R` (DFN1x1-4) | `3PEAK_TPL903233_DF1R` · `DF1_100X100P65_5_TPL903233` (43/43 PASS · `CadQuery`) |
| 240 | ✅ 已建库 | Power | `Datasheet/Power/TPS16630RGER_TI.pdf` | `TPS16630RGER` (RGE0024H) | `TI_TPS16630RGER` · `VQFN50P400X400X100_25_TPS16630RGER` (43/43 PASS) |
| 241 | ✅ 已建库 | Power | `Datasheet/Power/TPS7A2033PDQNR_TI.pdf` | `TPS7A2033PDQNR` (DQN0004A) | `TI_TPS7A2033PDQNR` · `X2SON65P100X100X40_5_TPS7A2033PDQNR` (43/43 PASS · `CadQuery`) |
| 242 | ✅ 已建库 | Power | `Datasheet/Power/XC6503D331MR-G_Torex.pdf` | `XC6503D331MR-G` (SOT-25) | `TOREX_XC6503D331MR_G` · `SOT95P280X290X115_5_XC6503D331` (43/43 PASS) |
| 243 | ✅ 已建库 | Power | `Datasheet/Power/YX59012_Belling.pdf` | `YX59012ST26R` (SOT23-6) | `SHININGIC_YX59012ST26R` · `SOT95P280X292X115_6_YX59012ST26R` (43/43 PASS) |
| 244 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/0452-Series_Littelfuse.pdf` | `0452.375MRL` ~ `0452012.MRL` (全 14 档电流慢断保险丝) | 14 件全入库（`375mA`–`12A`，均含 `F:保险丝` 参数与 `CadQuery` 陶瓷金帽 3D，43/43 PASS） |
| 245 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/0603L005-60AR_LUTE.pdf` | `0603L005/60AR` (0603) | `LUTE_0603L005_60AR` · `FUSE0603_LUTE_0603L005_60AR` (43/43 PASS) |
| 246 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/0603L010-40XR_LUTE.pdf` | `0603L010/40XR` (0603) | `LUTE_0603L010_40XR` · `FUSE0603_LUTE_0603L010_40XR` (43/43 PASS) |
| 247 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/0805L001-60V_YTL.pdf` | `0805L001/60V` (0805) | `YTL_0805L001_60V` · `FUSE0805_YTL_0805L001_60V` (43/43 PASS) |
| 248 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/1032-F30A-250V_JKSEMI.pdf` | `1032 DBF` (`1032-F30A-250V`, 30A 250V 快断) | `JKSEMI_1032_F30A_250V` · `FUSE_1032_JKSEMI_1032_F30A_250V` (43/43 PASS · `CadQuery` · `physical_terminals` 精准对齐推荐长焊盘) |
| 249 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/1206L016-60NR_LUTE.pdf` | `1206L016/60NR` (1206) | `LUTE_1206L016_60NR` · `FUSE1206_LUTE_1206L016_60NR` (43/43 PASS) |
| 250 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/ESD36VF1_JSCJ.pdf` | `ESD36VF1` (WBFBP-02C) | `JSCJ_ESD36VF1` · `WBFBP02C_100X60_ESD36VF1` (43/43 PASS · `CadQuery`) |
| 251 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/ESD5341N_TechPublic.pdf` | `ESD5341N` (DFN1006-2) | `TECHPUBLIC_ESD5341N` · `DFN1006_2_TECHPUBLIC_ESD5341N` (43/43 PASS · `CadQuery`) |
| 252 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/ESDM3551N2T5G_onsemi.pdf` | `ESDM3551N2T5G` (X2DFN2) | `ONSEMI_ESDM3551N2T5G` · `X2DFN2_714AB_ONSEMI_ESDM3551N2T5G` (43/43 PASS · `CadQuery`) |
| 253 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/FTR0603-004_FTR.pdf` | `FTR0603-004` (0603) | `FTR_FTR0603_004` · `FUSE0603_FTR_FTR0603_004` (43/43 PASS) |
| 254 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/IP4283CZ10-TBA-115_Nexperia.pdf` | `IP4283CZ10-TBA,115` (DFN2510-10) | `NEXPERIA_IP4283CZ10_TBA_115` · `DFN2510_10_NEXPERIA_IP4283CZ10_TBA_115` (43/43 PASS · `CadQuery`) |
| 255 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/LTC2410-2150TSK_LUTE.pdf` | `LTC2410-2150TSK` (2410) | `LUTE_LTC2410_2150TSK` · `FUSE2410_LUTE_LTC2410_2150TSK` (43/43 PASS · `CadQuery`) |
| 256 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PESD0402MS05-MS_MSKSEMI.pdf` | `PESD0402MS05-MS` (0402) | `MSKSEMI_PESD0402MS05_MS` · `DFN0402_MSKSEMI_PESD0402MS05_MS` (43/43 PASS · `CadQuery`) |
| 257 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PESD2USB3UV-TR_TechPublic.pdf` | `PESD2USB3UV-TR` (SOT-23) | `TECHPUBLIC_PESD2USB3UV_TR` · `SOT23_3_TECHPUBLIC_PESD2USB3UV_TR` (43/43 PASS) |
| 258 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PESD36VL1BA-ES_ElecSuper.pdf` | `PESD36VL1BA-ES` (SOD-323) | `ELECSUPER_PESD36VL1BA_ES` · `SOD323_ELECSUPER_PESD36VL1BA_ES` (43/43 PASS · `CadQuery`) |
| 259 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PESD36VL1BA_FUXINSEMI.pdf` | `PESD36VL1BA` (SOD-323) | `FUXINSEMI_PESD36VL1BA` · `SOD323_FUXINSEMI_PESD36VL1BA` (43/43 PASS · `CadQuery`) |
| 260 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PESD36VS1UL_TechPublic.pdf` | `PESD36VS1UL` (DFN1006-2) | `TECHPUBLIC_PESD36VS1UL` · `DFN1006_2_TECHPUBLIC_PESD36VS1UL` (43/43 PASS · `CadQuery`) |
| 261 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PESD5V0S1BB_KUU.pdf` | `PESD5V0S1BB` (SOD-523) | `KUU_PESD5V0S1BB` · `SOD523_KUU_PESD5V0S1BB` (43/43 PASS · `CadQuery`) |
| 262 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PTVS30VZ1UPAZ_Nexperia.pdf` | `PTVS30VZ1UPA` (DFN2020-3 (SOT1061-3)) | `NEXPERIA_PTVS30VZ1UPAZ` · `DFN2020_3_NEXPERIA_PTVS30VZ1UPAZ` (43/43 PASS · `CadQuery`) |
| 263 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PTVSHC2EN4V8UF_Prisemi.pdf` | `PTVSHC2EN4V8UF` (DFN1610-2L) | `PRISEMI_PTVSHC2EN4V8UF` · `DFN1610_2L_PRISEMI_PTVSHC2EN4V8UF` (43/43 PASS · `CadQuery`) |
| 264 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/PTVSHC2EN7VU_Prisemi.pdf` | `PTVSHC2EN7VU` (DFN1610-2L) | `PRISEMI_PTVSHC2EN7VU` · `DFN1610_2L_PRISEMI_PTVSHC2EN7VU` (43/43 PASS · `CadQuery`) |
| 265 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/RCLAMP0524P-N_BORN.pdf` | `RCLAMP0524P-N` (DFN10L(2.5mmx1.0mm)) | `BORN_RCLAMP0524P_N` · `DFN2510_10_BORN_RCLAMP0524P_N` (43/43 PASS · `CadQuery`) |
| 266 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMAJ30CA_RUILON.pdf` | `SMAJ30CA` (DO-214AC/SMA) | `RUILON_SMAJ30CA` · `DO214AC_SMA_RUILON_SMAJ30CA` (43/43 PASS · `CadQuery`) |
| 267 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMAJ33CA_RO.pdf` | `SMAJ33CA` (SMA/DO-214AC) | `RO_SMAJ33CA` · `DO214AC_SMA_RO_SMAJ33CA` (43/43 PASS · `CadQuery`) |
| 268 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMAJ5.0A_Littelfuse.pdf` | `SMAJ5.0A` (DO-214AC/SMA) | `LITTELFUSE_SMAJ5_0A` · `DO214AC_SMA_LITTELFUSE_SMAJ5_0A` (43/43 PASS · `CadQuery`) |
| 269 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMBJ48CA_Littelfuse.pdf` | `SMBJ48CA` (DO-214AA/SMB J-Bend) | `LITTELFUSE_SMBJ48CA` · `DO214AA_SMB_LITTELFUSE_SMBJ48CA` (43/43 PASS · `CadQuery`) |
| 270 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMBJ54A_RO.pdf` | `SMBJ54A` (SMB/DO-214AA) | `RO_SMBJ54A` · `DO214AA_SMB_RO_SMBJ54A` (43/43 PASS · `CadQuery`) |
| 271 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMCJ43A_MDD.pdf` | `SMCJ43A` (DO-214AB/SMC) | `MDD_SMCJ43A` · `DO214AB_SMC_MDD_SMCJ43A` (43/43 PASS · `CadQuery`) |
| 272 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMCJ48CA_RO.pdf` | `SMCJ48CA` (SMC/DO-214AB) | `RO_SMCJ48CA` · `DO214AB_SMC_RO_SMCJ48CA` (43/43 PASS · `CadQuery`) |
| 273 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMCJ54CA_Jingdao.pdf` | `SMCJ54CA` (SMC) | `JINGDAO_SMCJ54CA` · `DO214AB_SMC_JINGDAO_SMCJ54CA` (43/43 PASS · `CadQuery`) |
| 274 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMD1206-150-16_RO.pdf` | `SMD1206-150-16` (SMD1206) | `RO_SMD1206_150_16` · `FUSE1206_RO_SMD1206_150_16` (43/43 PASS) |
| 275 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMF200CA_Jingdao.pdf` | `SMF200CA` (SOD-123FL) | `JINGDAO_SMF200CA` · `SOD123FL_JINGDAO_SMF200CA` (43/43 PASS · `CadQuery`) |
| 276 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/SMF40CA_Jingdao.pdf` | `SMF40CA` (SOD-123FL) | `JINGDAO_SMF40CA` · `SOD123FL_JINGDAO_SMF40CA` (43/43 PASS · `CadQuery`) |
| 277 | ✅ 已建库 | Protection_ESD | `Datasheet/Protection_ESD/TPESD7538P_TechPublic.pdf` | `TPESD7538P` (DFN3810-9) | `TECHPUBLIC_TPESD7538P` · `DFN3810_9_TECHPUBLIC_TPESD7538P` (43/43 PASS · `CadQuery`) |
| 278 | ✅ 已建库 | Sensor | `Datasheet/Sensor/AK09919C_AKM.pdf` | `AK09919C` (4-pin WL-CSP (BGA)) | `AKM_AK09919C` · `WLCSP4_076X076_P040_AKM_AK09919C` (43/43 PASS · `CadQuery`) |
| 279 | ✅ 已建库 | Sensor | `Datasheet/Sensor/BMM350_Bosch.pdf` | `0273.017.027` (WLCSP) | `BOSCH_BMM350` · `WLCSP9_128X128_P040_BOSCH_BMM350` (43/43 PASS · `CadQuery`) |
| 280 | ✅ 已建库 | Sensor | `Datasheet/Sensor/HAL4903SO_Hallwee.pdf` | `HAL4903SO` (SOT-23-3L) | `HALLWEE_HAL4903SO` · `SOT23_3_SO_HALLWEE_HAL4903` (43/43 PASS · `CadQuery`) |
| 281 | ✅ 已建库 | Sensor | `Datasheet/Sensor/ICM-42688-P_TDK-InvenSense.pdf` | `ICM-42688-P` (14-Pin LGA) | `TDK_ICM_42688_P` · `LGA14_300X250_P050_TDK_ICM42688P` (43/43 PASS · `CadQuery`) |
| 282 | ✅ 已建库 | Sensor | `Datasheet/Sensor/LSM6DSV16X_ST.pdf` | `LSM6DSV16X` (LGA-14L) | `ST_LSM6DSV16X` · `LGA14_300X250_P050_ST_LSM6DSV16X` (43/43 PASS · `CadQuery`) |
| 283 | ⏸️ 缺封装暂缓 | Sensor | `Datasheet/Sensor/MLS3042-B27-DF08_Matrixopto.pdf` | `MLS3042-B27-DF08` (DFN-0811) | 缺封装暂缓：手册第 9 页缺少端脚长度及底部未编号金属框 PCB 焊盘说明（待补图后建库） |
| 284 | ✅ 已建库 | Sensor | `Datasheet/Sensor/NCP03XH103F05RL_Murata.pdf` | `NCP03XH103F05RL` (NCP03series) | `MURATA_NCP03XH103F05RL` · `NTC0201_060X030_MURATA_NCP03XH103F05RL` (43/43 PASS) |
| 285 | ✅ 已建库 | Sensor | `Datasheet/Sensor/TMR4101_MDT_App-Note-AN-040001.pdf` | `TMR4101` (DFN4L 1.32×0.66mm) | `MDT_TMR4101` · `DFN49P132X66X30-5_TMR4101` (43/43 PASS · `CadQuery` · 保留 AN-040001 图 6 原尺寸 0.140mm 铜距 + `R3-PCB-004` 用户工艺豁免) |
| 286 | ✅ 已建库 | Sensor | `Datasheet/Sensor/VEML6030_Vishay.pdf` | `VEML6030` (OPLGA-6 2.0×2.0×0.87mm) | `VISHAY_VEML6030` · `OPLGA6_200X200X87_VISHAY_VEML6030` (43/43 PASS · `CadQuery` 8 色半透明光学封装 · `physical_terminals`) |
| 287 | ✅ 已建库 | Sensor | `Datasheet/Sensor/VL53L9CXV0VE-1_ST.pdf` | `VL53L9CXV0VE/1` (Optical LGA) | `ST_VL53L9CXV0VE_1` · `OLGA42_1283X610_ST_VL53L9CX` (43/43 PASS · `CadQuery`) |
