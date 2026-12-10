# 元器件资料索引

## 快速查找

本页供工程师和 AI 代理按分类浏览数据手册、参考手册及应用笔记。脚本或代理可读取 [index.json](index.json)，按 `part_number`、`category` 和 `tags` 筛选，或通过 `categories[].keywords` 查找适合的分类。每条记录的 `path` 都是相对于仓库根目录的文件路径。

## 命名与归档

- 路径格式为 `Datasheet/<Category>/[<SubFolder>/]<PartNumber>_<Manufacturer>[_<Notes>].<ext>`。下划线 `_` 仅用于分隔文件名的两到三个字段。各字段及可选子目录仅使用 ASCII 字母、数字、连字符和点，首尾必须为字母或数字，且禁用连续的 `--` 和 `..`。扩展名须使用小写，支持 `pdf`、`xlsx`、`xls`、`docx`、`doc`、`md`、`txt`、`csv`。
- `PartNumber` 使用订购型号或系列标识，字段内的空格及斜杠等特殊标点用 `-` 规范化。厂商单独放在 `Manufacturer` 字段，使用英文短名并省略冗长的公司后缀，已登记的厂商按规范拼写。仅在无法从资料确认厂商时使用 `Unknown`。[厂商短名和别名表](../rules/datasheet_naming.yaml)
- 标准完整手册省略 `Notes`。简报、附属资料或需区分的版本使用连字符连接的说明，例如 `Product-Brief`、`Reference-Manual`。复杂器件的多份资料可置于一个以型号命名的子目录内，配套器件的资料仍按其自身型号和厂商命名。
- 合规示例为 `GH-Series_JST.pdf`、`HUSB253_Hynetek_Product-Brief.pdf` 和 `Other/LKD3576/LKD3576_Lingdi_Pinmux-V1.0.xlsx`。错误示例包括 `JST_GH_Series_JST.pdf`（多余的下划线）、`RM0433.pdf`（缺厂商）和 `0452-Series_Littelfuse.PDF`（扩展名大写）。
- 脚本从文件名填充新条目的 `part_number` 和 `manufacturer`。移动或重命名时，先在 `index.json` 更新原条目的 `path` 以保留说明、标签等元数据。

在仓库根目录执行以下命令。默认模式校验命名后更新两份索引，`--check-naming` 仅校验命名，`--check` 同时校验命名和索引是否最新。

```powershell
.\.venv\Scripts\python.exe scripts/update_datasheet_index.py
.\.venv\Scripts\python.exe scripts/update_datasheet_index.py --check-naming
.\.venv\Scripts\python.exe scripts/update_datasheet_index.py --check
```

<!-- AUTO-INDEX:START -->

## 分类目录

| 目录路径 | 分类名称 | 适用范围与关键词 | 手册数量 |
| --- | --- | --- | ---: |
| [Datasheet/MCU_SoC/](./MCU_SoC/) | 微控制器与处理器 / MCU / SoC / FPGA | 微控制器、处理器、片上系统和可编程逻辑器件。MCU、SoC、MPU、DSP、FPGA、STM32、ESP32、ARM、RISC-V、微控制器、处理器 | 9 |
| [Datasheet/Power/](./Power/) | 电源管理 / Power Management | 电源转换、稳压、电池管理、电源切换与监控。DC-DC、Buck、Boost、LDO、PMIC、BMS、电池管理、理想二极管、负载开关、电源监控 | 56 |
| [Datasheet/Motor_Driver/](./Motor_Driver/) | 电机驱动与功率级 / Motor Drivers and Power Stages | 电机驱动器、功率开关及电机控制用电流采样器件。栅极驱动、Gate Driver、H-Bridge、三相驱动、MOSFET、GaN、IGBT、电流采样放大器 | 5 |
| [Datasheet/Sensor/](./Sensor/) | 传感器 / Sensors | 运动、位置、电气量、环境、测距及力学传感器。IMU、陀螺仪、加速度计、编码器、磁传感器、电流传感器、电压传感器、温湿度、ToF、LiDAR、超声波、力传感器、压力传感器 | 10 |
| [Datasheet/Interface_Comm/](./Interface_Comm/) | 通信与接口 / Interfaces and Communications | 有线总线、网络接口、接口扩展、隔离和无线通信器件。CAN、CAN-FD、RS485、RS232、Ethernet PHY、Ethernet Switch、USB、I2C 扩展、SPI 扩展、隔离器、Wi-Fi、BLE、UWB | 18 |
| [Datasheet/Analog_Logic/](./Analog_Logic/) | 模拟与逻辑器件 / Analog and Logic | 模拟信号调理、数据转换、逻辑与电压基准。运放、Op-Amp、比较器、ADC、DAC、电平转换、逻辑门、模拟开关、电压基准 | 5 |
| [Datasheet/Memory_Clock/](./Memory_Clock/) | 存储与时钟 / Memory and Clocks | 易失与非易失存储器、振荡源、时钟分配及实时时钟。NOR Flash、NAND Flash、EEPROM、FRAM、SRAM、晶振、振荡器、时钟缓冲、时钟发生器、RTC | 14 |
| [Datasheet/Protection_ESD/](./Protection_ESD/) | 保护器件 / Protection and ESD | 浪涌、静电、反接、过压和过流保护器件。TVS、ESD、eFuse、保险丝、热敏电阻、NTC、PTC、防反接、过压保护、过流保护 | 34 |
| [Datasheet/Discrete_Passive/](./Discrete_Passive/) | 分立与无源器件 / Discrete and Passive Components | 分立半导体和需要单独归档资料的无源元件。二极管、肖特基、稳压管、三极管、BJT、电感、电容、磁珠、电阻 | 47 |
| [Datasheet/Connector_Electromechanical/](./Connector_Electromechanical/) | 连接器与机电元件 / Connectors and Electromechanical Components | 互连、机电开关、光电元件及声光提示器件。板对板、线对板、连接器、接插件、继电器、开关、光耦、LED、蜂鸣器 | 88 |
| [Datasheet/Other/](./Other/) | 其他器件与通用资料 / Other Components and General References | 通用技术文档、模块资料和未归入其他分类的器件资料。模块、参考设计、应用笔记、App Note | 18 |

## 手册清单

| 分类 | 器件型号 | 厂商 | 文件链接 | 说明 | 标签 |
| --- | --- | --- | --- | --- | --- |
| MCU_SoC | GD32E512CXYX | GigaDevice | [GD32E512CXYX_GigaDevice.pdf](./MCU_SoC/GD32E512CXYX_GigaDevice.pdf) | MCU/SoC/处理器 | GD32E512CXYX、FCCSP49_3X3X0.65、local |
| MCU_SoC | GD32E513CCO6 | GigaDevice | [GD32E513CCO6_GigaDevice.pdf](./MCU_SoC/GD32E513CCO6_GigaDevice.pdf) | MCU/SoC/处理器 · GigaDevice official GD32E513xx Rev 1.4 datasheet (115 pages) | GD32E513CCO6、QFN-48、LCSC:C48542823 |
| MCU_SoC | GD32F503CEO7 | GigaDevice | [GD32F503CEO7_GigaDevice.pdf](./MCU_SoC/GD32F503CEO7_GigaDevice.pdf) | MCU/SoC/处理器 | GD32F503CEO7、QFN-48、local |
| MCU_SoC | MM32SPIN580C | MindMotion | [MM32SPIN580C_MindMotion.pdf](./MCU_SoC/MM32SPIN580C_MindMotion.pdf) | MCU/SoC/处理器 | MM32SPIN580C、QFN-48、local |
| MCU_SoC | RK3576 | Rockchip | [RK3576_Rockchip.pdf](./MCU_SoC/RK3576_Rockchip.pdf) | MCU/SoC · Rockchip RK3576 官方数据手册 Rev 1.1（47 页，配套 IDO-SOM7609 与 LKD3576 核心板） | RK3576、SoC、IDO-SOM7609、LKD3576、瑞芯微、local、Datasheet、Rev1.1 |
| MCU_SoC | STM32G031G8U6 | ST | [STM32G031G8U6_ST.pdf](./MCU_SoC/STM32G031G8U6_ST.pdf) | MCU/SoC/处理器 | STM32G031G8U6、UFQFPN-28_L4.0-W4.0-P0.50-BL、LCSC:C432211 |
| MCU_SoC | STM32G473 | ST | [STM32G473_ST.pdf](./MCU_SoC/STM32G473_ST.pdf) | MCU/SoC/处理器 · Covers STM32G473MEY3TR, STM32G473QET6, STM32G473VET6 | STM32G473MEY3TR、STM32G473QET6、STM32G473VET6、LQFP-100、WLCSP-81、local |
| MCU_SoC | STM32H523RCT6 | ST | [STM32H523RCT6_ST.pdf](./MCU_SoC/STM32H523RCT6_ST.pdf) | MCU/SoC/处理器 | STM32H523RCT6、QFP50P1200X1200X160-64N、LCSC:C26125142 |
| MCU_SoC | STM32H723VGT6 | ST | [STM32H723VGT6_ST.pdf](./MCU_SoC/STM32H723VGT6_ST.pdf) | MCU/SoC/处理器 | STM32H723VGT6、LQFP-100、LCSC:C730142 |
| Power | AP74502HQTA8-7 | Diodes | [AP74502HQTA8-7_Diodes.pdf](./Power/AP74502HQTA8-7_Diodes.pdf) | 电源管理 (DC-DC/LDO/PMIC) | AP74502HQTA8-7、SOT-23-8、local |
| Power | BL8072CLTR33 | Belling | [BL8072CLTR33_Belling.pdf](./Power/BL8072CLTR33_Belling.pdf) | 电源管理 (DC-DC/LDO/PMIC) · Shanghai Belling BL8072 2A LDO datasheet | BL8072CLTR33、SOT-223、LCSC:C843780 |
| Power | BL8079AGCB5TR | Belling | [BL8079AGCB5TR_Belling.pdf](./Power/BL8079AGCB5TR_Belling.pdf) | 电源管理 (DC-DC/LDO/PMIC) | BL8079AGCB5TR、SOT-23-5、local |
| Power | BL9342 | Belling | [BL9342_Belling.pdf](./Power/BL9342_Belling.pdf) | 电源管理 (DC-DC/LDO/PMIC) | BL9342、SOT-23-6、LCSC:C93176 |
| Power | DIO5010 | DIOO | [DIO5010_DIOO.pdf](./Power/DIO5010_DIOO.pdf) | 电源管理 (DC-DC/LDO/PMIC) | DIO5010、SON-6、local |
| Power | ETA6280S2F | ETA | [ETA6280S2F_ETA.pdf](./Power/ETA6280S2F_ETA.pdf) | 电源管理 (DC-DC/LDO/PMIC) | ETA6280S2F、SOT-23-5、local |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice.pdf](./Power/GD30BM2016/GD30BM2016_GigaDevice.pdf) | BMS/AFE/充放电管理 · GD30BM2016 数据手册中文版 Rev1.5（Covers GD30BM2016CTTY-I02, GDE30BM2016） | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、Datasheet、Rev1.5 |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice_App-Note-Commands-RevB.pdf](./Power/GD30BM2016/GD30BM2016_GigaDevice_App-Note-Commands-RevB.pdf) | BMS/AFE/充放电管理 · GD30BM2016 命令与子命令应用笔记 Rev.B | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、App-Note、Commands、Subcommands、RevB |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice_App-Note-Migration-RevD.pdf](./Power/GD30BM2016/GD30BM2016_GigaDevice_App-Note-Migration-RevD.pdf) | BMS/AFE/充放电管理 · GD30BM2016 移植注意事项应用笔记 Rev.D | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、App-Note、Migration、移植事项、RevD |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice_App-Note-Register-Maps-RevC.pdf](./Power/GD30BM2016/GD30BM2016_GigaDevice_App-Note-Register-Maps-RevC.pdf) | BMS/AFE/充放电管理 · GD30BM2016 寄存器映射应用笔记 Rev.C | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、App-Note、Register-Maps、RevC |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice_Doc-Manifest.xlsx](./Power/GD30BM2016/GD30BM2016_GigaDevice_Doc-Manifest.xlsx) | BMS/AFE/充放电管理 · GD30BM2016 客户资料包文件说明清单 | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、Manifest、文件说明 |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice_EVB-User-Guide-RevA.pdf](./Power/GD30BM2016/GD30BM2016_GigaDevice_EVB-User-Guide-RevA.pdf) | BMS/AFE/充放电管理 · GD30BM2016 评估板 EVB 用户指南 Rev.A | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、User-Manual、EVB、RevA |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice_EVB-User-Guide-RevB-Sch-PCB.pdf](./Power/GD30BM2016/GD30BM2016_GigaDevice_EVB-User-Guide-RevB-Sch-PCB.pdf) | BMS/AFE/充放电管理 · GD30BM2016 评估板 EVB Rev.B 用户指南（含参考原理图与 PCB） | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、User-Manual、EVB、Ref-SCH、PCB、RevB |
| Power | GD30BM2016 | GigaDevice | [GD30BM2016_GigaDevice_Software-User-Guide-RevC.pdf](./Power/GD30BM2016/GD30BM2016_GigaDevice_Software-User-Guide-RevC.pdf) | BMS/AFE/充放电管理 · GD30BM2016 软件用户指南 Rev.C | GD30BM2016、GD30BM2016CTTY-I02、GDE30BM2016、LQFP-48、BMS、AFE、兆易创新、local、User-Manual、Software、RevC |
| Power | JW5026 | JoulWatt | [JW5026_JoulWatt.pdf](./Power/JW5026_JoulWatt.pdf) | 电源管理 (DC-DC/LDO/PMIC) | JW5026、SOT-23-6、LCSC:C185109 |
| Power | LGS5145 | Legend-Si | [LGS5145_Legend-Si.pdf](./Power/LGS5145_Legend-Si.pdf) | 电源管理 (DC-DC/LDO/PMIC) | LGS5145、SOT-23-6、LCSC:C5123971 |
| Power | LM5122MHX/NOPB | TI | [LM5122MHX-NOPB_TI.pdf](./Power/LM5122MHX-NOPB_TI.pdf) | 电源管理 (DC-DC/LDO/PMIC) | LM5122MHX/NOPB、HTSSOP-20、LCSC:C77241 |
| Power | LM5164DDAR | TI | [LM5164DDAR_TI.pdf](./Power/LM5164DDAR_TI.pdf) | 电源管理 (DC-DC/LDO/PMIC) | LM5164DDAR、ESOP-8、LCSC:C477928 |
| Power | ME6211C33M5G-N | Microne | [ME6211C33M5G-N_Microne.pdf](./Power/ME6211C33M5G-N_Microne.pdf) | 电源管理 (DC-DC/LDO/PMIC) · Microne ME6211 series LDO datasheet | ME6211C33M5G-N、SOT-23-5、LCSC:C82942 |
| Power | MK9019GAD | Meraki | [MK9019GAD_Meraki.pdf](./Power/MK9019GAD_Meraki.pdf) | BMS/AFE/充放电管理 | MK9019GAD、ESOP-8、LCSC:C5213432 |
| Power | MP2459 | MPS | [MP2459_MPS.pdf](./Power/MP2459_MPS.pdf) | 电源/DC-DC · 0.5A 55V 480kHz 降压开关稳压器（TSOT23-6，覆盖 MP2459GJ / MP2459GJ-Z），Datasheet Rev.1.1（15 页） | MP2459、MP2459GJ、MP2459GJ-Z、TSOT23-6、DC-DC、Buck、55V、0.5A、local、Rev1.1 |
| Power | MP2665AGQB-0000-P | MPS | [MP2665AGQB-0000-P_MPS.pdf](./Power/MP2665AGQB-0000-P_MPS.pdf) | BMS/AFE/充放电管理 · MPS MP2665A battery charger datasheet | MP2665AGQB-0000-P、QFN-12、LCSC:C5776038 |
| Power | MP2797 | MPS | [MP2797_MPS.pdf](./Power/MP2797_MPS.pdf) | BMS/AFE · 7~16 节高精度电池监控与保护 IC（含库仑计数，I2C/SPI，TQFP-48 7x7mm，覆盖 MP2797DFP-xxxx），中文数据手册 Rev.1.0（124 页） | MP2797、MP2797DFP、MP2797DFP-0000、MP2797DFP-0001、MP2797DFP-0002、TQFP-48、BMS、AFE、7-16S、I2C、SPI、local、Rev1.0 |
| Power | MP4201 | MPS | [MP4201_MPS.pdf](./Power/MP4201_MPS.pdf) | 电源/充放电管理 · 100V 同步双向升降压充放电控制器（I2C/PMBus，支持 GaN 驱动，QFN-32 5×6mm，覆盖 MP4201GQJ-0000 / xxxx-Z），Preliminary Datasheet Rev.0.6（46 页） | MP4201、MP4201GQJ-0000、MP4201GQJ、QFN-32、QFN32-5x6、Buck-Boost、100V、I2C、PMBus、Charger、GaN-Driver、local、Rev0.6 |
| Power | MP4582 | MPS | [MP4582_MPS.pdf](./Power/MP4582_MPS.pdf) | 电源/DC-DC · 100V 2A 8μA 静态电流同步降压 DC/DC 转换器（QFN-19 3×5mm，覆盖 MP4582GQVE / MP4582GQVE-Z），Datasheet Rev.1.0（20 页） | MP4582、MP4582GQVE、MP4582GQVE-Z、C44282285、QFN-19、100V、2A、Buck、DC-DC、szlcsc、Rev1.0 |
| Power | MPM4710GPA-P | MPS | [MPM4710GPA-P_MPS.pdf](./Power/MPM4710GPA-P_MPS.pdf) | 电源管理 (DC-DC/LDO/PMIC) | MPM4710GPA-P、ECLGA-14、local |
| Power | MX74700T | Maxinmicro | [MX74700T_Maxinmicro.pdf](./Power/MX74700T_Maxinmicro.pdf) | 电源管理 (DC-DC/LDO/PMIC) | MX74700T、SOT-23-6、local |
| Power | SC88040 | Southchip | [SC88040_Southchip.pdf](./Power/SC8808/SC88040_Southchip.pdf) | 电源/充放电管理 · 40V 同步双向升降压充放电控制器（SC8808 同系列，I2C + MPPT，QFN 5x6-36，SC88040QDGR），Preliminary Datasheet v0.1.0（57 页） | SC88040、SC88040QDGR、SC8808、QFN-36、QFN5x6-36、Buck-Boost、Charger、40V、I2C、MPPT、南芯、local、Datasheet、v0.1.0 |
| Power | SC8808 | Southchip | [SC8808_Southchip.pdf](./Power/SC8808/SC8808_Southchip.pdf) | 电源/充放电管理 · 80V 同步双向升降压充放电控制器（I2C + MPPT，QFN 5x6-36，SC8808QDGR），Preliminary Datasheet v0.2.0（59 页） | SC8808、SC8808QDGR、QFN-36、QFN5x6-36、Buck-Boost、Charger、80V、I2C、MPPT、南芯、local、Datasheet、v0.2.0 |
| Power | SC8808 | Southchip | [SC8808_Southchip_App-Note-v0.0.4.pdf](./Power/SC8808/SC8808_Southchip_App-Note-v0.0.4.pdf) | 电源/充放电管理 · SC8808 通用应用笔记 v0.0.4（10 页） | SC8808、QFN-36、Buck-Boost、南芯、local、App-Note、v0.0.4 |
| Power | SC8808 | Southchip | [SC8808_Southchip_Doc-Manifest.xlsx](./Power/SC8808/SC8808_Southchip_Doc-Manifest.xlsx) | 电源/充放电管理 · SC8808 客户资料包封面与版本说明清单 | SC8808、Manifest、南芯、local |
| Power | SC8808 | Southchip | [SC8808_Southchip_EVM-C198-PDFN5x6-BOM.xlsx](./Power/SC8808/SC8808_Southchip_EVM-C198-PDFN5x6-BOM.xlsx) | 电源/充放电管理 · SC8808 EVM C198（PDFN5x6 MOS 版）物料清单 BOM | SC8808、EVM、C198、PDFN5x6、BOM、南芯、local |
| Power | SC8808 | Southchip | [SC8808_Southchip_EVM-C198-PDFN5x6-Ref-SCH.pdf](./Power/SC8808/SC8808_Southchip_EVM-C198-PDFN5x6-Ref-SCH.pdf) | 电源/充放电管理 · SC8808 EVM C198（PDFN5x6 MOS 版）参考原理图 | SC8808、EVM、C198、PDFN5x6、Ref-SCH、南芯、local |
| Power | SC8808 | Southchip | [SC8808_Southchip_EVM-C198.1-TOLL-BOM.xlsx](./Power/SC8808/SC8808_Southchip_EVM-C198.1-TOLL-BOM.xlsx) | 电源/充放电管理 · SC8808 EVM C198.1（TOLL MOS 版）物料清单 BOM | SC8808、EVM、C198.1、TOLL、BOM、南芯、local |
| Power | SC8808 | Southchip | [SC8808_Southchip_EVM-C198.1-TOLL-Ref-SCH.pdf](./Power/SC8808/SC8808_Southchip_EVM-C198.1-TOLL-Ref-SCH.pdf) | 电源/充放电管理 · SC8808 EVM C198.1（TOLL MOS 版）参考原理图 | SC8808、EVM、C198.1、TOLL、Ref-SCH、南芯、local |
| Power | SC8808 | Southchip | [SC8808_Southchip_EVM-User-Guide-v0.0.3.pdf](./Power/SC8808/SC8808_Southchip_EVM-User-Guide-v0.0.3.pdf) | 电源/充放电管理 · SC8808 EVM C198 评估板中文使用指南 v0.0.3（21 页） | SC8808、QFN-36、EVM、C198、User-Manual、南芯、local、v0.0.3 |
| Power | SC8808 | Southchip | [SC8808_Southchip_I2C-Guide-v0.1.pdf](./Power/SC8808/SC8808_Southchip_I2C-Guide-v0.1.pdf) | 电源/充放电管理 · SC8808 I2C 调试工具（CH341）简易使用教程 V0.1（5 页） | SC8808、I2C、CH341、User-Manual、南芯、local、v0.1 |
| Power | SC8808 | Southchip | [SC8808_Southchip_Promotion-Slides-v1.1.5.pdf](./Power/SC8808/SC8808_Southchip_Promotion-Slides-v1.1.5.pdf) | 电源/充放电管理 · SC8808 产品宣讲与方案介绍 V1.1.5（30 页） | SC8808、QFN-36、Buck-Boost、Promotion-Slides、南芯、local、v1.1.5 |
| Power | SC8808 | Southchip | [SC8808_Southchip_Register-Map-v0.2.2.xlsx](./Power/SC8808/SC8808_Southchip_Register-Map-v0.2.2.xlsx) | 电源/充放电管理 · SC8808 寄存器映射表 V0.2.2 | SC8808、Register-Map、I2C、南芯、local、v0.2.2 |
| Power | SCT2400TVBR | SCT | [SCT2400TVBR_SCT.pdf](./Power/SCT2400TVBR_SCT.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SCT2400TVBR、TSOT-23-6_L2.9-W1.6-P0.95-LS2.8-BR、local |
| Power | SGM2036S-ADJXN5G/TR | SGMICRO | [SGM2036S-ADJXN5G-TR_SGMICRO.pdf](./Power/SGM2036S-ADJXN5G-TR_SGMICRO.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SGM2036S-ADJXN5G/TR、SOT-23-5、local |
| Power | SGM2047A-3.3XN5G/TR | SGMICRO | [SGM2047A-3.3XN5G-TR_SGMICRO.pdf](./Power/SGM2047A-3.3XN5G-TR_SGMICRO.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SGM2047A-3.3XN5G/TR、SOT-23-5、LCSC:C5152644 |
| Power | SGM6061XTD10G/TR | SGMICRO | [SGM6061XTD10G-TR_SGMICRO.pdf](./Power/SGM6061XTD10G-TR_SGMICRO.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SGM6061XTD10G/TR、TDFN-10、LCSC:C5153655 |
| Power | SGM61163XTRI14G/TR | SGMICRO | [SGM61163XTRI14G-TR_SGMICRO.pdf](./Power/SGM61163XTRI14G-TR_SGMICRO.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SGM61163XTRI14G/TR、VQFN-14、local |
| Power | SGM61235 | SGMICRO | [SGM61235_SGMICRO.pdf](./Power/SGM61235_SGMICRO.pdf) | 电源管理 (DC-DC/LDO/PMIC) · Covers SGM61235, SGM61235BXTN6G/TR | SGM61235、SGM61235BXTN6G/TR、TSOT-23-6、LCSC:C7496900 |
| Power | SGM61720 | SGMICRO | [SGM61720_SGMICRO.pdf](./Power/SGM61720_SGMICRO.pdf) | 电源管理 (DC-DC/LDO/PMIC) · Covers SGM61720, SGM61720YPS8G/TR | SGM61720、SGM61720YPS8G/TR、SOIC-8、local |
| Power | SP1117V33TC | Siliup | [SP1117V33TC_Siliup.pdf](./Power/SP1117V33TC_Siliup.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SP1117V33TC、SOT-223、local |
| Power | SQ27000SXC | Silergy | [SQ27000SXC_Silergy.pdf](./Power/SQ27000SXC_Silergy.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SQ27000SXC、DFN-8、LCSC:C7427221 |
| Power | SY6280AAC | Silergy | [SY6280AAC_Silergy.pdf](./Power/SY6280AAC_Silergy.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SY6280AAC、SOT-23-5、LCSC:C55136 |
| Power | SY8089A1AAC | Silergy | [SY8089A1AAC_Silergy.pdf](./Power/SY8089A1AAC_Silergy.pdf) | 电源管理 (DC-DC/LDO/PMIC) | SY8089A1AAC、TSOT-23-5_L2.9-W1.6-P0.95-LS2.8-BR、LCSC:C479074 |
| Power | SY8511B | Silergy | [SY8511B_Silergy.pdf](./Power/SY8511B_Silergy.pdf) | 电源管理 (DC-DC/LDO/PMIC) · Covers SY8511B, SY8511BADC | SY8511B、SY8511BADC、SOT-23-6、TSOT-23-6_L2.9-W1.6-P0.95-LS2.8-BR、LCSC:C4944084 |
| Power | TPL903233-DF1R | 3PEAK | [TPL903233-DF1R_3PEAK.pdf](./Power/TPL903233-DF1R_3PEAK.pdf) | 电源管理 (DC-DC/LDO/PMIC) | TPL903233-DF1R、X2SON、LCSC:C39366537 |
| Power | TPS16630RGER | TI | [TPS16630RGER_TI.pdf](./Power/TPS16630RGER_TI.pdf) | 电源管理 (DC-DC/LDO/PMIC) | TPS16630RGER、VFQFPN-24、LCSC:C1850279 |
| Power | TPS7A2033PDQNR | TI | [TPS7A2033PDQNR_TI.pdf](./Power/TPS7A2033PDQNR_TI.pdf) | 电源管理 (DC-DC/LDO/PMIC) | TPS7A2033PDQNR、X2SON-4、local |
| Power | XC6503D331MR-G | Torex | [XC6503D331MR-G_Torex.pdf](./Power/XC6503D331MR-G_Torex.pdf) | 电源管理 (DC-DC/LDO/PMIC) · Torex XC6503 series 500mA LDO datasheet | XC6503D331MR-G、SOT-23-5、LCSC:C2891277 |
| Power | YX59012 | Belling | [YX59012_Belling.pdf](./Power/YX59012_Belling.pdf) | 电源管理 (DC-DC/LDO/PMIC) | YX59012、SOT-23-6、local |
| Motor_Driver | DRV8311PQRRWRQ1 | TI | [DRV8311PQRRWRQ1_TI.pdf](./Motor_Driver/DRV8311PQRRWRQ1_TI.pdf) | 电机驱动/栅极驱动 | DRV8311PQRRWRQ1、QFN-24、local |
| Motor_Driver | DRV8316RRGFR | TI | [DRV8316RRGFR_TI.pdf](./Motor_Driver/DRV8316RRGFR_TI.pdf) | 电机驱动/栅极驱动 | DRV8316RRGFR、VQFN-40、local |
| Motor_Driver | DRV8328BRUYR | TI | [DRV8328BRUYR_TI.pdf](./Motor_Driver/DRV8328BRUYR_TI.pdf) | 电机驱动/栅极驱动 | DRV8328BRUYR、QFN-28、LCSC:C5218864 |
| Motor_Driver | MX27517 | Maxinmicro | [MX27517_Maxinmicro.pdf](./Motor_Driver/MX27517_Maxinmicro.pdf) | 电机驱动/栅极驱动 | MX27517、SOT-23-6、local |
| Motor_Driver | ZH639D0NU | Semiment | [ZH639D0NU_Semiment.pdf](./Motor_Driver/ZH639D0NU_Semiment.pdf) | 电机驱动/栅极驱动 | ZH639D0NU、QFN-24、local |
| Sensor | AK09919C | AKM | [AK09919C_AKM.pdf](./Sensor/AK09919C_AKM.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) | AK09919C、WLCSP-4、local |
| Sensor | BMM350 | Bosch | [BMM350_Bosch.pdf](./Sensor/BMM350_Bosch.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) | BMM350、WLCSP-9、LCSC:C17225907 |
| Sensor | HAL4903SO | Hallwee | [HAL4903SO_Hallwee.pdf](./Sensor/HAL4903SO_Hallwee.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) | HAL4903SO、SOT-23-3、local |
| Sensor | ICM-42688-P | TDK-InvenSense | [ICM-42688-P_TDK-InvenSense.pdf](./Sensor/ICM-42688-P_TDK-InvenSense.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) | ICM-42688-P、QFN_DHCXTR_STM-M、LCSC:C1850418 |
| Sensor | LSM6DSV16X | ST | [LSM6DSV16X_ST.pdf](./Sensor/LSM6DSV16X_ST.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) · Covers LSM6DSV16X, LSM6DSV16XTR | LSM6DSV16X、LSM6DSV16XTR、LGA-14、QFN_DHCXTR_STM-M、local |
| Sensor | MLS3042-B27-DF08 | Matrixopto | [MLS3042-B27-DF08_Matrixopto.pdf](./Sensor/MLS3042-B27-DF08_Matrixopto.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) | MLS3042-B27-DF08、DFN-5、local |
| Sensor | NCP03XH103F05RL | Murata | [NCP03XH103F05RL_Murata.pdf](./Sensor/NCP03XH103F05RL_Murata.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) · Murata NCP series SMD NTC thermistor datasheet | NCP03XH103F05RL、0201、LCSC:C98098 |
| Sensor | TMR4101 | MDT | [TMR4101_MDT_App-Note-AN-040001.pdf](./Sensor/TMR4101_MDT_App-Note-AN-040001.pdf) | 传感器 · 多维科技 TMR4101 磁栅传感器芯片应用手册 AN-040001 V1.0（17 页，含 DFN4L 1.32×0.66×0.3mm 引脚定义、PCB 封装与外观尺寸、MLT1080 配套磁栅及推荐电路） | TMR4101、MLT1080、DFN-4、DFN4L、TMR、磁栅传感器、SIN-COS、多维科技、MDT、App-Note、AN-040001、local、V1.0 |
| Sensor | VEML6030 | Vishay | [VEML6030_Vishay.pdf](./Sensor/VEML6030_Vishay.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) | VEML6030、SENSORS-SMD_VEML6030、LCSC:C132182 |
| Sensor | VL53L9CXV0VE/1 | ST | [VL53L9CXV0VE-1_ST.pdf](./Sensor/VL53L9CXV0VE-1_ST.pdf) | 传感器 (IMU/编码器/电流/温湿度/相机等) | VL53L9CXV0VE/1、TOF、LCSC:C52174842 |
| Interface_Comm | AP6256 | AMPAK | [AP6256_AMPAK.pdf](./Interface_Comm/AP6256_AMPAK.pdf) | 通信/接口/隔离/无线 | AP6256、QFN-44、LCSC:C5248079 |
| Interface_Comm | CA-IF4820HD | Chipanalog | [CA-IF4820HD_Chipanalog.pdf](./Interface_Comm/CA-IF4820HD_Chipanalog.pdf) | 通信/接口/隔离/无线 | CA-IF4820HD、DFN-8、LCSC:C6055596 |
| Interface_Comm | CH482D | WCH | [CH482D_WCH.pdf](./Interface_Comm/CH482D_WCH.pdf) | 通信/接口/隔离/无线 | CH482D、VFQFN-20、LCSC:C2913009 |
| Interface_Comm | FCS960KAAMD | Quectel | [FCS960KAAMD_Quectel.pdf](./Interface_Comm/FCS960KAAMD_Quectel.pdf) | 通信/接口/隔离/无线 | FCS960KAAMD、SMD,12X12MM、local |
| Interface_Comm | HUSB253 | Hynetek | [HUSB253_Hynetek.pdf](./Interface_Comm/HUSB253_Hynetek.pdf) | 通信/接口/隔离/无线 · USB Type-C PD 3.1 DRP 控制器（支持 48V EPR，QFN4x4-24），Preliminary Datasheet Rev.0.1（9 页含引脚/典型电路/封装图） | HUSB253、QFN4x4-24、QFN-4X4-24、USB-PD、PD3.1、48V-EPR、DRP、Type-C、慧能泰、local、Rev0.1 |
| Interface_Comm | HUSB253 | Hynetek | [HUSB253_Hynetek_Product-Brief.pdf](./Interface_Comm/HUSB253_Hynetek_Product-Brief.pdf) | 通信/接口/隔离/无线 · HUSB253 官方 1 页产品简介（完整数据手册见 HUSB253_Hynetek.pdf） | HUSB253、QFN-4X4-24、USB-PD、48V-EPR、Product-Brief、official |
| Interface_Comm | HUSB311BLA | Hynetek | [HUSB311BLA_Hynetek.pdf](./Interface_Comm/HUSB311BLA_Hynetek.pdf) | 通信/接口/隔离/无线 | HUSB311BLA、QFN-14、local |
| Interface_Comm | LSF0102DQER | TI | [LSF0102DQER_TI.pdf](./Interface_Comm/LSF0102DQER_TI.pdf) | 通信/接口/隔离/无线 | LSF0102DQER、X2SON-8、LCSC:C2652940 |
| Interface_Comm | LTV-357T-C | Lite-On | [LTV-357T-C_Lite-On.pdf](./Interface_Comm/LTV-357T-C_Lite-On.pdf) | 通信/接口/隔离/无线 · Lite-On LTV-357T optocoupler datasheet | LTV-357T-C、SO-4C、LCSC:C119091 |
| Interface_Comm | PCA9539 | NXP | [PCA9539_NXP.pdf](./Interface_Comm/PCA9539_NXP.pdf) | 通信/接口/隔离/无线 · NXP 原厂 PCA9539 / PCA9539PW / PCA9539R 16-bit I2C GPIO 扩展器数据手册 Rev.9（39 页） | PCA9539、PCA9539PW、PCA9539R、I2C、GPIO-Expander、TSSOP-24、NXP、恩智浦、local、Rev9 |
| Interface_Comm | PCA9539PW | TI | [PCA9539PW_TI.pdf](./Interface_Comm/PCA9539PW_TI.pdf) | 通信/接口/隔离/无线 · TI 官方 PCA9539 数据手册（与 NXP PCA9539PW 引脚兼容；NXP 原厂版见 PCA9539_NXP.pdf） | PCA9539、PCA9539PW、I2C、GPIO-Expander、TI、compatible |
| Interface_Comm | SIT1044TK/3 | SIT | [SIT1044TK-3_SIT.pdf](./Interface_Comm/SIT1044TK-3_SIT.pdf) | 通信/接口/隔离/无线 | SIT1044TK/3、DFN-3X3、LCSC:C2972660 |
| Interface_Comm | TP75176E-FR | 3PEAK | [TP75176E-FR_3PEAK.pdf](./Interface_Comm/TP75176E-FR_3PEAK.pdf) | 通信/接口/隔离/无线 · 3PEAK official TP75176E RS-485 transceiver datasheet | TP75176E-FR、DFN-8、LCSC:C94207 |
| Interface_Comm | TPI3USB4000AZMEX | TechPublic | [TPI3USB4000AZMEX_TechPublic.pdf](./Interface_Comm/TPI3USB4000AZMEX_TechPublic.pdf) | 通信/接口/隔离/无线 | TPI3USB4000AZMEX、XQFN-10、LCSC:C47117618 |
| Interface_Comm | TPT75176H | 3PEAK | [TPT75176H_3PEAK.pdf](./Interface_Comm/TPT75176H_3PEAK.pdf) | 通信/接口/隔离/无线 · Covers TPT75176HL1-DF6R, TPT75176HLI-DF6R | TPT75176HL1-DF6R、TPT75176HLI-DF6R、DFN-8、local |
| Interface_Comm | TUSB211RWBR | TI | [TUSB211RWBR_TI.pdf](./Interface_Comm/TUSB211RWBR_TI.pdf) | 通信/接口/隔离/无线 | TUSB211RWBR、X2QFN-12、LCSC:C702370 |
| Interface_Comm | TUSB501DRFR | TI | [TUSB501DRFR_TI.pdf](./Interface_Comm/TUSB501DRFR_TI.pdf) | 通信/接口/隔离/无线 | TUSB501DRFR、WFDFN-8、LCSC:C702379 |
| Interface_Comm | YT8531C | Motorcomm | [YT8531C_Motorcomm.pdf](./Interface_Comm/YT8531C_Motorcomm.pdf) | 通信/接口/隔离/无线 · Covers YT8531C, YT8531C-CA | YT8531C、YT8531C-CA、QFN-40、LCSC:C22472312 |
| Analog_Logic | 74HC14D,653 | Nexperia | [74HC14D-653_Nexperia.pdf](./Analog_Logic/74HC14D-653_Nexperia.pdf) | 模拟/运放/比较器/ADC/逻辑 | 74HC14D,653、SOIC-14、local |
| Analog_Logic | AW88166FCR | Awinic | [AW88166FCR_Awinic.pdf](./Analog_Logic/AW88166FCR_Awinic.pdf) | LED/指示灯/显示/声学 | AW88166FCR、AW88166、local |
| Analog_Logic | SN74LVC2T45DCUR | TI | [SN74LVC2T45DCUR_TI.pdf](./Analog_Logic/SN74LVC2T45DCUR_TI.pdf) | 模拟/运放/比较器/ADC/逻辑 | SN74LVC2T45DCUR、VSSOP-8、LCSC:C15741 |
| Analog_Logic | TLV906x | TI | [TLV906x_TI.pdf](./Analog_Logic/TLV906x_TI.pdf) | 模拟/运放/比较器/ADC/逻辑 · Covers TLV9062IDSGR, TLV9064IPWR, TLV9064IRUCR | TLV9062IDSGR、TLV9064IPWR、TLV9064IRUCR、QFN-14、WSON-8、local |
| Analog_Logic | TPA6582-DF4R | 3PEAK | [TPA6582-DF4R_3PEAK.pdf](./Analog_Logic/TPA6582-DF4R_3PEAK.pdf) | LED/指示灯/显示/声学 | TPA6582-DF4R、WSON-8、LCSC:C38347102 |
| Memory_Clock | GD25Q32E | GigaDevice | [GD25Q32E_GigaDevice.pdf](./Memory_Clock/GD25Q32E_GigaDevice.pdf) | 存储/时钟/晶振 · Covers GD25Q32EEIGR, GD25Q32EEJGR | GD25Q32EEIGR、GD25Q32EEJGR、USON-8、LCSC:C2973794 |
| Memory_Clock | HYM8563S | HAOYU | [HYM8563S_HAOYU.pdf](./Memory_Clock/HYM8563S_HAOYU.pdf) | 存储/时钟/晶振 · Haoyu HYM8563 I2C RTC datasheet | HYM8563S、MSOP-8、LCSC:C155754 |
| Memory_Clock | M24C64-DFCT6TP/K | ST | [M24C64-DFCT6TP-K_ST.pdf](./Memory_Clock/M24C64-DFCT6TP-K_ST.pdf) | 存储/时钟/晶振 | M24C64-DFCT6TP/K、WLCSP-8、LCSC:C2971450 |
| Memory_Clock | OT2EL4C4JI-111OLP-16M | YXC | [OT2EL4C4JI-111OLP-16M_YXC.pdf](./Memory_Clock/OT2EL4C4JI-111OLP-16M_YXC.pdf) | 存储/时钟/晶振 | OT2EL4C4JI-111OLP-16M、OSC-SMD_4P-L3.2-W2.5-BL、LCSC:C5189452 |
| Memory_Clock | OT3EL89CJI-111YLC-12M | YXC | [OT3EL89CJI-111YLC-12M_YXC.pdf](./Memory_Clock/OT3EL89CJI-111YLC-12M_YXC.pdf) | 存储/时钟/晶振 | OT3EL89CJI-111YLC-12M、OSC-SMD_4P-L2.5-W2.0-BL、LCSC:C7425459 |
| Memory_Clock | SX1M32.768KM10F30TNN | SCTF | [SX1M32.768KM10F30TNN_SCTF.pdf](./Memory_Clock/SX1M32.768KM10F30TNN_SCTF.pdf) | 存储/时钟/晶振 | SX1M32.768KM10F30TNN、OSC-SMD_4P-L2.0-W1.6-BL、LCSC:C2901615 |
| Memory_Clock | SX3B37.400F1610F30 | SCTF | [SX3B37.400F1610F30_SCTF.pdf](./Memory_Clock/SX3B37.400F1610F30_SCTF.pdf) | 存储/时钟/晶振 | SX3B37.400F1610F30、CRYSTAL-SMD_4P-L3.2-W2.5-BL、LCSC:C2901710 |
| Memory_Clock | X322520MSB4SI | YXC | [X322520MSB4SI_YXC.pdf](./Memory_Clock/X322520MSB4SI_YXC.pdf) | 存储/时钟/晶振 | X322520MSB4SI、CRYSTAL-SMD_4P-L3.2-W2.5-BL-2、LCSC:C9004 |
| Memory_Clock | X322525MOB4SI | YXC | [X322525MOB4SI_YXC.pdf](./Memory_Clock/X322525MOB4SI_YXC.pdf) | 存储/时钟/晶振 | X322525MOB4SI、CRYSTAL-SMD_4P-L3.2-W2.5-BL、LCSC:C9006 |
| Memory_Clock | XKXGI-SUA-32.768K | YXC | [XKXGI-SUA-32.768K_YXC.pdf](./Memory_Clock/XKXGI-SUA-32.768K_YXC.pdf) | 存储/时钟/晶振 | XKXGI-SUA-32.768K、CRYSTAL-SMD_L3.2-W1.5-1、LCSC:C5213671 |
| Memory_Clock | XL2EL89CSI-111YLC-25M | YXC | [XL2EL89CSI-111YLC-25M_YXC.pdf](./Memory_Clock/XL2EL89CSI-111YLC-25M_YXC.pdf) | 存储/时钟/晶振 | XL2EL89CSI-111YLC-25M、CRYSTAL-SMD_4P-L3.2-W2.5-BL、LCSC:C5280577 |
| Memory_Clock | XL2EL89CSI-KPIYLC-8M | YXC | [XL2EL89CSI-KPIYLC-8M_YXC.pdf](./Memory_Clock/XL2EL89CSI-KPIYLC-8M_YXC.pdf) | 存储/时钟/晶振 | XL2EL89CSI-KPIYLC-8M、CRYSTAL-SMD_4P-L3.2-W2.5-BL、LCSC:C42400161 |
| Memory_Clock | XL2SI-111-20M | YXC | [XL2SI-111-20M_YXC.pdf](./Memory_Clock/XL2SI-111-20M_YXC.pdf) | 存储/时钟/晶振 | XL2SI-111-20M、CRYSTAL-SMD_4P-L3.2-W2.5-BL-2、LCSC:C20617584 |
| Memory_Clock | XL7LI-111-20M | YXC | [XL7LI-111-20M_YXC.pdf](./Memory_Clock/XL7LI-111-20M_YXC.pdf) | 存储/时钟 · 扬兴晶振（YXC）SMD2016-4P（2.05×1.65×0.45mm）16~54MHz 贴片无源晶振规格书（YSX211SL，立创对应料号 XL7LI-111-20M，1 页含外形与推荐焊盘） | XL7LI-111-20M、YSX211SL、SMD2016-4P、20MHz、Crystal、晶振、扬兴晶振、YXC、szlcsc |
| Protection_ESD | 0452-Series | Littelfuse | [0452-Series_Littelfuse.pdf](./Protection_ESD/0452-Series_Littelfuse.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) · Covers 0452003.MRL, 0452012.MRL | 0452003.MRL、0452012.MRL、FUSE-SMD_L6.1-W2.6、FUSE-SMD_L6.1-W2.7、local、0452_Series |
| Protection_ESD | 0603L005/60AR | LUTE | [0603L005-60AR_LUTE.pdf](./Protection_ESD/0603L005-60AR_LUTE.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | 0603L005/60AR、0603、local |
| Protection_ESD | 0603L010/40XR | LUTE | [0603L010-40XR_LUTE.pdf](./Protection_ESD/0603L010-40XR_LUTE.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | 0603L010/40XR、0603、local |
| Protection_ESD | 0805L001/60V | YTL | [0805L001-60V_YTL.pdf](./Protection_ESD/0805L001-60V_YTL.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | 0805L001/60V、0805、LCSC:C49318289 |
| Protection_ESD | 1032 F30A/250V | JKSEMI | [1032-F30A-250V_JKSEMI.pdf](./Protection_ESD/1032-F30A-250V_JKSEMI.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) · Covers 1032 F30A/250V, 1032 f30a/250v · JKSEMI 1032 DBF SMD fuse series datasheet | 1032 F30A/250V、1032 f30a/250v、FUSE-SMD_L10.3-W3.2、LCSC:C5220756 |
| Protection_ESD | 1206L016/60NR | LUTE | [1206L016-60NR_LUTE.pdf](./Protection_ESD/1206L016-60NR_LUTE.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | 1206L016/60NR、1206、LCSC:C22435906 |
| Protection_ESD | ESD36VF1 | JSCJ | [ESD36VF1_JSCJ.pdf](./Protection_ESD/ESD36VF1_JSCJ.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | ESD36VF1、DFN-1006、LCSC:C5295651 |
| Protection_ESD | ESD5341N | TechPublic | [ESD5341N_TechPublic.pdf](./Protection_ESD/ESD5341N_TechPublic.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | ESD5341N、0201、DFN-1006、LCSC:C3021106 |
| Protection_ESD | ESDM3551N2T5G | onsemi | [ESDM3551N2T5G_onsemi.pdf](./Protection_ESD/ESDM3551N2T5G_onsemi.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | ESDM3551N2T5G、0201、LCSC:C896241 |
| Protection_ESD | FTR0603-004 | FTR | [FTR0603-004_FTR.pdf](./Protection_ESD/FTR0603-004_FTR.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | FTR0603-004、0603、LCSC:C882998 |
| Protection_ESD | IP4283CZ10-TBA,115 | Nexperia | [IP4283CZ10-TBA-115_Nexperia.pdf](./Protection_ESD/IP4283CZ10-TBA-115_Nexperia.pdf) | MOSFET/晶体管/二极管 · Nexperia IP4283CZ10-TBA ESD protection datasheet | IP4283CZ10-TBA,115、DFN-3810、LCSC:C551513 |
| Protection_ESD | LTC2410-2150TSK | LUTE | [LTC2410-2150TSK_LUTE.pdf](./Protection_ESD/LTC2410-2150TSK_LUTE.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | LTC2410-2150TSK、FUSE-SMD_L6.1-W2.5_SST0500、local |
| Protection_ESD | PESD0402MS05-MS | MSKSEMI | [PESD0402MS05-MS_MSKSEMI.pdf](./Protection_ESD/PESD0402MS05-MS_MSKSEMI.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PESD0402MS05-MS、0402、local |
| Protection_ESD | PESD2USB3UV/TR | TechPublic | [PESD2USB3UV-TR_TechPublic.pdf](./Protection_ESD/PESD2USB3UV-TR_TechPublic.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PESD2USB3UV/TR、SOT-23-3、local |
| Protection_ESD | PESD36VL1BA-ES | ElecSuper | [PESD36VL1BA-ES_ElecSuper.pdf](./Protection_ESD/PESD36VL1BA-ES_ElecSuper.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PESD36VL1BA-ES、SOD-323、LCSC:C5180224 |
| Protection_ESD | PESD36VL1BA | FUXINSEMI | [PESD36VL1BA_FUXINSEMI.pdf](./Protection_ESD/PESD36VL1BA_FUXINSEMI.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PESD36VL1BA、SOD-323、local |
| Protection_ESD | PESD36VS1UL | TechPublic | [PESD36VS1UL_TechPublic.pdf](./Protection_ESD/PESD36VS1UL_TechPublic.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PESD36VS1UL、DFN-1006、LCSC:C19829481 |
| Protection_ESD | PESD5V0S1BB | KUU | [PESD5V0S1BB_KUU.pdf](./Protection_ESD/PESD5V0S1BB_KUU.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PESD5V0S1BB、SOD-523、LCSC:C2934890 |
| Protection_ESD | PTVS30VZ1UPAZ | Nexperia | [PTVS30VZ1UPAZ_Nexperia.pdf](./Protection_ESD/PTVS30VZ1UPAZ_Nexperia.pdf) | MOSFET/晶体管/二极管 · Nexperia PTVS30VZ1UPA TVS datasheet | PTVS30VZ1UPAZ、DFN-2020、LCSC:C22421832 |
| Protection_ESD | PTVSHC2EN4V8UF | Prisemi | [PTVSHC2EN4V8UF_Prisemi.pdf](./Protection_ESD/PTVSHC2EN4V8UF_Prisemi.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PTVSHC2EN4V8UF、DFN-1610、local |
| Protection_ESD | PTVSHC2EN7VU | Prisemi | [PTVSHC2EN7VU_Prisemi.pdf](./Protection_ESD/PTVSHC2EN7VU_Prisemi.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | PTVSHC2EN7VU、DFN-2、local |
| Protection_ESD | RCLAMP0524P-N | BORN | [RCLAMP0524P-N_BORN.pdf](./Protection_ESD/RCLAMP0524P-N_BORN.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | RCLAMP0524P-N、DFN-10、local |
| Protection_ESD | SMAJ30CA | RUILON | [SMAJ30CA_RUILON.pdf](./Protection_ESD/SMAJ30CA_RUILON.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMAJ30CA、SMA DO-214AC、LCSC:C10755 |
| Protection_ESD | SMAJ33CA | RO | [SMAJ33CA_RO.pdf](./Protection_ESD/SMAJ33CA_RO.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMAJ33CA、SMA_L4.3-W2.6-LS5.1-BI、local |
| Protection_ESD | SMAJ5.0A | Littelfuse | [SMAJ5.0A_Littelfuse.pdf](./Protection_ESD/SMAJ5.0A_Littelfuse.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMAJ5.0A、SMA_L4.3-W2.6-LS5.2-RD、LCSC:C83329 |
| Protection_ESD | SMBJ48CA | Littelfuse | [SMBJ48CA_Littelfuse.pdf](./Protection_ESD/SMBJ48CA_Littelfuse.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMBJ48CA、SMB_L4.6-W3.6-LS5.3-BI、LCSC:C151264 |
| Protection_ESD | SMBJ54A | RO | [SMBJ54A_RO.pdf](./Protection_ESD/SMBJ54A_RO.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMBJ54A、SMB_L4.6-W3.6-LS5.3-RD、LCSC:C49066951 |
| Protection_ESD | SMCJ43A | MDD | [SMCJ43A_MDD.pdf](./Protection_ESD/SMCJ43A_MDD.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMCJ43A、SMC_L6.9-W5.9-LS7.9-RD、local |
| Protection_ESD | SMCJ48CA | RO | [SMCJ48CA_RO.pdf](./Protection_ESD/SMCJ48CA_RO.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMCJ48CA、SMC_L6.9-W5.9-LS7.9-BI、LCSC:C41411765 |
| Protection_ESD | SMCJ54CA | Jingdao | [SMCJ54CA_Jingdao.pdf](./Protection_ESD/SMCJ54CA_Jingdao.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMCJ54CA、SMC_L6.9-W5.9-LS7.9-BI、LCSC:C438219 |
| Protection_ESD | SMD1206-150-16 | RO | [SMD1206-150-16_RO.pdf](./Protection_ESD/SMD1206-150-16_RO.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMD1206-150-16、1206、LCSC:C46641031 |
| Protection_ESD | SMF200CA | Jingdao | [SMF200CA_Jingdao.pdf](./Protection_ESD/SMF200CA_Jingdao.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMF200CA、DFN-0603、LCSC:C353299 |
| Protection_ESD | SMF40CA | Jingdao | [SMF40CA_Jingdao.pdf](./Protection_ESD/SMF40CA_Jingdao.pdf) | 保护器件 (TVS/ESD/保险丝/压敏) | SMF40CA、SOD-123FL、LCSC:C353283 |
| Protection_ESD | TPESD7538P | TechPublic | [TPESD7538P_TechPublic.pdf](./Protection_ESD/TPESD7538P_TechPublic.pdf) | MOSFET/晶体管/二极管 | TPESD7538P、DFN-3810、LCSC:C970014 |
| Discrete_Passive | 1N4148W-7-F | Diodes | [1N4148W-7-F_Diodes.pdf](./Discrete_Passive/1N4148W-7-F_Diodes.pdf) | MOSFET/晶体管/二极管 | 1N4148W-7-F、SOD-123、LCSC:C83528 |
| Discrete_Passive | 1N4148WS-7-F | Diodes | [1N4148WS-7-F_Diodes.pdf](./Discrete_Passive/1N4148WS-7-F_Diodes.pdf) | MOSFET/晶体管/二极管 | 1N4148WS-7-F、SOD-323、LCSC:C60580 |
| Discrete_Passive | 1N4148WT | RO | [1N4148WT_RO.pdf](./Discrete_Passive/1N4148WT_RO.pdf) | MOSFET/晶体管/二极管 | 1N4148WT、SOD-323、SOD-523、LCSC:C7420320 |
| Discrete_Passive | 2N7002KT1G | onsemi | [2N7002KT1G_onsemi.pdf](./Discrete_Passive/2N7002KT1G_onsemi.pdf) | MOSFET/晶体管/二极管 | 2N7002KT1G、SOT-23-3、LCSC:C116584 |
| Discrete_Passive | AGM1030MBP | AGM | [AGM1030MBP_AGM.pdf](./Discrete_Passive/AGM1030MBP_AGM.pdf) | MOSFET/晶体管/二极管 | AGM1030MBP、PDFN-8、local |
| Discrete_Passive | AO3400A | BORN | [AO3400A_BORN.pdf](./Discrete_Passive/AO3400A_BORN.pdf) | MOSFET/晶体管/二极管 | AO3400A、SOP-8、SOT-23、local |
| Discrete_Passive | AO3401A | AOS | [AO3401A_AOS.pdf](./Discrete_Passive/AO3401A_AOS.pdf) | MOSFET/晶体管/二极管 | AO3401A、SOT-23、LCSC:C15127 |
| Discrete_Passive | AOD2610 | VBsemi | [AOD2610_VBsemi.pdf](./Discrete_Passive/AOD2610_VBsemi.pdf) | MOSFET/晶体管/二极管 | AOD2610、TO-252、LCSC:C724968 |
| Discrete_Passive | B16WS | RO | [B16WS_RO.pdf](./Discrete_Passive/B16WS_RO.pdf) | MOSFET/晶体管/二极管 | B16WS、SOD-323、LCSC:C7420327 |
| Discrete_Passive | B340A | MDD | [B340A_MDD.pdf](./Discrete_Passive/B340A_MDD.pdf) | MOSFET/晶体管/二极管 | B340A、SMA_L4.3-W2.6-LS5.1-RD、LCSC:C64982 |
| Discrete_Passive | B5819W | RO | [B5819W_RO.pdf](./Discrete_Passive/B5819W_RO.pdf) | MOSFET/晶体管/二极管 | B5819W、SOD-123、local |
| Discrete_Passive | BAS316,115 | Nexperia | [BAS316-115_Nexperia.pdf](./Discrete_Passive/BAS316-115_Nexperia.pdf) | MOSFET/晶体管/二极管 | BAS316,115、SOD-323、local |
| Discrete_Passive | BAT54S | JSCJ | [BAT54S_JSCJ.pdf](./Discrete_Passive/BAT54S_JSCJ.pdf) | - | - |
| Discrete_Passive | BSC030N08NS5 | Infineon | [BSC030N08NS5_Infineon.pdf](./Discrete_Passive/BSC030N08NS5_Infineon.pdf) | MOSFET/晶体管/二极管 | BSC030N08NS5、DFN-8、local |
| Discrete_Passive | BZT52C15 | RO | [BZT52C15_RO.pdf](./Discrete_Passive/BZT52C15_RO.pdf) | MOSFET/晶体管/二极管 | BZT52C15、SOD-123、local |
| Discrete_Passive | BZT52C16-7-F | Diodes | [BZT52C16-7-F_Diodes.pdf](./Discrete_Passive/BZT52C16-7-F_Diodes.pdf) | MOSFET/晶体管/二极管 | BZT52C16-7-F、SOD-123、local |
| Discrete_Passive | BZT52C16-E8-08 | Vishay | [BZT52C16-E8-08_Vishay.pdf](./Discrete_Passive/BZT52C16-E8-08_Vishay.pdf) | MOSFET/晶体管/二极管 · Vishay official BZT52 series Zener diode datasheet | BZT52C16-E8-08、SOD-123、official |
| Discrete_Passive | BZT52C3V3S | BORN | [BZT52C3V3S_BORN.pdf](./Discrete_Passive/BZT52C3V3S_BORN.pdf) | MOSFET/晶体管/二极管 | BZT52C3V3S、SOD-323、LCSC:C266576 |
| Discrete_Passive | BZT52C4V7SQ-7-F | Diodes | [BZT52C4V7SQ-7-F_Diodes.pdf](./Discrete_Passive/BZT52C4V7SQ-7-F_Diodes.pdf) | MOSFET/晶体管/二极管 · Diodes BZT52C2V0S-BZT52C39S series datasheet | BZT52C4V7SQ-7-F、SOD-323、LCSC:C507915 |
| Discrete_Passive | BZT52C5V6-7-F | Diodes | [BZT52C5V6-7-F_Diodes.pdf](./Discrete_Passive/BZT52C5V6-7-F_Diodes.pdf) | - | - |
| Discrete_Passive | CJAC70P06 | JSCJ | [CJAC70P06_JSCJ.pdf](./Discrete_Passive/CJAC70P06_JSCJ.pdf) | MOSFET/晶体管/二极管 | CJAC70P06、DFN-8、LCSC:C2898279 |
| Discrete_Passive | DSK110 | RO | [DSK110_RO.pdf](./Discrete_Passive/DSK110_RO.pdf) | MOSFET/晶体管/二极管 | DSK110、SOD-123FL、LCSC:C22466354 |
| Discrete_Passive | ES2DF | JSCJ | [ES2DF_JSCJ.pdf](./Discrete_Passive/ES2DF_JSCJ.pdf) | - | - |
| Discrete_Passive | INN100EBD035DAD | Innoscience | [INN100EBD035DAD_Innoscience.pdf](./Discrete_Passive/INN100EBD035DAD_Innoscience.pdf) | 分立/功率器件 · 100V 增强型 GaN 功率晶体管（RDS(on) max 3.5mΩ，En-FCLGA 5.0×6.0mm，Product Code J52），Datasheet Rev.1.1（17 页，含封装与焊盘图） | INN100EBD035DAD、GaN、HEMT、100V、3.5mOhm、En-FCLGA-8、EN-FCLGA-8_L6.0-W5.0-P1.27-BL-EP、J52、英诺赛科、local、Rev1.1 |
| Discrete_Passive | IRFR3607TRPBF | VBsemi | [IRFR3607TRPBF_VBsemi.pdf](./Discrete_Passive/IRFR3607TRPBF_VBsemi.pdf) | MOSFET/晶体管/二极管 | IRFR3607TRPBF、TO-252、LCSC:C5137441 |
| Discrete_Passive | IRFR5410TRPBF | VBsemi | [IRFR5410TRPBF_VBsemi.pdf](./Discrete_Passive/IRFR5410TRPBF_VBsemi.pdf) | MOSFET/晶体管/二极管 | IRFR5410TRPBF、TO-252、LCSC:C6705282 |
| Discrete_Passive | ISC0702NLSATMA1 | Infineon | [ISC0702NLSATMA1_Infineon.pdf](./Discrete_Passive/ISC0702NLSATMA1_Infineon.pdf) | MOSFET/晶体管/二极管 · Infineon OptiMOS 5 ISC0702NLS datasheet | ISC0702NLSATMA1、PG-TDSON-8-1_V、LCSC:C3278628 |
| Discrete_Passive | LRB520S-30T1G | LRC | [LRB520S-30T1G_LRC.pdf](./Discrete_Passive/LRB520S-30T1G_LRC.pdf) | MOSFET/晶体管/二极管 | LRB520S-30T1G、SOD-523、local |
| Discrete_Passive | MMBT5401 | RO | [MMBT5401_RO.pdf](./Discrete_Passive/MMBT5401_RO.pdf) | MOSFET/晶体管/二极管 | MMBT5401、SOT-23-3、LCSC:C7420356 |
| Discrete_Passive | MMBT5551LT1G | onsemi | [MMBT5551LT1G_onsemi.pdf](./Discrete_Passive/MMBT5551LT1G_onsemi.pdf) | MOSFET/晶体管/二极管 | MMBT5551LT1G、SOT-23-3、LCSC:C41095 |
| Discrete_Passive | MMSZ4685T1G | onsemi | [MMSZ4685T1G_onsemi.pdf](./Discrete_Passive/MMSZ4685T1G_onsemi.pdf) | MOSFET/晶体管/二极管 | MMSZ4685T1G、SOD-123、LCSC:C66886 |
| Discrete_Passive | MSHM60N29D | Bruckewell | [MSHM60N29D_Bruckewell.pdf](./Discrete_Passive/MSHM60N29D_Bruckewell.pdf) | MOSFET/晶体管/二极管 | MSHM60N29D、PDFN-8、LCSC:C42407744 |
| Discrete_Passive | MSK4005 | Shikues | [MSK4005_Shikues.pdf](./Discrete_Passive/MSK4005_Shikues.pdf) | MOSFET/晶体管/二极管 | MSK4005、SOD-523、LCSC:C345957 |
| Discrete_Passive | MSK4010 | Shikues | [MSK4010_Shikues.pdf](./Discrete_Passive/MSK4010_Shikues.pdf) | MOSFET/晶体管/二极管 | MSK4010、SOD-523、LCSC:C345958 |
| Discrete_Passive | NCEP6090AGU | NCEPower | [NCEP6090AGU_NCEPower.pdf](./Discrete_Passive/NCEP6090AGU_NCEPower.pdf) | MOSFET/晶体管/二极管 | NCEP6090AGU、PG-TDSON-8-1_V、local |
| Discrete_Passive | PMEG6030ELPX-JSM | JSMSEMI | [PMEG6030ELPX-JSM_JSMSEMI.pdf](./Discrete_Passive/PMEG6030ELPX-JSM_JSMSEMI.pdf) | MOSFET/晶体管/二极管 | PMEG6030ELPX-JSM、SMAF_L3.5-W2.6-LS4.7-RD、LCSC:C53114036 |
| Discrete_Passive | RB521SM-60FHT2R | ROHM | [RB521SM-60FHT2R_ROHM.pdf](./Discrete_Passive/RB521SM-60FHT2R_ROHM.pdf) | MOSFET/晶体管/二极管 · ROHM RB521SM-60FH Schottky diode datasheet | RB521SM-60FHT2R、SOD-523、LCSC:C510338 |
| Discrete_Passive | S25V06D | HL | [S25V06D_HL.pdf](./Discrete_Passive/S25V06D_HL.pdf) | MOSFET/晶体管/二极管 | S25V06D、PDFN-8、LCSC:C42461020 |
| Discrete_Passive | SMAZ15-13-F | Diodes | [SMAZ15-13-F_Diodes.pdf](./Discrete_Passive/SMAZ15-13-F_Diodes.pdf) | MOSFET/晶体管/二极管 · Diodes SMAZ5V1-SMAZ39 Zener diode series datasheet | SMAZ15-13-F、SMA_L4.3-W2.6-LS5.2-RD、LCSC:C110524 |
| Discrete_Passive | SS210 | RO | [SS210_RO.pdf](./Discrete_Passive/SS210_RO.pdf) | MOSFET/晶体管/二极管 | SS210、SMA_L4.3-W2.6-LS5.0-RD、LCSC:C18199175 |
| Discrete_Passive | SS34 | MDD | [SS34_MDD.pdf](./Discrete_Passive/SS34_MDD.pdf) | MOSFET/晶体管/二极管 | SS34、SMA_L4.3-W2.6-LS5.0-FD、SMC_L6.9-W5.9-LS7.9-RD、LCSC:C8678 |
| Discrete_Passive | SS8050 | RO | [SS8050_RO.pdf](./Discrete_Passive/SS8050_RO.pdf) | MOSFET/晶体管/二极管 | SS8050、SOT-23-3、LCSC:C7420370 |
| Discrete_Passive | SS8550 | RO | [SS8550_RO.pdf](./Discrete_Passive/SS8550_RO.pdf) | MOSFET/晶体管/二极管 | SS8550、LCSC:C7420371 |
| Discrete_Passive | ST56C | MDD | [ST56C_MDD.pdf](./Discrete_Passive/ST56C_MDD.pdf) | MOSFET/晶体管/二极管 | ST56C、SMC_L6.9-W5.9-LS7.9-RD、LCSC:C414012 |
| Discrete_Passive | VS-30BQ060-M3/9AT | Vishay | [VS-30BQ060-M3-9AT_Vishay.pdf](./Discrete_Passive/VS-30BQ060-M3-9AT_Vishay.pdf) | MOSFET/晶体管/二极管 | VS-30BQ060-M3/9AT、SMC_L6.9-W5.9-LS7.9-RD、LCSC:C413473 |
| Discrete_Passive | XRS100N06LD | XNRUSEMI | [XRS100N06LD_XNRUSEMI.pdf](./Discrete_Passive/XRS100N06LD_XNRUSEMI.pdf) | MOSFET/晶体管/二极管 | XRS100N06LD、DFN-8、LCSC:C42457038 |
| Discrete_Passive | ZXTN10150DZTA | Diodes | [ZXTN10150DZTA_Diodes.pdf](./Discrete_Passive/ZXTN10150DZTA_Diodes.pdf) | MOSFET/晶体管/二极管 | ZXTN10150DZTA、SOT-89、LCSC:C264110 |
| Connector_Electromechanical | 0.5K-A-60PBF | HDGC | [0.5K-A-60PBF_HDGC.pdf](./Connector_Electromechanical/0.5K-A-60PBF_HDGC.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C2914229 CAD drawing | 0.5K-A-60PBF、FPC-SMD_60P-P0.50_HDGC_0.5K-A-60PBF、LCSC:C2914229 |
| Connector_Electromechanical | 504050 | Molex | [504050_Molex.pdf](./Connector_Electromechanical/504050_Molex.pdf) | 连接器/机电 · Molex Pico-Lock 1.5mm 间距单排卧贴针座（H=2.0mm，5040500000-SD Rev.B，覆盖 4~8/10/12P 含 8P 504050-0891），客户规格图（6 页） | 504050、MOLEX 504050、504050-0891、5040500891、C587992、Pico-Lock、1.5mm、8P、SMD、Molex、official、RevB |
| Connector_Electromechanical | AFC01-S24FCA-00 | JUSHUO | [AFC01-S24FCA-00_JUSHUO.pdf](./Connector_Electromechanical/AFC01-S24FCA-00_JUSHUO.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C262669 Jushuo approval spec | AFC01-S24FCA-00、FPC-SMD_24P-P0.50_AFC01-S24FCA-00、LCSC:C262669 |
| Connector_Electromechanical | AFC07-S24ECA-00 | JUSHUO | [AFC07-S24ECA-00_JUSHUO.pdf](./Connector_Electromechanical/AFC07-S24ECA-00_JUSHUO.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C262643 Jushuo approval spec | AFC07-S24ECA-00、FPC-SMD_AFC07-S24ECA-00、LCSC:C262643 |
| Connector_Electromechanical | AFC07-S32ECA-00 | JUSHUO | [AFC07-S32ECA-00_JUSHUO.pdf](./Connector_Electromechanical/AFC07-S32ECA-00_JUSHUO.pdf) | 连接器/接插件/排针/端子 | AFC07-S32ECA-00、FPC-SMD_AFC07-S32ECA-00、LCSC:C262646 |
| Connector_Electromechanical | AFC24-S04FIA-00 | JUSHUO | [AFC24-S04FIA-00_JUSHUO.pdf](./Connector_Electromechanical/AFC24-S04FIA-00_JUSHUO.pdf) | 连接器/接插件/排针/端子 · Jushuo AFC24-S\*\*F\*\*-00 series drawing | AFC24-S04FIA-00、FPC-SMD_AFC24-S04FIA-00、LCSC:C6709461 |
| Connector_Electromechanical | AFC24-S08FIA-00 | JUSHUO | [AFC24-S08FIA-00_JUSHUO.pdf](./Connector_Electromechanical/AFC24-S08FIA-00_JUSHUO.pdf) | 连接器/接插件/排针/端子 · Jushuo AFC24-S\*\*F\*\*-00 series drawing | AFC24-S08FIA-00、FPC-SMD_AFC24-S08FIA-00、LCSC:C2764272 |
| Connector_Electromechanical | AFC24-S10FIA-00 | JUSHUO | [AFC24-S10FIA-00_JUSHUO.pdf](./Connector_Electromechanical/AFC24-S10FIA-00_JUSHUO.pdf) | 连接器/接插件/排针/端子 | AFC24-S10FIA-00、FPC-SMD_P0.50-10P_QCHF-SM-H2.0、LCSC:C262680 |
| Connector_Electromechanical | AFC24-S20FIA-00 | JUSHUO | [AFC24-S20FIA-00_JUSHUO.pdf](./Connector_Electromechanical/AFC24-S20FIA-00_JUSHUO.pdf) | 连接器/接插件/排针/端子 · Jushuo AFC24-S\*\*F\*\*-00 series drawing | AFC24-S20FIA-00、FPC-SMD_20P-P0.50-W4.9-L13.6、LCSC:C2908588 |
| Connector_Electromechanical | AFH34-S08FIA-1H | JUSHUO | [AFH34-S08FIA-1H_JUSHUO.pdf](./Connector_Electromechanical/AFH34-S08FIA-1H_JUSHUO.pdf) | 连接器/接插件/排针/端子 · Jushuo AFH34-S\*\*FIA-1H series spec | AFH34-S08FIA-1H、FPC-SMD_8P-P0.50_JS_AFH34-S08FIA-1H、LCSC:C5139822 |
| Connector_Electromechanical | AUGO-B01F-X-10P | AUGO | [AUGO-B01F-X-10P_AUGO.pdf](./Connector_Electromechanical/AUGO-B01F-X-10P_AUGO.pdf) | 连接器/机电 · AUGO 2.5mm 间距板对板电池母座（AUGO-B01F-X-xP 系列，覆盖 03~12P 含 10P，5A/20V，含尺寸表与推荐 PCB 焊盘），Rev.01 | AUGO-B01F-X-10P、AUGO-B01F-X-xP、2.5mm、10P、Battery-Connector、Female、B2B、5A、local、Rev01 |
| Connector_Electromechanical | AUGO-B01M-R1-10P | AUGO | [AUGO-B01M-R1-10P_AUGO.pdf](./Connector_Electromechanical/AUGO-B01M-R1-10P_AUGO.pdf) | 连接器/机电 · AUGO 2.5mm 间距板对板电池公座（AUGO-B01M-R1-A 系列，覆盖 02~12P 含 10P，5A/瞬时 7A/30V，含尺寸表与推荐 PCB 焊盘），Rev.01 | AUGO-B01M-R1-10P、AUGO-B01M-R1-A、2.5mm、10P、Battery-Connector、Male、B2B、5A、local、Rev01 |
| Connector_Electromechanical | AXE530127 | Panasonic | [AXE530127_Panasonic.pdf](./Connector_Electromechanical/AXE530127_Panasonic.pdf) | 连接器/接插件/排针/端子 | AXE530127、CONN-SMD_30P-P0.40-AXE530127、LCSC:C2885692 |
| Connector_Electromechanical | AXE530127D | Panasonic | [AXE530127D_Panasonic.pdf](./Connector_Electromechanical/AXE530127D_Panasonic.pdf) | 连接器/接插件/排针/端子 | AXE530127D、CONN-SMD_30P-P0.40-OK_14GM030_04_SOCKET、LCSC:C425103 |
| Connector_Electromechanical | BTB0.408-10PLBDR-G41 | XUNPU | [BTB0.408-10PLBDR-G41_XUNPU.pdf](./Connector_Electromechanical/BTB0.408-10PLBDR-G41_XUNPU.pdf) | 连接器/接插件/排针/端子 | BTB0.408-10PLBDR-G41、CONN-SMD_10P-P0.40_XKB_X0400WVS-10-LPSN、LCSC:C42420580 |
| Connector_Electromechanical | BTB0.408-10PLBDR-M41 | XUNPU | [BTB0.408-10PLBDR-M41_XUNPU.pdf](./Connector_Electromechanical/BTB0.408-10PLBDR-M41_XUNPU.pdf) | 连接器/接插件/排针/端子 | BTB0.408-10PLBDR-M41、CONN-SMD_10P-P0.40_XUNPU_BTB0.408-10PLBDR-M41、LCSC:C42420570 |
| Connector_Electromechanical | BWIPX-1-001E | BATWireless | [BWIPX-1-001E_BATWireless.pdf](./Connector_Electromechanical/BWIPX-1-001E_BATWireless.pdf) | 连接器/接插件/排针/端子 | BWIPX-1-001E、IPEX-SMD_BWIPX-1-001E、local |
| Connector_Electromechanical | BX-PM2.54-1-22PY | Bossie | [BX-PM2.54-1-22PY_Bossie.pdf](./Connector_Electromechanical/BX-PM2.54-1-22PY_Bossie.pdf) | 连接器/接插件/排针/端子 | BX-PM2.54-1-22PY、HDR-TH_22P-P2.54-V-F、LCSC:C18078140 |
| Connector_Electromechanical | DB250S-3.5-2P-GY | DORABO | [DB250S-3.5-2P-GY_DORABO.pdf](./Connector_Electromechanical/DB250S-3.5-2P-GY_DORABO.pdf) | 连接器/接插件/排针/端子 · DORABO DB250S-3.5-XXP series drawing | DB250S-3.5-2P-GY、CONN-TH_DB250S-3.5-2P-GY、LCSC:C48689469 |
| Connector_Electromechanical | DF12-Series | HRS | [DF12-Series_HRS.pdf](./Connector_Electromechanical/DF12-Series_HRS.pdf) | 连接器/接插件/排针/端子 · Covers DF12NB(4.0)-20DP-0.5V(51), DF12NB(4.0)-40DP-0.5V(51), DF12NB-20DS-0.5V(51), DF12NB-40DS-0.5V(51) | DF12NB(4.0)-20DP-0.5V(51)、DF12NB(4.0)-40DP-0.5V(51)、DF12NB-20DS-0.5V(51)、DF12NB-40DS-0.5V(51)、CONN-SMD_20P-P0.50_DF12NB-20DP-0.5V、CONN-SMD_20P-P0.50_HRS_DF12NB-20DS-0.5V-51、CONN-SMD_40P-P0.50_DF12NB-4.0-40DP-0.5V、CONN-SMD_40P-P0.50_HRS_DF12NB-40DS-0.5V-51、LCSC:C3652531 |
| Connector_Electromechanical | DP-02RP | Hroparts | [DP-02RP_Hroparts.pdf](./Connector_Electromechanical/DP-02RP_Hroparts.pdf) | 开关/按键/蜂鸣器/机电 | DP-02RP、SW-TH_DP-02XP、LCSC:C129041 |
| Connector_Electromechanical | FH34SRJ-8S-0.5SH | HRS | [FH34SRJ-8S-0.5SH_HRS.pdf](./Connector_Electromechanical/FH34SRJ-8S-0.5SH_HRS.pdf) | 连接器/接插件/排针/端子 | FH34SRJ-8S-0.5SH、SMD,P=0.5MM,8P,FPC、LCSC:C88372 |
| Connector_Electromechanical | FPC-0.5AD-20PB | XUNPU | [FPC-0.5AD-20PB_XUNPU.pdf](./Connector_Electromechanical/FPC-0.5AD-20PB_XUNPU.pdf) | 连接器/接插件/排针/端子 | FPC-0.5AD-20PB、FPC-SMD_20P-P0.50_XUNPU_FPC-0.5AD-20PB、LCSC:C3446061 |
| Connector_Electromechanical | FPC-0.5AD-24PB | XUNPU | [FPC-0.5AD-24PB_XUNPU.pdf](./Connector_Electromechanical/FPC-0.5AD-24PB_XUNPU.pdf) | 连接器/接插件/排针/端子 | FPC-0.5AD-24PB、FPC-SMD_24P-P0.50_XUNPU_FPC-0.5AD-24PB-DUPLICATE、LCSC:C3446062 |
| Connector_Electromechanical | FPC-0.5AL-10PB | XUNPU | [FPC-0.5AL-10PB_XUNPU.pdf](./Connector_Electromechanical/FPC-0.5AL-10PB_XUNPU.pdf) | 连接器/接插件/排针/端子 | FPC-0.5AL-10PB、SMD,P=0.5MM、local |
| Connector_Electromechanical | FPC-05FB-NPH20 | XUNPU | [FPC-05FB-NPH20_XUNPU.pdf](./Connector_Electromechanical/FPC-05FB-NPH20_XUNPU.pdf) | 连接器/机电 · 讯普 0.5mm 间距 H2.0 后翻双面接触卧贴 FPC 连接器系列规格书（覆盖 FPC-05FB-20PH20 / FPC-05FB-60PH20 等 6P~60P，50V 0.5A，含外形与推荐 PCB 焊盘，Rev.A，5 页） | FPC-05FB-NPH20、FPC-05FB-20PH20、FPC-05FB-60PH20、C2856830、C2856839、FPC、0.5mm、20P、60P、讯普、szlcsc、RevA |
| Connector_Electromechanical | GH-Series | JST | [GH-Series_JST.pdf](./Connector_Electromechanical/GH-Series_JST.pdf) | 连接器/接插件/排针/端子 · Covers BM02B-GHS-TBT(LF)(SN), BM04B-GHS-TB, BM04B-GHS-TBT(LF)(SN), BM05B-GHS-TBT(LF)(SN)(N), SM04B-GHS-TB(LF)(SN) | BM02B-GHS-TBT(LF)(SN)、BM04B-GHS-TB、BM04B-GHS-TBT(LF)(SN)、BM05B-GHS-TBT(LF)(SN)(N)、SM04B-GHS-TB(LF)(SN)、CONN-SMD_2P-P1.25_BM02B-GHS-TBT-LF-SN、CONN-SMD_4P-P1.25_BM04B-GHS-TBT-LF-SN、SMD,P=1.25MM、local、JST_GH_Series |
| Connector_Electromechanical | GH1.25-4PWB | BOOMELE | [GH1.25-4PWB_BOOMELE.pdf](./Connector_Electromechanical/GH1.25-4PWB_BOOMELE.pdf) | 连接器/接插件/排针/端子 | GH1.25-4PWB、GH1.25-4AWB、LCSC:C2829253 |
| Connector_Electromechanical | GSA3526H10-B26-4P | INGHAi | [GSA3526H10-B26-4P_INGHAi.pdf](./Connector_Electromechanical/GSA3526H10-B26-4P_INGHAi.pdf) | 连接器/机电 · 赢海（INGHAi）底部收音数字 PDM 硅麦克风（MIC-SMD_5P-L3.5-W2.7-TL，C5142168），产品规格书（14 页） | GSA3526H10-B26-4P、C5142168、MEMS-MIC、PDM、MIC-SMD_5P-L3.5-W2.7-TL、硅麦、赢海、INGHAi、szlcsc |
| Connector_Electromechanical | GSA4030H10-F26-4P | INGHAi | [GSA4030H10-F26-4P_INGHAi.pdf](./Connector_Electromechanical/GSA4030H10-F26-4P_INGHAi.pdf) | 连接器/机电 · 赢海（INGHAi）全向型贴片硅麦克风（GSA4030H10-F26-4P，C5142169），产品规格书（12 页） | GSA4030H10-F26-4P、C5142169、MEMS-MIC、硅麦、赢海、INGHAi、szlcsc |
| Connector_Electromechanical | HC-1.25-2PWT | HCTL | [HC-1.25-2PWT_HCTL.pdf](./Connector_Electromechanical/HC-1.25-2PWT_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-1.25-2PWT、CONN-SMD_2P-P1.25-HC-1.25-2PWT、LCSC:C2845379 |
| Connector_Electromechanical | HC-1.25-4PLT | HCTL | [HC-1.25-4PLT_HCTL.pdf](./Connector_Electromechanical/HC-1.25-4PLT_HCTL.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C2845390 HCTL approval spec | HC-1.25-4PLT、CONN-SMD_4P-P1.25_HCTL_HC-1.25-4PLT、LCSC:C2845390 |
| Connector_Electromechanical | HC-1.25-5PLT | HCTL | [HC-1.25-5PLT_HCTL.pdf](./Connector_Electromechanical/HC-1.25-5PLT_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-1.25-5PLT、CONN-SMD_5P-P1.25_HCTL_HC-1.25-5PLT、LCSC:C5372878 |
| Connector_Electromechanical | HC-1.25-6PWT | HCTL | [HC-1.25-6PWT_HCTL.pdf](./Connector_Electromechanical/HC-1.25-6PWT_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-1.25-6PWT、CONN-SMD_6P-P1.25_HC-1.25-6PWT、LCSC:C2845383 |
| Connector_Electromechanical | HC-FPC-0.3-15P-FHH10 | HongCheng | [HC-FPC-0.3-15P-FHH10_HongCheng.pdf](./Connector_Electromechanical/HC-FPC-0.3-15P-FHH10_HongCheng.pdf) | 连接器/接插件/排针/端子 | HC-FPC-0.3-15P-FHH10、LCSC:C49166942 |
| Connector_Electromechanical | HC-FPC-0.3-25P-FHH10 | HongCheng | [HC-FPC-0.3-25P-FHH10_HongCheng.pdf](./Connector_Electromechanical/HC-FPC-0.3-25P-FHH10_HongCheng.pdf) | 连接器/接插件/排针/端子 | HC-FPC-0.3-25P-FHH10、FPC-SMD_25P-P0.60_HC-FPC-0.3-25P-FHH10、LCSC:C49166945 |
| Connector_Electromechanical | HC-FPC-0.5-40P-CSH20 | HongCheng | [HC-FPC-0.5-40P-CSH20_HongCheng.pdf](./Connector_Electromechanical/HC-FPC-0.5-40P-CSH20_HongCheng.pdf) | 连接器/接插件/排针/端子 | HC-FPC-0.5-40P-CSH20、FPC-SMD_40P-P0.50_HC-FPC-0.5-40P-CSH20、LCSC:C19273956 |
| Connector_Electromechanical | HC-FPC-05-09-10RLTAG | HCTL | [HC-FPC-05-09-10RLTAG_HCTL.pdf](./Connector_Electromechanical/HC-FPC-05-09-10RLTAG_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-FPC-05-09-10RLTAG、FPC-SMD_24P-P0.50_HC-FPC-05-09-24RLTAG、LCSC:C5213750 |
| Connector_Electromechanical | HC-FPC-05-09-12RLTAG | HCTL | [HC-FPC-05-09-12RLTAG_HCTL.pdf](./Connector_Electromechanical/HC-FPC-05-09-12RLTAG_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-FPC-05-09-12RLTAG、CONN-SMD_12P-P0.50_HCTL_HC-FPC-05-09-12RLTAG、LCSC:C5213751 |
| Connector_Electromechanical | HC-FPC-05-09-24RLTAG | HCTL | [HC-FPC-05-09-24RLTAG_HCTL.pdf](./Connector_Electromechanical/HC-FPC-05-09-24RLTAG_HCTL.pdf) | 连接器/接插件/排针/端子 · Covers FPC-SMD_24P-P0.50_HC-FPC-05-09-24RLTAG, HC-FPC-05-09-24RLTAG | FPC-SMD_24P-P0.50_HC-FPC-05-09-24RLTAG、HC-FPC-05-09-24RLTAG、LCSC:C5213757 |
| Connector_Electromechanical | HC-FPC-05-09-30RLTAG | HCTL | [HC-FPC-05-09-30RLTAG_HCTL.pdf](./Connector_Electromechanical/HC-FPC-05-09-30RLTAG_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-FPC-05-09-30RLTAG、CONN-SMD_30P-P0.50_HCTL_HC-FPC-05-09-30RLTAG、LCSC:C5213760 |
| Connector_Electromechanical | HC-FPC-05-09-5RLTAG | HCTL | [HC-FPC-05-09-5RLTAG_HCTL.pdf](./Connector_Electromechanical/HC-FPC-05-09-5RLTAG_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-FPC-05-09-5RLTAG、CONN-SMD_5P-P0.50_HCTL_HC-FPC-05-09-5RLTAG、LCSC:C5213747 |
| Connector_Electromechanical | HC-FPC-05-10-30RLTAG | HCTL | [HC-FPC-05-10-30RLTAG_HCTL.pdf](./Connector_Electromechanical/HC-FPC-05-10-30RLTAG_HCTL.pdf) | 连接器/接插件/排针/端子 · HCTL HC-FPC-05-10-NRLTAG series drawing | HC-FPC-05-10-30RLTAG、FPC-SMD_30P-P0.50_HCTL_HC-FPC-05-10-30RLTAG、LCSC:C5213742 |
| Connector_Electromechanical | HC-RJ45-055-7 | HCTL | [HC-RJ45-055-7_HCTL.pdf](./Connector_Electromechanical/HC-RJ45-055-7_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-RJ45-055-7、RJ45-SMD_HC-RJ45-055-7_1、LCSC:C3000213 |
| Connector_Electromechanical | HC-RJ45-5224-1-6 | HCTL | [HC-RJ45-5224-1-6_HCTL.pdf](./Connector_Electromechanical/HC-RJ45-5224-1-6_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-RJ45-5224-1-6、RJ45-TH_HCTL_HC-RJ45-5224-1-6、LCSC:C3010562 |
| Connector_Electromechanical | HC-XH-4A-G | HCTL | [HC-XH-4A-G_HCTL.pdf](./Connector_Electromechanical/HC-XH-4A-G_HCTL.pdf) | 连接器/接插件/排针/端子 | HC-XH-4A-G、CONN-TH_4P-P2.50_HC-XH-4A-G、LCSC:C5341203 |
| Connector_Electromechanical | HX-SH-1.0-5PLT | Hanxia | [HX-SH-1.0-5PLT_Hanxia.pdf](./Connector_Electromechanical/HX-SH-1.0-5PLT_Hanxia.pdf) | 连接器/接插件/排针/端子 · Covers 1.25mm 5P, HX SH-1.0-5PLT, HX-SH-1.0-5PLT | 1.25mm 5P、HX SH-1.0-5PLT、HX-SH-1.0-5PLT、CONN-SMD_5P-P1.00_HX-SH-1.0-5PLT、LCSC:C22461267 |
| Connector_Electromechanical | HX-SH-1.0-5PWT | Hanxia | [HX-SH-1.0-5PWT_Hanxia.pdf](./Connector_Electromechanical/HX-SH-1.0-5PWT_Hanxia.pdf) | 连接器/接插件/排针/端子 · Covers HX-SH-1.0-5PWT, HXSH-1.0-5PWT, hx sh-1.0-5pwt | HX-SH-1.0-5PWT、HXSH-1.0-5PWT、hx sh-1.0-5pwt、CONN-SMD_HX-SH-1.0-5PWT、LCSC:C22461260 |
| Connector_Electromechanical | JL212R-35002B01 | JILN | [JL212R-35002B01_JILN.pdf](./Connector_Electromechanical/JL212R-35002B01_JILN.pdf) | 连接器/接插件/排针/端子 · JILN JL212R-350XXB01 series drawing | JL212R-35002B01、CONN-TH_2P-P3.50_JILN_JL212R-35002B01、LCSC:C2962950 |
| Connector_Electromechanical | JL212V-35002B01 | JILN | [JL212V-35002B01_JILN.pdf](./Connector_Electromechanical/JL212V-35002B01_JILN.pdf) | - | - |
| Connector_Electromechanical | JL212V-SMT-35002BP1 | JILN | [JL212V-SMT-35002BP1_JILN.pdf](./Connector_Electromechanical/JL212V-SMT-35002BP1_JILN.pdf) | 连接器/接插件/排针/端子 | JL212V-SMT-35002BP1、SMD,P=3.5MM、local |
| Connector_Electromechanical | KH-BM2.54-2P | Kinghelm | [KH-BM2.54-2P_Kinghelm.pdf](./Connector_Electromechanical/KH-BM2.54-2P_Kinghelm.pdf) | 开关/按键/蜂鸣器/机电 | KH-BM2.54-2P、SW-TH_KINGHELM_KH-BM2.54-2P、LCSC:C2842894 |
| Connector_Electromechanical | MC-107DMS | Hanbo | [MC-107DMS_Hanbo.pdf](./Connector_Electromechanical/MC-107DMS_Hanbo.pdf) | 连接器/接插件/排针/端子 | MC-107DMS、USB-C-SMD_MC-107DMS、LCSC:C3039295 |
| Connector_Electromechanical | MC-403L68-Z10 | Hanbo | [MC-403L68-Z10_Hanbo.pdf](./Connector_Electromechanical/MC-403L68-Z10_Hanbo.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C47326496 Hanbo Type-C drawing | MC-403L68-Z10、USB-TYPE-C-SMD_MC-403L68-Z10、LCSC:C47326496 |
| Connector_Electromechanical | NCD0603B1 | Nationstar | [NCD0603B1_Nationstar.pdf](./Connector_Electromechanical/NCD0603B1_Nationstar.pdf) | LED/指示灯/显示/声学 | NCD0603B1、LED0603-RD、local |
| Connector_Electromechanical | PCIE-52P52H | XUNPU | [PCIE-52P52H_XUNPU.pdf](./Connector_Electromechanical/PCIE-52P52H_XUNPU.pdf) | 连接器/接插件/排针/端子 | PCIE-52P52H、CONN-SMD_PCIE-52P52H、LCSC:C266899 |
| Connector_Electromechanical | PZ254V-12-4P | XFCN | [PZ254V-12-4P_XFCN.pdf](./Connector_Electromechanical/PZ254V-12-4P_XFCN.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C492419 XFCN drawing | PZ254V-12-4P、HDR-TH_4P-P2.54-V-M-R2-C2-S2.54、LCSC:C492419 |
| Connector_Electromechanical | RS601HL-1010011BB | HCTL | [RS601HL-1010011BB_HCTL.pdf](./Connector_Electromechanical/RS601HL-1010011BB_HCTL.pdf) | 开关/按键/蜂鸣器/机电 | RS601HL-1010011BB、SW-TH_RS601HL-1010011BB、LCSC:C2885782 |
| Connector_Electromechanical | SH-Series | JST | [SH-Series_JST.pdf](./Connector_Electromechanical/SH-Series_JST.pdf) | 连接器/接插件/排针/端子 · Covers 4PIN, 6 Pin, BM06B-SRSS-TB(LF)(SN), SM02B-SRSS-TB(LF)(SN), SM06B-SRSS-TB(LF)(SN) | 4PIN、6 Pin、BM06B-SRSS-TB(LF)(SN)、SM02B-SRSS-TB(LF)(SN)、SM06B-SRSS-TB(LF)(SN)、CONN-SMD-6P-P1.00_BM06B-SRSS-TB-LF-SN、CONN-SMD_2P-P1.00_SM02B-SRSS-TB-LF-SN、JST SM06B-SRSS-TB、LCSC:C160392、JST_SH_Series |
| Connector_Electromechanical | SMN-303 | XUNPU | [SMN-303_XUNPU.pdf](./Connector_Electromechanical/SMN-303_XUNPU.pdf) | 连接器/接插件/排针/端子 | SMN-303、SIM-SMD_SMN-303、LCSC:C266888 |
| Connector_Electromechanical | SMQP-04B-TP | SMSwitch | [SMQP-04B-TP_SMSwitch.pdf](./Connector_Electromechanical/SMQP-04B-TP_SMSwitch.pdf) | 开关/按键/蜂鸣器/机电 · SM SWITCH SMQP series DIP switch spec | SMQP-04B-TP、SW-TH_8P-P2.54_SMQP-04R-TP、LCSC:C5299494 |
| Connector_Electromechanical | SUR-Series | JST | [SUR-Series_JST.pdf](./Connector_Electromechanical/SUR-Series_JST.pdf) | 连接器/接插件/排针/端子 · Covers SM06B-SURS-TF-6P, SM08B-SURS-TF-8P · JST official SUR 0.8mm pitch connector datasheet | SM06B-SURS-TF-6P、SM08B-SURS-TF-8P、SMD,P=0.8MM,6P-PAD,SURS、SMD,P=0.8MM,8P,SURS、official、JST_SUR_Series |
| Connector_Electromechanical | TS-1101-C-W | XKB | [TS-1101-C-W_XKB.pdf](./Connector_Electromechanical/TS-1101-C-W_XKB.pdf) | 开关/按键/蜂鸣器/机电 · Verified exact LCSC C318938 XKB tactile switch drawing | TS-1101-C-W、SW-SMD_L6.0-W3.3-LS8.0、LCSC:C318938 |
| Connector_Electromechanical | TS3315A | ShouHan | [TS3315A_ShouHan.pdf](./Connector_Electromechanical/TS3315A_ShouHan.pdf) | 开关/按键/蜂鸣器/机电 | TS3315A、SW-SMD_4P-L3.4-W3.4-P2.00-LS4.0、local |
| Connector_Electromechanical | TYPE-C6P(073) | ShouHan | [TYPE-C6P-073_ShouHan.pdf](./Connector_Electromechanical/TYPE-C6P-073_ShouHan.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C668623 SHOU HAN Type-C 6P spec | TYPE-C6P(073)、TYPE-C-SMD_TYPE-C-6P-073、LCSC:C668623 |
| Connector_Electromechanical | TYPEC-303-ACP16 | XUNPU | [TYPEC-303-ACP16_XUNPU.pdf](./Connector_Electromechanical/TYPEC-303-ACP16_XUNPU.pdf) | 连接器/接插件/排针/端子 | TYPEC-303-ACP16、USB-C-SMD_TYPEC-303-ACP16、local |
| Connector_Electromechanical | TYPEC-501S-ACP24H92 | XUNPU | [TYPEC-501S-ACP24H92_XUNPU.pdf](./Connector_Electromechanical/TYPEC-501S-ACP24H92_XUNPU.pdf) | 连接器/接插件/排针/端子 | TYPEC-501S-ACP24H92、USB-C-SMD_TYPEC-501S-ACP24H92、local |
| Connector_Electromechanical | TYPEC-503DSL-ACP24 | XUNPU | [TYPEC-503DSL-ACP24_XUNPU.pdf](./Connector_Electromechanical/TYPEC-503DSL-ACP24_XUNPU.pdf) | 连接器/接插件/排针/端子 | TYPEC-503DSL-ACP24、USB-C-SMD_TYPEC-503DSL-ACP24、LCSC:C2840387 |
| Connector_Electromechanical | WAFER-GH1.25-10PLB | XUNPU | [WAFER-GH1.25-10PLB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-10PLB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-10PLB、CONN-SMD_10P-P1.25_XUNPU_WAFER-GH1.25-10PLB、LCSC:C3029376 |
| Connector_Electromechanical | WAFER-GH1.25-10PWB | XUNPU | [WAFER-GH1.25-10PWB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-10PWB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-10PWB、CONN-SMD_10P-P1.25_XUNPU_WAFER-GH1.25-10PWB、LCSC:C3029385 |
| Connector_Electromechanical | WAFER-GH1.25-2PLB | XUNPU | [WAFER-GH1.25-2PLB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-2PLB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-2PLB、CONN-SMD_2P-P1.25_BM02B-GHS-TBT-LF-SN、LCSC:C3029368 |
| Connector_Electromechanical | WAFER-GH1.25-3PLB | XUNPU | [WAFER-GH1.25-3PLB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-3PLB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-3PLB、CONN-SMD_3P-P1.25_XUNPU_WAFER-GH1.25-3PLB、local |
| Connector_Electromechanical | WAFER-GH1.25-4PLB | XUNPU | [WAFER-GH1.25-4PLB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-4PLB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-4PLB、CONN-SMD_4P-P1.25_BM04B-GHS-TBT-LF-SN、LCSC:C3029370 |
| Connector_Electromechanical | WAFER-GH1.25-4PWB | XUNPU | [WAFER-GH1.25-4PWB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-4PWB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-4PWB、SMD,P=1.25MM,4P,PWB、LCSC:C3029379 |
| Connector_Electromechanical | WAFER-GH1.25-5PLB | XUNPU | [WAFER-GH1.25-5PLB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-5PLB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-5PLB、CONN-SMD_5P-P1.25_XUNPU_WAFER-GH1.25-5PLB、LCSC:C3029371 |
| Connector_Electromechanical | WAFER-GH1.25-5PWB | XUNPU | [WAFER-GH1.25-5PWB_XUNPU.pdf](./Connector_Electromechanical/WAFER-GH1.25-5PWB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-GH1.25-5PWB、CONN-SMD_5P-P1.25_XUNPU_WAFER-GH1.25-5PWB、LCSC:C3029380 |
| Connector_Electromechanical | WAFER-SH1.0-2PLB | XUNPU | [WAFER-SH1.0-2PLB_XUNPU.pdf](./Connector_Electromechanical/WAFER-SH1.0-2PLB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-SH1.0-2PLB、CONN-SMD_2P-P1.00_WAFER-SH1.0-2PLB、LCSC:C3029332 |
| Connector_Electromechanical | WAFER-SH1.0-2PWB | XUNPU | [WAFER-SH1.0-2PWB_XUNPU.pdf](./Connector_Electromechanical/WAFER-SH1.0-2PWB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-SH1.0-2PWB、CONN-SMD_2P-P1.00_XUNPU_WAFER-SH1.0-2PWB、LCSC:C3029341 |
| Connector_Electromechanical | WAFER-SH1.0-3PLB | XUNPU | [WAFER-SH1.0-3PLB_XUNPU.pdf](./Connector_Electromechanical/WAFER-SH1.0-3PLB_XUNPU.pdf) | 连接器/接插件/排针/端子 | WAFER-SH1.0-3PLB、CONN-SMD_3P-P1.00_XUNPU_WAFER-SH1.0-3PLB、LCSC:C3029333 |
| Connector_Electromechanical | WS2812B-2020 | Worldsemi | [WS2812B-2020_Worldsemi.pdf](./Connector_Electromechanical/WS2812B-2020_Worldsemi.pdf) | LED/指示灯/显示/声学 | WS2812B-2020、SMD,1X1MM-WS2812B、LCSC:C965555 |
| Connector_Electromechanical | XKB5858-W-TP-75 | XKB | [XKB5858-W-TP-75_XKB.pdf](./Connector_Electromechanical/XKB5858-W-TP-75_XKB.pdf) | 开关/按键/蜂鸣器/机电 · Verified exact LCSC C692488 XKB switch drawing | XKB5858-W-TP-75、YTS58L250DWS、LCSC:C692488 |
| Connector_Electromechanical | XL-1010RGBC-WS2812B | XINGLIGHT | [XL-1010RGBC-WS2812B_XINGLIGHT.pdf](./Connector_Electromechanical/XL-1010RGBC-WS2812B_XINGLIGHT.pdf) | LED/指示灯/显示/声学 · Xinglight XL-1010RGBC-WS2812B technical datasheet | XL-1010RGBC-WS2812B、SMD,1X1MM-WS2812B、LCSC:C5349953 |
| Connector_Electromechanical | XL-2020RGBC-2812B | XINGLIGHT | [XL-2020RGBC-2812B_XINGLIGHT.pdf](./Connector_Electromechanical/XL-2020RGBC-2812B_XINGLIGHT.pdf) | LED/指示灯/显示/声学 · Xinglight XL-2020RGBC-WS2812B technical datasheet | XL-2020RGBC-2812B、LED-SMD_4P-L2.0-W2.0-BR-1、LCSC:C5349955 |
| Connector_Electromechanical | XL-5050RGBC-WS2812B | XINGLIGHT | [XL-5050RGBC-WS2812B_XINGLIGHT.pdf](./Connector_Electromechanical/XL-5050RGBC-WS2812B_XINGLIGHT.pdf) | LED/指示灯/显示/声学 · Xinglight XL-5050RGBC-WS2812B technical datasheet | XL-5050RGBC-WS2812B、LED-SMD_4P-L5.0-W5.0-BL_XL-5050RGBC、LCSC:C2843785 |
| Connector_Electromechanical | XT30(2+2)PB-M.G.B | Amass | [XT30-2-2-PB-M.G.B_Amass.pdf](./Connector_Electromechanical/XT30-2-2-PB-M.G.B_Amass.pdf) | 连接器/接插件/排针/端子 | XT30(2+2)PB-M.G.B、CONN-TH_XT30PB-M、LCSC:C19268029 |
| Connector_Electromechanical | XY2500R-G-3.5-3P | XINLAIYA | [XY2500R-G-3.5-3P_XINLAIYA.pdf](./Connector_Electromechanical/XY2500R-G-3.5-3P_XINLAIYA.pdf) | 连接器/接插件/排针/端子 · Verified exact LCSC C880573 Xinlaiya drawing | XY2500R-G-3.5-3P、LCSC:C880573 |
| Connector_Electromechanical | YTS58L250DWS | YIYUAN | [YTS58L250DWS_YIYUAN.pdf](./Connector_Electromechanical/YTS58L250DWS_YIYUAN.pdf) | 开关/按键/蜂鸣器/机电 · Verified exact LCSC C5180137 Yiyuan switch drawing | YTS58L250DWS、LCSC:C5180137 |
| Connector_Electromechanical | YXT-BB10-24S-02 | YXT | [YXT-BB10-24S-02_YXT.pdf](./Connector_Electromechanical/YXT-BB10-24S-02_YXT.pdf) | 连接器/接插件/排针/端子 · Covers CONN-SMD_YXT-BB10-24S-02, YXT-BB10-24S-02 | CONN-SMD_YXT-BB10-24S-02、YXT-BB10-24S-02、LCSC:C2763965 |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio.pdf](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio.pdf) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1（RK3576，SOM7609-300P，覆盖 S1(4+64G) / S2-D4E64-C）核心板规格书 V1.0（73 页） | IDO-SOM7609、IDO-SOM7609-S1、IDO-SOM7609-S1(4+64G)、IDO-SOM7609-S2-D4E64-C、SOM7609、SOM7609-300P、RK3576、触觉智能、local、Datasheet、V1.0 |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_2D-Drawing.pdf](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_2D-Drawing.pdf) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 核心板 2D 结构与封装尺寸图（3 页） | IDO-SOM7609、IDO-SOM7609-S1、SOM7609-300P、2D-Drawing、触觉智能、local |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_Carrierboard-2D-Drawing.pdf](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Carrierboard-2D-Drawing.pdf) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 官方底板（Purple Pi OH2-V1）2D 结构尺寸图（2 页） | IDO-SOM7609、IDO-SOM7609-S1、Purple-Pi-OH2、Carrierboard、2D-Drawing、触觉智能、local |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_Carrierboard-Ref-SCH-V1A.pdf](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Carrierboard-Ref-SCH-V1A.pdf) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 官方底板（Purple Pi OH2-V1A）参考原理图（16 页） | IDO-SOM7609、IDO-SOM7609-S1、Purple-Pi-OH2、Carrierboard-Ref-SCH、触觉智能、local、V1A |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_Hardware-Design-Guide.pdf](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Hardware-Design-Guide.pdf) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 核心板硬件设计指南（96 页，电源/调试/USB/GMAC/显示/PCIe/CAN/I2C 等） | IDO-SOM7609、IDO-SOM7609-S1、SOM7609-300P、RK3576、Hardware-Design-Guide、触觉智能、local |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_Package-PinLength-V1.0.xlsx](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Package-PinLength-V1.0.xlsx) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 核心板封装内走线等长表 V1.0 | IDO-SOM7609、IDO-SOM7609-S1、SOM7609-300P、Package-PinLength、触觉智能、local、V1.0 |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_Pinmux.xlsx](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Pinmux.xlsx) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 核心板引脚定义与复用表（Pinout / Pinmux） | IDO-SOM7609、IDO-SOM7609-S1、SOM7609-300P、Pinmux、Pinout、触觉智能、local |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_SMT-Production-Guide.pdf](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_SMT-Production-Guide.pdf) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 使用和量产指引 V1.0（9 页，存储/阶梯钢网/SMT 炉温/拆焊） | IDO-SOM7609、IDO-SOM7609-S1、SOM7609-300P、SMT、User-Manual、触觉智能、local、V1.0 |
| Other | IDO-SOM7609-S1 | Industio | [IDO-SOM7609-S1_Industio_Unused-Pins-Guide-V1.0.xlsx](./Other/IDO-SOM7609/IDO-SOM7609-S1_Industio_Unused-Pins-Guide-V1.0.xlsx) | 核心板/模组 · 触觉智能 IDO-SOM7609-S1 未使用引脚处理方法 V1.0 | IDO-SOM7609、IDO-SOM7609-S1、SOM7609-300P、Unused-Pins、触觉智能、local、V1.0 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_2D-Drawing-LCH201-V01.pdf](./Other/LKD3576/LKD3576_Lingdi_2D-Drawing-LCH201-V01.pdf) | LKD3576 (LCH3576-LC201) 核心板 2D 结构与封装尺寸图纸 | LKD3576、LCH3576、LC201_331P_BASE、2D结构图、封装尺寸、local、上海临滴科技 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_Carrierboard-Checklist-V1.0-CN.xlsx](./Other/LKD3576/LKD3576_Lingdi_Carrierboard-Checklist-V1.0-CN.xlsx) | LKD3576 (LCH3576) 底板原理图与 PCB 审查清单 V1.0 | LKD3576、LCH3576、RK3576、底板审查清单、Checklist、local、上海临滴科技 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_Carrierboard-PCB-Fab-Notes.xlsx](./Other/LKD3576/LKD3576_Lingdi_Carrierboard-PCB-Fab-Notes.xlsx) | LKD3576 (LCH3576) 底板制板说明与叠层阻抗要求 | LKD3576、LCH3576、制板说明、PCB、local、上海临滴科技 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_Carrierboard-Ref-SCH-V1.0.pdf](./Other/LKD3576/LKD3576_Lingdi_Carrierboard-Ref-SCH-V1.0.pdf) | LKD3576 (LCH3576) 底板参考原理图 V1.0 | LKD3576、LCH3576、RK3576、底板参考原理图、REF_SCH、local、上海临滴科技 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_Hardware-Design-Guide-V1.0-CN.pdf](./Other/LKD3576/LKD3576_Lingdi_Hardware-Design-Guide-V1.0-CN.pdf) | LKD3576 (LCH3576 / RK3576-2+32G) 核心板硬件设计指南 V1.0 | LKD3576、LCH3576、RK3576、RK3576-2+32G、LC201_331P_BASE、硬件设计指南、local、上海临滴科技 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_Package-PinLength-V1.0-EN.xlsx](./Other/LKD3576/LKD3576_Lingdi_Package-PinLength-V1.0-EN.xlsx) | LKD3576 (LCH3576) 核心板封装内走线等长表 (Package Pin Length) | LKD3576、LCH3576、RK3576、等长表、PinLength、local、上海临滴科技 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_Pinmux-V1.0.xlsx](./Other/LKD3576/LKD3576_Lingdi_Pinmux-V1.0.xlsx) | LKD3576 (LCH3576) 核心板引脚定义与复用表 (Pinmux) | LKD3576、LCH3576、RK3576、LC201_331P_BASE、Pinmux、引脚定义、local、上海临滴科技 |
| Other | LKD3576 | Lingdi | [LKD3576_Lingdi_Power-Report-V1.1-EN.xlsx](./Other/LKD3576/LKD3576_Lingdi_Power-Report-V1.1-EN.xlsx) | LKD3576 (LCH3576) 核心板功耗测试报告 V1.1 | LKD3576、LCH3576、RK3576、功耗测试、local、上海临滴科技 |
| Other | RK3576 | Rockchip | [RK3576_Rockchip_Hardware-Design-Guide-V1.3-CN.pdf](./Other/LKD3576/RK3576_Rockchip_Hardware-Design-Guide-V1.3-CN.pdf) | Rockchip RK3576 芯片硬件设计指南 V1.3（LKD3576 主控配套） | RK3576、LKD3576、LCH3576、Rockchip、硬件设计指南、local |

<!-- AUTO-INDEX:END -->
