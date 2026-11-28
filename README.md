# 🎓 UTAR 自动选课助手 | UTAR Timetable Bidding Bot (`bid_timetable_bot_V2`)

> **面向非 IT 用户的使用手册 / End-User Manuals (No `.md` knowledge needed)**
> - 🌐 [**交互式双语网页手册 `User Manual.html`**](User%20Manual.html)（双击即可用浏览器打开，支持中文 / English / 双语切换）
> - 📕 [**中文 PDF 手册 `User Manual (中文).pdf`**](User%20Manual%20(%E4%B8%AD%E6%96%87).pdf)
> - 📘 [**English PDF Manual `User Manual (English).pdf`**](User%20Manual%20(English).pdf)

全自动完成 UTAR `unitreg` 系统的选课流程 —— 直接导入在 **TTAP** 中规划导出的 `.txt` 时间表，自动识别验证码登录、热门课程优先抢课、自动备用计划、自动对账。  
Automated course bidding assistant for UTAR `unitreg` — import `.txt` timetables exported from **TTAP**, solve login captchas via OCR, bid hot courses first, run backup plans, and reconcile final results.

---

## 🚀 快速开始 / Quick Start

- **Windows (`UTAR-Timetable-Bot-Windows.zip`)**: 解压后双击 `Install UTAR Bot.bat` 完成安装，再双击 `Run UTAR Bot.bat` 启动。
- **macOS (`UTAR-Timetable-Bot-macOS.zip`)**: 解压后右键 → 打开 `Install UTAR Bot.command` 完成安装，再双击 `Run UTAR Bot.command` 启动。

完整图文/步骤说明请直接打开 **`User Manual.html`** 或对应的 **PDF 手册**。

---

## 🛠️ 开发者构建与测试 / Developer Build & Test

1. **重新生成 HTML 与双语 PDF 手册 / Rebuild HTML & PDF manuals**（需本机安装 Chrome 或 Edge）：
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

学生账号、密码与时间表仅储存在本地 `config.json` 中（分发压缩包仅包含空白模板 `config.example.json`，且不含 `.md` 文件）。**请勿将 `config.json` 发送给他人或上传到公开平台。**  
Student IDs, passwords, and timetables are stored locally in `config.json` only (release ZIPs ship with `config.example.json` only). **Never share `config.json` or upload it publicly.**
