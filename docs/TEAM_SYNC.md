# 团队 Git 协作与 AD23 总库同步指南

本仓库采用 **Git LFS + 稀疏检出（Sparse Checkout）** 方案分发 Altium Designer 23 统一总库（`library/Common.SchLib` 与 `library/Common.PcbLib`）。硬件工程师无需拉取数百 MB 的 PDF 手册与源 STEP 文件，只需拉取约 **65 MB** 即可在 AD23 中使用完整含 3D 模型的总库。

---

## 一、使用端（硬件工程师首次安装，仅做一次）

1. 确保本机已安装 **Git for Windows**（自带 `git-lfs`）。
2. 将 `scripts/setup_client_sparse.bat` 复制到本机固定目录（例如 `D:\AD_Library\`）并双击运行，或在命令行执行：
   ```powershell
   .\setup_client_sparse.bat http://gitlab.kingkong.tech/robot/hardware/common/library.git D:\AD_Library\common-library
   ```
   脚本会自动完成稀疏克隆，仅下载 `library/Common.SchLib`、`library/Common.PcbLib`、`memory/CATALOG.yaml` 与同步脚本。
3. 在 **AD23** 中绑定一次全局库：
   - 打开 `Preferences → Data Management → File-based Libraries`
   - 切换到 **`Installed`** 选项卡 → 点击 `Install...`
   - 同时选中 `D:\AD_Library\common-library\library\Common.SchLib` 与 `Common.PcbLib` 确认。

---

## 二、日常一键跟新

每当库维护者向 Git 推送新器件或封装优化后：

1. 若 AD23 当前打开着 `Common.SchLib` 或 `Common.PcbLib` 编辑页，先关闭这两个库标签页（正在画原理图/PCB 的工程不需要关）。
2. 双击 `D:\AD_Library\common-library\scripts\sync_library.bat`：
   - 自动检测文件是否被 AD23 占用；
   - 自动执行 `git pull --ff-only` 与 `git lfs pull` 拉取最新二进制库；
   - 自动列出本次新增/更新的提交记录。
3. 在已有硬件工程中刷新器件：
   - 原理图：`Tools → Update From Libraries...`
   - PCB：`Tools → Update From PCB Libraries...`

> 可选：在 Windows 任务计划程序中将 `sync_library.bat`（或 `git pull --ff-only && git lfs pull --include="library/Common.SchLib,library/Common.PcbLib"`）设为开机自动执行，实现无感静默同步。

---

## 三、项目级版本锁定（多产品线可选）

如果某块板子需要冻结到特定版本的器件库，可将本库以 Git Submodule 挂载到板级工程：

```powershell
git submodule add http://gitlab.kingkong.tech/robot/hardware/common/library.git libs/common-library
```

需要升级该板级工程的器件库版本时，执行：

```powershell
git submodule update --remote libs/common-library
```

---

## 四、库维护者推送规范（防二进制冲突）

`.SchLib` 与 `.PcbLib` 为 OLE 二进制文件，Git 无法自动合并冲突，请遵循：

1. **先过门禁再推送**：所有新增/修改必须通过 `tools.cli publish` / `publish-sch` / `publish-pcb`（全量 44 项 R1–R6 且 `BLOCKER == 0`）。
2. **单线合入或 LFS 锁**：
   - 多人协作时，其他人只提交纯文本 `components/<category>/<part_id>/spec.yaml` 与 `model3d.py`；
   - 二进制总库由维护者串行发布合入；若需多人直接发布，推送前使用 `git lfs lock library/Common.SchLib library/Common.PcbLib`，推送后 `git lfs unlock`。
3. **禁止提交冗余二进制与临时副产物**：`.gitignore` 已自动排除 `Datasheet/` 原始 PDF/Excel（仓库仅保留纯文本 `INDEX.md`/`index.json` 索引）、`library/3d_models/*.step`（`Common.PcbLib` 已内嵌全部 3D 模型且 `model3d.py` 可随时重建）、`components/**/audit/`、`library/backups/`、`tmp/` 与 `.venv/`，整库体积精简在 **~68 MB** 以内。
