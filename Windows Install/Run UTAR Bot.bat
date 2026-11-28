@echo off
chcp 65001 >nul
set PYTHONUTF8=1

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%bid_timetable_bot_V2.py" (
    cd /d "%SCRIPT_DIR%"
) else (
    cd /d "%SCRIPT_DIR%.."
)

if not exist ".venv\Scripts\python.exe" (
    echo [!] 未检测到 .venv 虚拟环境，请先双击运行 "Install UTAR Bot.bat" 完成一键安装。
    echo [!] Virtual environment ^(.venv^) not found. Please run "Install UTAR Bot.bat" first.
    echo.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" bid_timetable_bot_V2.py
if errorlevel 1 (
    echo.
    echo [!] 程序异常退出（错误码 %errorlevel%）。/ Program exited with error code %errorlevel%.
    pause
)
