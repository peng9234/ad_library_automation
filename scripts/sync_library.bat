@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

for %%I in ("%~dp0..") do set "REPO_ROOT=%%~fI"
pushd "%REPO_ROOT%"

echo ============================================================
echo  AD23 Common Library - One-Click Git Sync
echo ============================================================
echo  Workspace: %REPO_ROOT%
echo.

where git >nul 2>&1
if errorlevel 1 (
    echo [ERROR] git not found on PATH.
    popd
    pause
    exit /b 1
)

REM Check if AD23 is holding an exclusive lock on Common.SchLib or Common.PcbLib
powershell -NoProfile -Command ^
    "$files = @('library\Common.SchLib', 'library\Common.PcbLib'); " ^
    "foreach ($f in $files) { " ^
    "  if (Test-Path $f) { " ^
    "    try { $s = [IO.File]::Open((Resolve-Path $f), 'Open', 'ReadWrite', 'None'); $s.Close() } " ^
    "    catch { Write-Host ('[LOCKED] ' + $f + ' is currently open in AD23 or another app.'); exit 2 } " ^
    "  } " ^
    "}"
if errorlevel 2 (
    echo.
    echo [TIP] Please close Common.SchLib / Common.PcbLib tabs in AD23, then re-run this script.
    popd
    pause
    exit /b 2
)

for /f "delims=" %%H in ('git rev-parse HEAD 2^>nul') do set "OLD_HEAD=%%H"

echo [1/2] Pulling latest commits (fast-forward only)...
set "GIT_LFS_SKIP_SMUDGE=1"
git pull --ff-only
if errorlevel 1 (
    echo [ERROR] git pull failed. Check network or uncommitted local changes.
    popd
    pause
    exit /b 1
)

echo [2/2] Syncing Common.SchLib and Common.PcbLib via Git LFS...
set "GIT_LFS_SKIP_SMUDGE="
git lfs pull --include="library/Common.SchLib,library/Common.PcbLib"
if errorlevel 1 (
    echo [ERROR] git lfs pull failed.
    popd
    pause
    exit /b 1
)

for /f "delims=" %%H in ('git rev-parse HEAD 2^>nul') do set "NEW_HEAD=%%H"

echo.
if "%OLD_HEAD%"=="%NEW_HEAD%" (
    echo [OK] Already up to date (%NEW_HEAD:~0,8%).
) else (
    echo [OK] Updated %OLD_HEAD:~0,8% -^> %NEW_HEAD:~0,8%
    echo.
    echo --- Recent Library Updates ---
    git log --oneline %OLD_HEAD%..%NEW_HEAD%
    echo.
    echo [NEXT STEP IN AD23]
    echo   - New designs pick up the updated library automatically.
    echo   - Existing schematics: Tools -^> Update From Libraries...
    echo   - Existing PCBs      : Tools -^> Update From PCB Libraries...
)

echo ============================================================
popd
pause
exit /b 0
