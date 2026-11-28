import os
import pathlib
import shutil
import subprocess
import tempfile

BASE_DIR = pathlib.Path(__file__).resolve().parent

HTML_MANUAL_NAME = "User Manual.html"
ZH_PDF_NAME = "User Manual (中文).pdf"
EN_PDF_NAME = "User Manual (English).pdf"

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def find_browser() -> str | None:
    """Locate an installed Chromium-based browser for headless PDF export."""
    for path in BROWSER_CANDIDATES:
        if pathlib.Path(path).is_file():
            return path
    for cmd in ("google-chrome", "chromium", "chromium-browser", "msedge", "chrome"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def render_manual_html() -> str:
    """Return the self-contained offline bilingual HTML manual."""
    return r"""<!DOCTYPE html>
<html lang="zh-Hans">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>UTAR Timetable Bidding Bot — User Manual / 使用手册</title>
  <style>
    :root {
      --bg: #f4f7fb;
      --card: #ffffff;
      --text: #1e293b;
      --muted: #475569;
      --border: #e2e8f0;
      --primary: #1d4ed8;
      --primary-soft: #eff6ff;
      --accent: #ea580c;
      --accent-soft: #fff7ed;
      --danger: #b91c1c;
      --danger-soft: #fef2f2;
      --success: #15803d;
      --success-soft: #f0fdf4;
      --code-bg: #0f172a;
      --code-fg: #f8fafc;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "Microsoft YaHei", "PingFang SC", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      line-height: 1.65;
      font-size: 15px;
    }

    body.mode-zh .lang-en { display: none !important; }
    body.mode-en .lang-zh { display: none !important; }
    body.mode-both .lang-en.block {
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px dashed #cbd5e1;
    }
    body.print-mode { background: #ffffff; }
    body.print-mode .toolbar { display: none !important; }

    .toolbar {
      position: sticky;
      top: 0;
      z-index: 100;
      background: rgba(255, 255, 255, 0.95);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
      padding: 10px 20px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }

    .toolbar-title {
      font-weight: 700;
      font-size: 14px;
      color: var(--primary);
    }

    .toolbar-actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }

    .btn {
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--text);
      padding: 6px 14px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .btn:hover {
      border-color: var(--primary);
      color: var(--primary);
    }

    .btn.active {
      background: var(--primary);
      border-color: var(--primary);
      color: #ffffff;
    }

    .container {
      max-width: 920px;
      margin: 24px auto 48px;
      padding: 0 18px;
    }

    .hero {
      background: linear-gradient(135deg, #1e3a8a, #2563eb);
      color: #ffffff;
      border-radius: 16px;
      padding: 28px 30px;
      margin-bottom: 20px;
      box-shadow: 0 10px 25px rgba(37, 99, 235, 0.16);
    }

    .hero h1 {
      margin: 0 0 8px;
      font-size: 26px;
      line-height: 1.3;
    }

    .hero p {
      margin: 0;
      opacity: 0.94;
      font-size: 15px;
    }

    .hero .hero-quote {
      margin-top: 8px;
      padding: 10px 14px;
      background: rgba(255, 255, 255, 0.12);
      border-left: 3px solid rgba(255, 255, 255, 0.75);
      border-radius: 6px;
      font-style: italic;
      font-size: 15.5px;
      line-height: 1.55;
    }

    .pill-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 14px;
    }

    .pill {
      background: rgba(255, 255, 255, 0.16);
      border: 1px solid rgba(255, 255, 255, 0.28);
      border-radius: 999px;
      padding: 3px 12px;
      font-size: 12px;
      font-weight: 600;
    }

    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 22px 26px;
      margin-bottom: 18px;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
      break-inside: avoid;
    }

    h2 {
      margin: 0 0 14px;
      font-size: 19px;
      color: #0f172a;
      display: flex;
      align-items: center;
      gap: 10px;
      border-bottom: 2px solid var(--primary-soft);
      padding-bottom: 8px;
    }

    h3 {
      margin: 16px 0 8px;
      font-size: 16px;
      color: var(--primary);
    }

    p { margin: 8px 0; }

    a {
      color: var(--primary);
      font-weight: 600;
      text-decoration: underline;
    }

    ul, ol {
      margin: 8px 0 8px 20px;
      padding: 0;
    }

    li { margin: 5px 0; }

    .grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 14px;
      margin-top: 10px;
    }

    .subcard {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
      background: #f8fafc;
      break-inside: avoid;
    }

    .subcard h4 {
      margin: 0 0 8px;
      font-size: 15px;
      color: #0f172a;
    }

    .callout {
      border-radius: 10px;
      padding: 13px 16px;
      margin: 12px 0;
      border-left: 4px solid;
      break-inside: avoid;
    }

    .callout-info {
      background: var(--primary-soft);
      border-color: var(--primary);
    }

    .callout-warn {
      background: var(--accent-soft);
      border-color: var(--accent);
    }

    .callout-danger {
      background: var(--danger-soft);
      border-color: var(--danger);
    }

    .callout-success {
      background: var(--success-soft);
      border-color: var(--success);
    }

    code {
      font-family: Consolas, "SFMono-Regular", Menlo, Monaco, monospace;
      background: #e2e8f0;
      color: #0f172a;
      padding: 2px 6px;
      border-radius: 5px;
      font-size: 0.9em;
    }

    pre {
      background: var(--code-bg);
      color: var(--code-fg);
      padding: 14px 16px;
      border-radius: 10px;
      overflow-x: auto;
      font-family: Consolas, "SFMono-Regular", Menlo, Monaco, monospace;
      font-size: 13px;
      line-height: 1.5;
      margin: 10px 0;
      break-inside: avoid;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      margin: 10px 0;
      font-size: 14px;
      break-inside: avoid;
    }

    th, td {
      border: 1px solid var(--border);
      padding: 9px 12px;
      text-align: left;
      vertical-align: top;
    }

    th {
      background: #f1f5f9;
      font-weight: 700;
    }

    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 700;
      font-family: Consolas, monospace;
    }

    .badge-hot { background: #ffedd5; color: #c2410c; }
    .badge-ok { background: #dcfce7; color: #166534; }
    .badge-warn { background: #fef3c7; color: #92400e; }
    .badge-err { background: #fee2e2; color: #991b1b; }

    .step-num {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      background: var(--primary);
      color: #ffffff;
      font-size: 13px;
      font-weight: 700;
      flex-shrink: 0;
    }

    .faq-q {
      font-weight: 700;
      color: #0f172a;
      margin-top: 12px;
    }

    @page {
      size: A4;
      margin: 14mm;
    }

    @media print {
      body { background: #ffffff; font-size: 13.5px; }
      .toolbar { display: none !important; }
      .container { margin: 0; padding: 0; max-width: 100%; }
      .hero { box-shadow: none; }
      .card { box-shadow: none; border-color: #cbd5e1; }
    }
  </style>
</head>
<body class="mode-zh">
  <div class="toolbar">
    <div class="toolbar-title">
      🎓 UTAR Timetable Bidding Bot · 使用手册 / User Manual
    </div>
    <div class="toolbar-actions">
      <button id="btn-zh" class="btn active" onclick="setLang('zh')">中文</button>
      <button id="btn-en" class="btn" onclick="setLang('en')">English</button>
      <button id="btn-both" class="btn" onclick="setLang('both')">双语 / Both</button>
      <button class="btn" onclick="window.print()">🖨️ 打印 / Print</button>
    </div>
  </div>

  <div class="container">
    <header class="hero">
      <h1>
        <span class="lang-zh">🎓 UTAR 自动选课助手 — 使用与安装手册</span>
        <span class="lang-en">🎓 UTAR Timetable Bidding Bot — User &amp; Setup Manual</span>
      </h1>
      <p class="hero-quote lang-zh">「受够了每次抢课手忙脚乱、争分夺秒了吗？是时候交给自动化——让 UTAR 自动选课助手替你轻松搞定！」</p>
      <p class="hero-quote lang-en block">"Have you had enough of rushing to bid your timetable and fighting against the clock? It's time to move over to automation with the UTAR Timetable Bidding Bot."</p>
      <div class="pill-row">
        <span class="pill">Windows &amp; macOS</span>
        <span class="pill">🔥 Hot-Course Priority / 热门课程优先</span>
        <span class="pill">🛡️ Local config.json Only</span>
        <span class="pill">🤖 Auto Captcha OCR</span>
      </div>
    </header>

    <!-- Section 1: Overview & Requirements -->
    <section class="card">
      <h2>
        <span class="step-num">1</span>
        <span class="lang-zh">软件功能与电脑要求</span>
        <span class="lang-en">Overview &amp; System Requirements</span>
      </h2>
      <div class="lang-zh">
        <p>本工具通过 Google Chrome 自动打开 UTAR 选课系统（<code>unitreg.utar.edu.my</code>），直接读取你在 <strong>TTAP</strong>（排课规划工具）中导出生成的 <code>.txt</code> 时间表并自动完成抢课：</p>
        <ul>
          <li><strong>自动识别验证码登录</strong>：无需手动输入验证码，密码错误会提示重输，浏览器自动保持登录。</li>
          <li><strong>热门课程优先级（新功能）</strong>：可设置 <code>P1</code>、<code>P2</code>… 优先级或一键置顶，最抢手的课程永远最先提交。</li>
          <li><strong>未开放倒计时 &amp; 自动轮询</strong>：系统未开放时自动倒计时；时间一到自动刷新 30 秒并在会话过期时自动重登。</li>
          <li><strong>备用时间表与防冲突策略</strong>：主时间表未抢全时可自动切换备用时间表；满员时默认仅挑同天同时段组别。</li>
          <li><strong>对账报告</strong>：结束时自动核对 <code>Pending for Billing</code> 列表，清晰列出成功、变动或缺失的课程。</li>
        </ul>
      </div>
      <div class="lang-en block">
        <p>This tool controls Google Chrome to automate course bidding on <code>unitreg.utar.edu.my</code> using the <code>.txt</code> timetable exported from the <strong>TTAP</strong> timetable planner app:</p>
        <ul>
          <li><strong>Auto-Login with Captcha OCR</strong>: Solves login captchas automatically in memory with bounded retries.</li>
          <li><strong>Hot-Course Priority (New)</strong>: Assign <code>P1</code>, <code>P2</code>, … or quick-top competitive courses so hard-to-get subjects are bid first.</li>
          <li><strong>Countdown &amp; Opening Poll</strong>: Waits until opening time, polls for 30 seconds at launch, and automatically re-logs in if the session expires.</li>
          <li><strong>Backup Plan &amp; Clash-Safe Fallback</strong>: Runs a backup timetable when needed; defaults to same-day/same-time fallback slots when full.</li>
          <li><strong>Final Reconciliation Report</strong>: Compares your targets against <code>Pending for Billing</code> and highlights any changes or missing groups.</li>
        </ul>
      </div>

      <table>
        <thead>
          <tr>
            <th><span class="lang-zh">项目</span><span class="lang-en">Requirement</span></th>
            <th><span class="lang-zh">要求说明</span><span class="lang-en">Details</span></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Google Chrome</strong></td>
            <td>
              <span class="lang-zh">需安装最新版 Chrome 浏览器（驱动由程序自动匹配，无需单独下载 ChromeDriver）。</span>
              <span class="lang-en">Latest Google Chrome installed (ChromeDriver is managed automatically by Selenium Manager).</span>
            </td>
          </tr>
          <tr>
            <td><strong>Python 3.8+</strong></td>
            <td>
              <span class="lang-zh">推荐安装 <strong>Python 3.12</strong>。Windows 安装时务必勾选 <strong>"Add Python to PATH"</strong>。</span>
              <span class="lang-en"><strong>Python 3.12</strong> recommended. On Windows, tick <strong>"Add Python to PATH"</strong> during installation.</span>
            </td>
          </tr>
          <tr>
            <td><strong><span class="lang-zh">网络环境</span><span class="lang-en">Internet</span></strong></td>
            <td>
              <span class="lang-zh">首次安装与抢课时需要稳定的网络连接。</span>
              <span class="lang-en">Stable connection required for first-time setup and live bidding.</span>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Section 2: Installation -->
    <section class="card">
      <h2>
        <span class="step-num">2</span>
        <span class="lang-zh">一键安装与启动步骤（Windows / macOS）</span>
        <span class="lang-en">One-Click Installation &amp; Launch (Windows / macOS)</span>
      </h2>

      <div class="grid-2">
        <div class="subcard">
          <h4>🪟 Windows 用户（<code>Windows Install</code> 文件夹）</h4>
          <ol class="lang-zh">
            <li>先安装 <strong>Google Chrome</strong> 与 <strong>Python 3.12</strong>（安装 Python 时勾选 <code>Add Python to PATH</code>）。</li>
            <li>把压缩包<strong>全部解压</strong>到普通英文文件夹（例如 <code>D:\UTAR-Bot</code>，不要直接留在压缩包里运行）。</li>
            <li>首次使用：打开 <strong><code>Windows Install</code></strong> 文件夹，双击 <strong><code>Install UTAR Bot.bat</code></strong>，等待出现 <code>[✓] 安装完成！</code>。</li>
            <li>以后每次启动：打开 <strong><code>Windows Install</code></strong> 文件夹，双击 <strong><code>Run UTAR Bot.bat</code></strong>。</li>
          </ol>
          <ol class="lang-en">
            <li>Install <strong>Google Chrome</strong> and <strong>Python 3.12</strong> (check <code>Add Python to PATH</code> in the Python installer).</li>
            <li><strong>Extract all files</strong> from the ZIP into a simple folder (e.g., <code>D:\UTAR-Bot</code>). Do not run inside the ZIP viewer.</li>
            <li>First-time setup: open the <strong><code>Windows Install</code></strong> folder, double-click <strong><code>Install UTAR Bot.bat</code></strong>, and wait for <code>[✓] Setup complete!</code>.</li>
            <li>To run the bot anytime: open <strong><code>Windows Install</code></strong> and double-click <strong><code>Run UTAR Bot.bat</code></strong>.</li>
          </ol>
        </div>

        <div class="subcard">
          <h4>🍎 macOS 用户（<code>Mac Install</code> 文件夹）</h4>
          <ol class="lang-zh">
            <li>确认已安装 <strong>Google Chrome</strong> 与 <strong>Python 3.12</strong>（官网下载或 <code>brew install python@3.12</code>）。</li>
            <li>双击解压压缩包，打开解压后的文件夹。</li>
            <li>首次使用：打开 <strong><code>Mac Install</code></strong> 文件夹，<strong>右键点击 <code>Install UTAR Bot.command</code> → 选择“打开”</strong>（若弹出安全提示，见下方处理方法），等待出现 <code>[✓] 安装完成！</code>。</li>
            <li>以后每次启动：打开 <strong><code>Mac Install</code></strong> 文件夹，双击 <strong><code>Run UTAR Bot.command</code></strong>。</li>
          </ol>
          <ol class="lang-en">
            <li>Ensure <strong>Google Chrome</strong> and <strong>Python 3.12</strong> are installed (python.org installer or <code>brew install python@3.12</code>).</li>
            <li>Double-click the ZIP to extract it and open the folder.</li>
            <li>First-time setup: open the <strong><code>Mac Install</code></strong> folder, <strong>Right-click <code>Install UTAR Bot.command</code> → Open</strong> (see Gatekeeper tip below if macOS warns), and wait for <code>[✓] Setup complete!</code>.</li>
            <li>To run the bot anytime: open <strong><code>Mac Install</code></strong> and double-click <strong><code>Run UTAR Bot.command</code></strong>.</li>
          </ol>
        </div>
      </div>

      <div class="callout callout-warn">
        <div class="lang-zh">
          <strong>macOS 若提示“无法验证开发者 / 无法打开”怎么办？</strong><br />
          方法一：打开 <strong>系统设置 → 隐私与安全性</strong>，在页面下方点击 <strong>“仍要打开”</strong>。<br />
          方法二：打开“终端（Terminal）”，输入 <code>cd </code> 后把解压后的主文件夹拖进终端回车，再运行：<br />
          <code>xattr -dr com.apple.quarantine . &amp;&amp; chmod +x "Mac Install"/*.command &amp;&amp; ./"Mac Install/Install UTAR Bot.command"</code>
        </div>
        <div class="lang-en block">
          <strong>macOS Gatekeeper "Unidentified Developer" Prompt?</strong><br />
          Option A: Open <strong>System Settings → Privacy &amp; Security</strong> and click <strong>Open Anyway</strong>.<br />
          Option B: Open <strong>Terminal</strong>, <code>cd</code> into the extracted root folder, and run:<br />
          <code>xattr -dr com.apple.quarantine . &amp;&amp; chmod +x "Mac Install"/*.command &amp;&amp; ./"Mac Install/Install UTAR Bot.command"</code>
        </div>
      </div>
    </section>

    <!-- Section 3: Timetable format -->
    <section class="card">
      <h2>
        <span class="step-num">3</span>
        <span class="lang-zh">从 TTAP 导出时间表 <code>.txt</code> 文件</span>
        <span class="lang-en">Exporting Your Timetable <code>.txt</code> File from TTAP</span>
      </h2>
      <div class="lang-zh">
        <p>先使用学生常用的 <strong>TTAP</strong>（Timetable Arrangement &amp; Planning）应用排好理想课表，然后直接从 TTAP <strong>导出为 <code>.txt</code> 文本文件</strong>即可导入本程序，<strong>无需自己手写或修改格式</strong>（<code>L</code>=Lecture，<code>T</code>=Tutorial，<code>P</code>=Practical，不需要的组别为 <code>-</code>）。</p>
        <p>如果你有第二套备选方案，也可以在 TTAP 里排好并再导出第二个 <code>.txt</code> 文件作为「备用时间表」。</p>
      </div>
      <div class="lang-en block">
        <p>Plan your ideal timetable in the <strong>TTAP</strong> app first, then <strong>export it directly as a <code>.txt</code> file</strong> and import it into this bot — <strong>no manual editing required</strong> (<code>L</code>=Lecture, <code>T</code>=Tutorial, <code>P</code>=Practical; <code>-</code> means not required).</p>
        <p>If you have a second-choice plan, you can also arrange and export a second <code>.txt</code> file from TTAP as your <strong>Backup Timetable</strong>.</p>
      </div>
      <div class="callout callout-info">
        <div class="lang-zh">
          <strong>💡 提示：在哪里获取 TTAP？</strong><br />
          前往 <a href="https://get-ttap.surge.sh/" target="_blank" rel="noopener noreferrer">https://get-ttap.surge.sh/</a> 下载或打开 TTAP 排课工具，排好课程后导出为 <code>.txt</code> 文件即可使用。
        </div>
        <div class="lang-en block">
          <strong>💡 Tip: Where to get TTAP?</strong><br />
          Get the TTAP timetable planning app at <a href="https://get-ttap.surge.sh/" target="_blank" rel="noopener noreferrer">https://get-ttap.surge.sh/</a>, arrange your ideal timetable there, and export it as a <code>.txt</code> file.
        </div>
      </div>
      <pre>NOTE:
    The subjects below are ordered by their slots scarcity (a.k.a rareness).
    So, you should bid the TOPMOST subject first.

UCCD2044
Object-oriented Programming Practices
    L(1) - LDK5 [Physical]
    -
    P(3) - N011A (Lab) [Physical]

UAMG1043
Interpersonal Communication
    L(2) - EDK1 [Physical]
    T(7) - N103 [Physical]
    -</pre>
    </section>

    <!-- Section 4: Step-by-step usage -->
    <section class="card">
      <h2>
        <span class="step-num">4</span>
        <span class="lang-zh">使用流程指南</span>
        <span class="lang-en">Step-by-Step Usage Guide</span>
      </h2>

      <h3>
        <span class="lang-zh">4.1 学生账号管理</span>
        <span class="lang-en">4.1 Student Account Menu</span>
      </h3>
      <p class="lang-zh">程序启动后先进入账号页面：输入数字编号可直接选用账号；输入 <code>A</code> 新增账号（密码输入时屏幕上不会显示，属正常保护）；输入 <code>U</code> 修改账号密码；输入 <code>D</code> 删除账号；输入 <code>Q</code> 退出。</p>
      <p class="lang-en block">On launch, choose an account number to continue, or enter <code>A</code> to add an account (password typing is hidden for security), <code>U</code> to update, <code>D</code> to delete, or <code>Q</code> to quit.</p>

      <h3>
        <span class="lang-zh">4.2 初始配置菜单（选项 1–7）</span>
        <span class="lang-en">4.2 Main Configuration Menu (Options 1–7)</span>
      </h3>
      <table>
        <thead>
          <tr>
            <th style="width: 90px;"><span class="lang-zh">选项</span><span class="lang-en">Option</span></th>
            <th><span class="lang-zh">作用说明</span><span class="lang-en">What It Does</span></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>[1]</code></td>
            <td><span class="lang-zh">导入从 <strong>TTAP</strong> 导出的主时间表 <code>.txt</code>（可将文件直接拖进黑框窗口，按回车即可）。</span><span class="lang-en">Import a primary <code>.txt</code> timetable exported from <strong>TTAP</strong> (drag and drop the file into the window and press Enter).</span></td>
          </tr>
          <tr>
            <td><code>[2]</code></td>
            <td><span class="lang-zh">直接沿用已保存的时间表，并<strong>立即启动浏览器开始登录抢课</strong>。</span><span class="lang-en">Use the saved timetable and <strong>launch Chrome to start login &amp; bidding</strong>.</span></td>
          </tr>
          <tr>
            <td><code>[3]</code></td>
            <td><span class="lang-zh">导入或更新来自 <strong>TTAP</strong> 的<strong>备用时间表</strong>（当主时间表有课没抢到时使用）。</span><span class="lang-en">Import or update your <strong>backup timetable</strong> exported from <strong>TTAP</strong> (used if primary courses fail).</span></td>
          </tr>
          <tr>
            <td><code>[4]</code></td>
            <td><span class="lang-zh"><strong>设置热门课程抢课优先级</strong>（详见下一节 4.3）。</span><span class="lang-en"><strong>Set Hot-Course Priorities</strong> (see Section 4.3 below).</span></td>
          </tr>
          <tr>
            <td><code>[5]</code></td>
            <td><span class="lang-zh">切换「自动启用备用计划」开关（开启 / 关闭）。</span><span class="lang-en">Toggle "Auto-apply backup plan" ON or OFF.</span></td>
          </tr>
          <tr>
            <td><code>[6]</code></td>
            <td><span class="lang-zh">切换「备用组别策略」：<strong>仅同天同时段</strong>（推荐，不会撞课）或 <strong>允许任意时段</strong>。</span><span class="lang-en">Toggle fallback slot policy: <strong>Same Day &amp; Time Only</strong> (recommended) vs <strong>Allow Any Slot</strong>.</span></td>
          </tr>
          <tr>
            <td><code>[7]</code></td>
            <td><span class="lang-zh">退出程序。</span><span class="lang-en">Exit the program.</span></td>
          </tr>
        </tbody>
      </table>

      <h3>
        <span class="lang-zh">4.3 热门课程抢课优先级（让最难抢的课排在最前面）</span>
        <span class="lang-en">4.3 Hot-Course Priority (Bid Hard-to-Get Courses First)</span>
      </h3>
      <div class="callout callout-info">
        <div class="lang-zh">
          TTAP 默认会按班位稀缺度排序；如果你想自己指定某门热门课<strong>最先抢</strong>，无需改动 TTAP 导出的 <code>.txt</code> 文件。导入时间表后程序会询问是否设置优先级，也可随时在主菜单输入 <code>4</code> 进入设置：
          <ul>
            <li><strong>单门设置</strong>：输入课程前面的编号，再输入数字（<code>1</code> = 最优先，<code>2</code> = 第二优先，输入 <code>0</code> = 取消优先级）。</li>
            <li><strong>快速置顶 <code>[T]</code></strong>：一次性按顺序输入多门热门课编号（例如输入 <code>4 3</code>），程序会自动把第 4 门设为 <span class="badge badge-hot">🔥 P1</span>、第 3 门设为 <span class="badge badge-hot">🔥 P2</span>。</li>
            <li><strong>恢复默认 <code>[C]</code></strong>：清空所有优先级，恢复 TTAP <code>.txt</code> 文件的原始顺序。</li>
          </ul>
          优先级会同时保存并应用到主时间表和备用时间表，同优先级或未设置优先级的课程会保持原来顺序。
        </div>
        <div class="lang-en block">
          TTAP orders subjects by slot scarcity by default, but if you want a specific competitive course bid <strong>first</strong>, you do not need to edit your exported TTAP <code>.txt</code> file. Set priorities right after import or anytime via menu option <code>4</code>:
          <ul>
            <li><strong>Single Course</strong>: Enter the course number, then enter a rank (<code>1</code> = bid first, <code>2</code> = bid second, <code>0</code> = remove priority).</li>
            <li><strong>Quick Top <code>[T]</code></strong>: Enter multiple course numbers in desired order (e.g., <code>4 3</code>) to assign <span class="badge badge-hot">🔥 P1</span> and <span class="badge badge-hot">🔥 P2</span> in one step.</li>
            <li><strong>Clear All <code>[C]</code></strong>: Reset all custom priorities back to the original TTAP <code>.txt</code> order.</li>
          </ul>
          Priorities are saved to <code>config.json</code> and apply to both your primary and backup timetables.
        </div>
      </div>

      <pre>  1. [🔥 P1]  UAMG1043  Interpersonal Communication   →  L(2)  T(7)
  2. [🔥 P2]  UBMM1011  Sun Zi's Art Of War           →  L(2)
  3. [  默认]  MPU34182  Massive Open Online Course    →  L(1)</pre>

      <h3>
        <span class="lang-zh">4.4 自动抢课与最终对账报告</span>
        <span class="lang-en">4.4 Automated Bidding &amp; Reconciliation Report</span>
      </h3>
      <p class="lang-zh">如果选课系统还没开放，选择 <code>[1]</code> 自动倒计时；时间到后会自动轮询 30 秒并在抢课完成后生成对账报告。程序结束后 <strong>Chrome 浏览器会保持打开</strong>，请直接在浏览器里最后核对一次账单与课表。</p>
      <p class="lang-en block">If registration is not open yet, choose <code>[1]</code> to start the countdown. Once open, the bot bids in priority order and prints a reconciliation report. <strong>Chrome stays open</strong> at the end so you can verify everything on the portal.</p>
      <table>
        <thead>
          <tr>
            <th style="width: 110px;"><span class="lang-zh">报告标记</span><span class="lang-en">Tag</span></th>
            <th><span class="lang-zh">含义</span><span class="lang-en">Meaning</span></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><span class="badge badge-ok">🎉 完美</span></td>
            <td><span class="lang-zh">所有课程均按你指定的目标组别成功抢到。</span><span class="lang-en">All courses and target groups registered successfully.</span></td>
          </tr>
          <tr>
            <td><span class="badge badge-warn">[变动]</span></td>
            <td><span class="lang-zh">目标组别满员，已自动为你抢到备选组别。</span><span class="lang-en">Target group was full; a fallback group was registered instead.</span></td>
          </tr>
          <tr>
            <td><span class="badge badge-warn">[缺失]</span></td>
            <td><span class="lang-zh">课程有部分组别（如 T 或 P）未能成功注册。</span><span class="lang-en">One or more required group types (L/P/T) were not registered.</span></td>
          </tr>
          <tr>
            <td><span class="badge badge-err">[失败]</span></td>
            <td><span class="lang-zh">该课程未出现在 Pending for Billing 列表中。</span><span class="lang-en">Course did not appear in Pending for Billing.</span></td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Section 5: Risk Declaration, Privacy & FAQ -->
    <section class="card">
      <h2>
        <span class="step-num">5</span>
        <span class="lang-zh">风险声明、隐私安全与常见问题 FAQ</span>
        <span class="lang-en">Risk Declaration, Privacy &amp; FAQ</span>
      </h2>

      <div class="callout callout-danger">
        <div class="lang-zh">
          <strong>⚠️ 风险声明与免责条款（使用前必读）</strong>
          <ul>
            <li><strong>使用风险自担</strong>：本工具按“现状”提供，仅作个人辅助与学习用途；抢课失败、落入备选组别、课表冲突或额外费用等一切后果均由使用者自行承担。</li>
            <li><strong>校方政策与账号风险</strong>：自动化访问 <code>unitreg</code> 可能受校方 IT 或教务规定限制，异常/高频访问可能导致限流或账号受限，请谨慎使用。</li>
            <li><strong>不保证抢课成功</strong>：网络延迟、服务器拥堵、页面改版或验证码识别误差均可能影响结果；<strong>完成后请务必在 Chrome 中人工核对最终课表与账单</strong>。</li>
            <li><strong>本地凭证安全</strong>：学号与密码明文保存在本地 <code>config.json</code> 中（安装包仅含空白模板 <code>config.example.json</code>）。<strong>绝对不要把 <code>config.json</code> 发给别人或上传到网上！</strong></li>
            <li><strong>非官方声明</strong>：本工具为独立开源项目，与 UTAR 及 TTAP 官方无任何隶属或授权关系。</li>
          </ul>
        </div>
        <div class="lang-en block">
          <strong>⚠️ Risk Declaration &amp; Disclaimer (Read Before Use)</strong>
          <ul>
            <li><strong>Use at Your Own Risk</strong>: Provided "as is" for personal assistance and educational use. You assume full responsibility for all registration outcomes, including failed bids, fallback slot picks, clashes, or extra fees.</li>
            <li><strong>University Policy &amp; Account Risk</strong>: Automated access to <code>unitreg</code> may be restricted by university IT/academic policies; excessive or abnormal requests may cause rate-limiting or account blocks. Use responsibly.</li>
            <li><strong>No Guarantee</strong>: Network latency, server congestion, portal changes, or OCR errors can cause failures. <strong>Always verify your final registered subjects and billing manually in Chrome afterward.</strong></li>
            <li><strong>Local Credential Security</strong>: Student IDs and passwords are stored in plaintext in your local <code>config.json</code> (release ZIPs only contain the empty <code>config.example.json</code>). <strong>Never share <code>config.json</code> or upload it online!</strong></li>
            <li><strong>Unofficial Tool</strong>: Independent open-source project not affiliated with or endorsed by UTAR or TTAP.</li>
          </ul>
        </div>
      </div>

      <div class="faq-q">
        <span class="lang-zh">Q1：Windows 安装提示“未检测到 Python”？</span>
        <span class="lang-en">Q1: Windows installer says Python 3.8+ was not found?</span>
      </div>
      <p class="lang-zh">请前往 python.org 安装 Python 3.12，并在安装界面最底部勾选 <code>Add Python to PATH</code>，完成后再双击 <code>Install UTAR Bot.bat</code>。</p>
      <p class="lang-en block">Install Python 3.12 from python.org, make sure <code>Add Python to PATH</code> is checked, then re-run <code>Install UTAR Bot.bat</code>.</p>

      <div class="faq-q">
        <span class="lang-zh">Q2：拖入 <code>.txt</code> 文件后提示找不到路径怎么办？</span>
        <span class="lang-en">Q2: Dragging a <code>.txt</code> file says file not found?</span>
      </div>
      <p class="lang-zh">可直接右键文件复制路径并粘贴到窗口里按回车（程序会自动去除引号和多余转义空格）。</p>
      <p class="lang-en block">Copy the full file path and paste it into the window (quotes and escaped spaces are cleaned automatically).</p>

      <div class="faq-q">
        <span class="lang-zh">Q3：连续登录 15 次失败怎么办？</span>
        <span class="lang-en">Q3: What happens if captcha login fails 15 times?</span>
      </div>
      <p class="lang-zh">程序会暂停并让你选择 <code>[1] 继续再试一轮</code>、<code>[2] 重新输入账号密码</code> 或 <code>[3] 退出</code>，不会无限卡死。</p>
      <p class="lang-en block">The bot pauses and lets you choose <code>[1]</code> retry another batch, <code>[2]</code> re-enter credentials, or <code>[3]</code> exit.</p>
    </section>
  </div>

  <script>
    function setLang(mode) {
      document.body.classList.remove("mode-zh", "mode-en", "mode-both");
      document.body.classList.add("mode-" + mode);
      document.getElementById("btn-zh").classList.toggle("active", mode === "zh");
      document.getElementById("btn-en").classList.toggle("active", mode === "en");
      document.getElementById("btn-both").classList.toggle("active", mode === "both");
    }
  </script>
</body>
</html>
"""


def _export_pdf(html_text: str, mode_class: str, target_pdf: pathlib.Path, browser: str) -> None:
    """Render html_text in mode_class via headless browser to target_pdf."""
    rendered = html_text.replace('<body class="mode-zh">', f'<body class="{mode_class} print-mode">', 1)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir)
        tmp_html = tmp_path / "manual.html"
        tmp_pdf = tmp_path / "manual.pdf"
        tmp_html.write_text(rendered, encoding="utf-8")

        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={tmp_pdf}",
            tmp_html.as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0 or not tmp_pdf.is_file():
            raise RuntimeError(
                f"Headless PDF export failed (code {result.returncode}): {result.stderr or result.stdout}"
            )
        pdf_bytes = tmp_pdf.read_bytes()
        if not pdf_bytes.startswith(b"%PDF-") or len(pdf_bytes) < 5000:
            raise RuntimeError(f"Generated PDF is invalid or unexpectedly small: {len(pdf_bytes)} bytes")

        target_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tmp_pdf, target_pdf)


def build_all_manuals(output_dir: os.PathLike | str = BASE_DIR / "Manuals") -> dict[str, pathlib.Path]:
    """Generate User Manual.html plus Chinese and English PDF manuals."""
    out = pathlib.Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    html_text = render_manual_html()
    html_path = out / HTML_MANUAL_NAME
    html_path.write_text(html_text, encoding="utf-8")

    browser = find_browser()
    if not browser:
        raise RuntimeError("No Chrome or Edge executable found for PDF generation.")

    zh_pdf_path = out / ZH_PDF_NAME
    en_pdf_path = out / EN_PDF_NAME
    _export_pdf(html_text, "mode-zh", zh_pdf_path, browser)
    _export_pdf(html_text, "mode-en", en_pdf_path, browser)

    return {
        "html": html_path,
        "pdf_zh": zh_pdf_path,
        "pdf_en": en_pdf_path,
    }


def main():
    outputs = build_all_manuals()
    for label, path in outputs.items():
        size_kb = path.stat().st_size / 1024
        print(f"[{label}] {path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
