# 🎓 UTAR 自动选课助手 | UTAR Timetable Bidding Bot (`bid_timetable_bot_V2`)

> *「受够了每次抢课手忙脚乱、争分夺秒了吗？是时候交给自动化——让 UTAR 自动选课助手替你轻松搞定！」*  
> *"Have you had enough of rushing to bid your timetable and fighting against the clock? It's time to move over to automation with the UTAR Timetable Bidding Bot."*

> **面向非 IT 用户的使用手册 / End-User Manuals (No `.md` knowledge needed)**
> - 🌐 [**交互式双语网页手册 `Manuals/User Manual.html`**](Manuals/User%20Manual.html)（双击即可用浏览器打开，支持中文 / English / 双语切换）
> - 📕 [**中文 PDF 手册 `Manuals/User Manual (中文).pdf`**](Manuals/User%20Manual%20(%E4%B8%AD%E6%96%87).pdf)
> - 📘 [**English PDF Manual `Manuals/User Manual (English).pdf`**](Manuals/User%20Manual%20(English).pdf)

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

## ⚠️ 风险声明与免责条款 / Risk Declaration & Disclaimer

### 中文声明
1. **使用风险自担**：本工具按“现状”提供，仅用于学习与个人辅助。因使用本程序导致的任何选课结果（包括抢课失败、落入备选班次、课程时间冲突、或产生额外课程费用等），均由使用者自行承担。
2. **校方政策与账号风险**：使用自动化工具访问 `unitreg` 可能受到学校 IT 或教务规定限制；异常或高频请求可能触发限流、封禁会话或账号风控，请自行评估并谨慎使用。
3. **不保证抢课成功**：受网络延迟、服务器拥堵、网页改版或验证码识别准确率影响，无法保证 100% 抢课成功。**运行结束后请务必在 Chrome 浏览器中人工核对最终已选课程与账单状态。**
4. **本地凭证安全**：学生学号、密码与时间表以明文储存在你本地的 `config.json` 中（仓库与分发压缩包均只包含空白模板 `config.example.json`）。**请妥善保管本地文件，切勿将 `config.json` 发送给他人或上传到公开平台。**
5. **非官方工具声明**：本项目为独立开源工具，与 UTAR（拉曼大学）或 TTAP 官方没有任何隶属、授权或背书关系。

### English Disclaimer
1. **Use at Your Own Risk**: This tool is provided "as is" for personal and educational assistance. You assume full responsibility for all registration outcomes (including missed bids, fallback group picks, timetable clashes, or additional tuition/course fees).
2. **University Policy & Account Risk**: Automated access to `unitreg` may be restricted by university IT or academic regulations. Excessive or abnormal traffic may trigger rate limits, session blocks, or account restrictions; use responsibly at your own discretion.
3. **No Guarantee of Success**: Network latency, portal load, page updates, or captcha OCR inaccuracies can affect execution. **Always manually verify your final registered courses and billing status in Chrome after the script finishes.**
4. **Local Credential Security**: Your Student ID, password, and timetables are stored in plaintext in your local `config.json` (the repository and release ZIPs contain only the empty `config.example.json` template). **Keep `config.json` private and never share or upload it publicly.**
5. **Unofficial Project**: This is an independent open-source tool and is not affiliated with, endorsed by, or supported by UTAR or TTAP.
