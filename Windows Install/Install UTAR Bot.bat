@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%bid_timetable_bot_V2.py" (
    cd /d "%SCRIPT_DIR%"
) else (
    cd /d "%SCRIPT_DIR%.."
)

echo =================================================================
echo   UTAR 自动选课助手 - Windows 一键安装程序
echo   UTAR Timetable Bot - Windows One-Click Installer
echo =================================================================
echo.

set "PY_CMD="
for %%P in ("py -3.12" "py -3.13" "py -3.11" "py -3.10" "py -3" "python") do (
    call :check_python %%~P
    if defined PY_CMD goto :found_python
)

echo [!] 未检测到 Python 3.8+。
echo     请前往 https://www.python.org/downloads/ 下载安装 Python（建议 3.12），
echo     安装时务必勾选 "Add Python to PATH"。
echo.
echo [!] Python 3.8+ was not found.
echo     Please install Python (3.12 recommended) from https://www.python.org/downloads/
echo     and make sure to check "Add Python to PATH" during installation.
echo.
pause
exit /b 1

:found_python
echo [✓] 检测到 Python / Found Python: %PY_CMD%
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] 正在创建虚拟环境 .venv / Creating virtual environment .venv...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [!] 创建虚拟环境失败 / Failed to create .venv.
        pause
        exit /b 1
    )
) else (
    echo [1/3] 已存在虚拟环境 .venv，继续检查依赖 / Existing .venv found.
)

echo [2/3] 正在安装依赖 / Installing dependencies (selenium, ddddocr)...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [!] 依赖安装失败，请检查网络连接后重试。
    echo [!] Dependency installation failed. Please check your internet connection and retry.
    pause
    exit /b 1
)

echo [3/3] 正在验证环境 / Verifying installed packages...
".venv\Scripts\python.exe" -c "import selenium, ddddocr; print('OK')" >nul 2>&1
if errorlevel 1 (
    echo [!] 环境验证失败，请尝试删除 .venv 后重新运行本安装脚本。
    echo [!] Verification failed. Try deleting .venv and running this installer again.
    pause
    exit /b 1
)

echo.
echo =================================================================
echo [✓] 安装完成！请双击 "Run UTAR Bot.bat" 启动程序。
echo [✓] Setup complete! Double-click "Run UTAR Bot.bat" to launch.
echo =================================================================
echo.
pause
exit /b 0

:check_python
%* -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=%*"
)
exit /b 0
