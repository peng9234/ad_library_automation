# SOT23_6 二进制参考数据

- `Common.SchLib` 和 `Common.PcbLib` 是 AD23 23.8.1.32 正式 `build-ad` 作业保存的参考库副本。原始文件位于 `tmp/ad23_reference/`，分别为 5,120 和 135,680 字节。
- `SOT23_6.step` 是从参考库解压的可独立读取的测试归档，SHA256 为 `9398f4bc92c01546e724caff4d977a24c6d212f9d730c98ebdebd91d031a1a51`，与此前直接读取正式归档记录的摘要一致。[历史字节比对](../../../memory/LESSONS_LEARNED.md#ll-0005-ad23-238132-封装注册和-step-内嵌)
- `spec.yaml` 保留原始几何和单项字体 WARNING 豁免，采用 ADR-010 的 BOM 参数。审查测试从原生 SchLib 派生隔离候选写入矩形样式和中文参数记录。IC 的空「参数」记录省略 `TEXT`，可见「规格型号」使用 `(-900, -1460) mil`，位于底部引脚端点下方 160 mil。手册溯源使用一页合成 PDF。
- `with_existing/` 是使用原生参考流组合的双条目 OLE2 夹具。它保留 `SOT23_6` 并加入 `OLD23_6`，用于独立验证未声明的既有条目和库间链接。
- `ProbeCn2.SchLib` 是 AD23 23.8.1.32 将带 BOM 的 UTF-8 和 UTF-16 输入读入后保存的原生中文探针副本。测试独立回读 `U8_类型`、`U8_物料编码` 和 `U8_是否空贴`，其中空物料编码的记录省略 `TEXT`。[LL-0010](../../../memory/LESSONS_LEARNED.md#ll-0010-ad23-中文参数编码)
