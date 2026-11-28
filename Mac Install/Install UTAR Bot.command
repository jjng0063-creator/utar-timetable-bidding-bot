#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/bid_timetable_bot_V2.py" ]; then
  ROOT_DIR="$SCRIPT_DIR"
else
  ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
fi
cd "$ROOT_DIR" || exit 1

echo "================================================================="
echo "  UTAR 自动选课助手 - macOS 一键安装程序"
echo "  UTAR Timetable Bot - macOS One-Click Installer"
echo "================================================================="
echo

CANDIDATES=(
  "/Library/Frameworks/Python.framework/Versions/3.12/bin/python3"
  "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"
  "/opt/homebrew/bin/python3.12"
  "/opt/homebrew/bin/python3.13"
  "/opt/homebrew/bin/python3"
  "/usr/local/bin/python3.12"
  "/usr/local/bin/python3.13"
  "/usr/local/bin/python3"
)

SYS_PY="$(command -v python3 2>/dev/null)"
if [ -n "$SYS_PY" ]; then
  CANDIDATES+=("$SYS_PY")
fi

PY_CMD=""
for cand in "${CANDIDATES[@]}"; do
  if [ -n "$cand" ] && [ -x "$cand" ]; then
    if "$cand" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
      PY_CMD="$cand"
      break
    fi
  fi
done

if [ -z "$PY_CMD" ]; then
  echo "[!] 未检测到 Python 3.8+。"
  echo "    请前往 https://www.python.org/downloads/macos/ 安装 Python 3.12，"
  echo "    或使用 Homebrew 执行：brew install python@3.12"
  echo
  echo "[!] Python 3.8+ was not found."
  echo "    Please install Python 3.12 from https://www.python.org/downloads/macos/"
  echo "    or run: brew install python@3.12"
  echo
  read -n 1 -s -r -p "Press any key to close... / 按任意键退出..."
  echo
  exit 1
fi

echo "[✓] 检测到 Python / Found Python: $PY_CMD"
echo

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/3] 正在创建虚拟环境 .venv / Creating virtual environment .venv..."
  "$PY_CMD" -m venv .venv
  if [ $? -ne 0 ]; then
    echo "[!] 创建虚拟环境失败 / Failed to create .venv."
    read -n 1 -s -r -p "Press any key to close... / 按任意键退出..."
    echo
    exit 1
  fi
else
  echo "[1/3] 已存在虚拟环境 .venv，继续检查依赖 / Existing .venv found."
fi

echo "[2/3] 正在安装依赖 / Installing dependencies (selenium, ddddocr)..."
".venv/bin/python" -m pip install --upgrade pip >/dev/null 2>&1
".venv/bin/python" -m pip install -r requirements.txt
if [ $? -ne 0 ]; then
  echo
  echo "[!] 依赖安装失败，请检查网络连接后重试。"
  echo "[!] Dependency installation failed. Please check your internet connection and retry."
  read -n 1 -s -r -p "Press any key to close... / 按任意键退出..."
  echo
  exit 1
fi

echo "[3/3] 正在验证环境与脚本权限 / Verifying packages & launcher permissions..."
".venv/bin/python" -c "import selenium, ddddocr; print('OK')" >/dev/null 2>&1
if [ $? -ne 0 ]; then
  echo "[!] 环境验证失败，请尝试删除 .venv 后重新运行本安装脚本。"
  echo "[!] Verification failed. Try deleting .venv and running this installer again."
  read -n 1 -s -r -p "Press any key to close... / 按任意键退出..."
  echo
  exit 1
fi

chmod +x "$SCRIPT_DIR/Run UTAR Bot.command" 2>/dev/null

echo
echo "================================================================="
echo "[✓] 安装完成！请双击 \"Run UTAR Bot.command\" 启动程序。"
echo "[✓] Setup complete! Double-click \"Run UTAR Bot.command\" to launch."
echo "================================================================="
echo
read -n 1 -s -r -p "Press any key to close... / 按任意键退出..."
echo
