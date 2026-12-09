@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

set "DEFAULT_URL=http://gitlab.kingkong.tech/robot/hardware/common/library.git"
set "REPO_URL=%~1"
if "%REPO_URL%"=="" set "REPO_URL=%DEFAULT_URL%"

set "TARGET_DIR=%~2"
if "%TARGET_DIR%"=="" set "TARGET_DIR=%CD%\common-library"

echo ============================================================
echo  AD23 Common Library - Teammate Fast Sparse Setup (~65 MB)
echo ============================================================
echo  Repo URL  : %REPO_URL%
echo  Target Dir: %TARGET_DIR%
echo.

where git >nul 2>&1
if errorlevel 1 (
    echo [ERROR] git not found on PATH. Please install Git for Windows first.
    pause
    exit /b 1
)

git lfs version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] git-lfs not found. Please install Git LFS (included in Git for Windows).
    pause
    exit /b 1
)

if exist "%TARGET_DIR%\.git" (
    echo [INFO] Target directory already exists. Running sync instead...
    call "%TARGET_DIR%\scripts\sync_library.bat"
    exit /b %errorlevel%
)

echo [1/4] Enabling Git LFS...
git lfs install --skip-repo >nul 2>&1

echo [2/4] Performing metadata-only sparse clone (skipping ~775 MB PDFs/STEPs)...
set "GIT_LFS_SKIP_SMUDGE=1"
git clone --filter=blob:none --no-checkout "%REPO_URL%" "%TARGET_DIR%"
if errorlevel 1 (
    echo [ERROR] git clone failed. Check GitLab credentials/network.
    pause
    exit /b 1
)

pushd "%TARGET_DIR%"

echo [3/4] Configuring sparse-checkout for AD23 libraries + catalog + sync script...
git sparse-checkout init --no-cone
git sparse-checkout set ^
    /library/Common.SchLib ^
    /library/Common.PcbLib ^
    /memory/CATALOG.yaml ^
    /scripts/sync_library.bat ^
    /docs/TEAM_SYNC.md
if errorlevel 1 (
    echo [ERROR] git sparse-checkout failed.
    popd
    pause
    exit /b 1
)

git checkout
if errorlevel 1 (
    echo [ERROR] git checkout failed.
    popd
    pause
    exit /b 1
)

echo [4/4] Pulling Common.SchLib and Common.PcbLib binaries via Git LFS...
set "GIT_LFS_SKIP_SMUDGE="
git lfs pull --include="library/Common.SchLib,library/Common.PcbLib"
if errorlevel 1 (
    echo [ERROR] git lfs pull failed. Verify GitLab LFS access.
    popd
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  [DONE] Library ready at:
echo    %TARGET_DIR%\library\Common.SchLib
echo    %TARGET_DIR%\library\Common.PcbLib
echo.
echo  One-time AD23 Setup:
echo    1. Open AD23 -^> Preferences -^> Data Management -^> File-based Libraries
echo    2. Open the "Installed" tab -^> Install -^> select both files above
echo.
echo  Future Updates:
echo    Double-click "%TARGET_DIR%\scripts\sync_library.bat"
echo    Then in AD23 schematic: Tools -^> Update From Libraries...
echo ============================================================
popd
pause
exit /b 0
