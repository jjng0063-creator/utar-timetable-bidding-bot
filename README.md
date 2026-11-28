# 🎓 UTAR 自动选课助手 | UTAR Timetable Bidding Bot (`bid_timetable_bot_V2`)

> **面向非 IT 用户的使用手册 / End-User Manuals (No `.md` knowledge needed)**
> - 🌐 [**交互式双语网页手册 `Manuals/User Manual.html`**](Manuals/User%20Manual.html)（双击即可用浏览器打开，支持中文 / English / 双语切换）
> - 📕 [**中文 PDF 手册 `Manuals/User Manual (中文).pdf`**](Manuals/User%20Manual%20(%E4%B8%AD%E6%96%87).pdf)
> - 📘 [**English PDF Manual `Manuals/User Manual (English).pdf`**](Manuals/User%20Manual%20(English).pdf)

全自动完成 UTAR `unitreg` 系统的选课流程 —— 直接导入在 **TTAP** 中规划导出的 `.txt` 时间表，自动识别验证码登录、热门课程优先抢课、自动备用计划、自动对账。  
Automated course bidding assistant for UTAR `unitreg` — import `.txt` timetables exported from **TTAP**, solve login captchas via OCR, bid hot courses first, run backup plans, and reconcile final results.

> 💡 **还没安装 TTAP？/ Need TTAP?** 可前往这里获取 TTAP 排课工具：https://get-ttap.surge.sh/  
> Get the **TTAP** timetable planner app here: https://get-ttap.surge.sh/

---

## 📁 文件夹分类 / Folder Layout

无论你是直接下载 GitHub 源码压缩包（`Code → Download ZIP`），还是下载 Releases 里的分系统压缩包，文件都已按系统分类整理：

```text
├── Windows Install/          # Windows 安装与启动（双击 Install UTAR Bot.bat / Run UTAR Bot.bat）
├── Mac Install/              # macOS 安装与启动（右键打开 Install UTAR Bot.command / Run UTAR Bot.command）
├── Manuals/                  # 双语网页手册 (HTML) 与 中/英文 PDF 手册
├── bid_timetable_bot_V2.py   # 主程序
├── requirements.txt          # Python 依赖
└── config.example.json       # 空配置模板（本地运行后自动生成 config.json）
```

---

## 🚀 快速开始 / Quick Start

- **Windows**: 打开 **`Windows Install`** 文件夹 → 双击 `Install UTAR Bot.bat` 完成安装 → 之后双击 `Run UTAR Bot.bat` 启动。
- **macOS**: 打开 **`Mac Install`** 文件夹 → 右键 → 打开 `Install UTAR Bot.command` 完成安装 → 之后双击 `Run UTAR Bot.command` 启动。

完整图文/步骤说明请直接打开 **`Manuals/User Manual.html`** 或对应的 **PDF 手册**。

---

## 🛠️ 开发者构建与测试 / Developer Build & Test

1. **重新生成 HTML 与双语 PDF 手册 / Rebuild HTML & PDF manuals**（输出至 `Manuals/`，需本机安装 Chrome 或 Edge）：
   ```bash
   python build_manuals.py
   ```
2. **生成 Windows 与 macOS 安装包 / Build both OS release ZIPs**：
   ```bash
   python build_packages.py
   ```
   输出路径 / Output in `dist/`:
   - `dist/UTAR-Timetable-Bot-Windows.zip`
   - `dist/UTAR-Timetable-Bot-macOS.zip`
3. **运行单元测试 / Run unit tests**：
   ```bash
   .venv\Scripts\python.exe -m unittest discover -s tests -v
   ```

---

## ⚠️ 隐私提醒 / Privacy Notice

学生账号、密码与时间表仅储存在本地 `config.json` 中（仓库与分发压缩包均只包含空白模板 `config.example.json`）。**请勿将 `config.json` 发送给他人或上传到公开平台。**  
Student IDs, passwords, and timetables are stored locally in `config.json` only (repo and release ZIPs ship with `config.example.json` only). **Never share `config.json` or upload it publicly.**
