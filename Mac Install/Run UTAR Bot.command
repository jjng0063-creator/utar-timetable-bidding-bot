#!/bin/bash

# Start this launcher from Mac Install/ or the project root.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/bid_timetable_bot_V2.py" ]; then
  ROOT_DIR="$SCRIPT_DIR"
else
  ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
fi

cd "$ROOT_DIR" || exit 1

if [ ! -x ".venv/bin/python" ]; then
  echo "[!] 未检测到 .venv 虚拟环境，请先运行 \"Mac Install/Install UTAR Bot.command\" 完成一键安装。"
  echo "[!] Virtual environment (.venv) not found. Please run \"Mac Install/Install UTAR Bot.command\" first."
  read -n 1 -s -r -p "Press any key to close... / 按任意键退出..."
  echo
  exit 1
fi

.venv/bin/python bid_timetable_bot_V2.py
STATUS=$?

if [ "$STATUS" -ne 0 ]; then
  echo
  echo "[!] 程序异常退出（错误码 $STATUS）。/ The bot stopped with an error (code $STATUS)."
  read -n 1 -s -r -p "Press any key to close... / 按任意键退出..."
  echo
fi
