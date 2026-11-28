import copy
import getpass
import json
import os
import re
import sys
import time
from datetime import datetime

from selenium import webdriver
from selenium.common.exceptions import (
    NoAlertPresentException,
    NoSuchElementException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# ============================================================
# --- 1. 核心配置与持久化 ---
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

LOGIN_URL = "https://unitreg.utar.edu.my/portal/courseRegStu/login.jsp"
REG_URL = "https://unitreg.utar.edu.my/portal/courseRegStu/registration/studentRegistrationSurvey.jsp"
MAX_LOGIN_ATTEMPTS = 15

DEFAULT_CONFIG = {
    "accounts": [],
    "raw_timetable": "",
    "raw_backup_timetable": "",
    "auto_apply_backup": True,
    "fallback_same_slot_only": True,
    "course_priorities": {},
}


def _normalize_priorities(raw_priorities):
    """Return a clean {COURSE_CODE: positive_int} mapping."""
    if not isinstance(raw_priorities, dict):
        return {}
    cleaned = {}
    for code, prio in raw_priorities.items():
        if not isinstance(code, str):
            continue
        norm_code = code.strip().upper()
        if not norm_code:
            continue
        if isinstance(prio, int) and not isinstance(prio, bool) and prio >= 1:
            cleaned[norm_code] = prio
    return cleaned


def _normalize_accounts(raw_accounts):
    """Validate and normalize saved student accounts."""
    if not isinstance(raw_accounts, list):
        return []
    cleaned = []
    for item in raw_accounts:
        if not isinstance(item, dict):
            continue
        sid = str(item.get("student_id", "")).strip()
        pw = str(item.get("password", ""))
        if sid and pw:
            cleaned.append({"student_id": sid, "password": pw})
    return cleaned


def load_config(path=CONFIG_PATH):
    """Load configuration from JSON file merged with safe defaults."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if not os.path.exists(path):
        return cfg

    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            loaded = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"  [!] 警告：读取配置文件失败（{e}），将使用默认配置。")
        return cfg

    if not isinstance(loaded, dict):
        return cfg

    cfg["accounts"] = _normalize_accounts(loaded.get("accounts", []))
    cfg["raw_timetable"] = str(loaded.get("raw_timetable", "") or "").replace("\ufeff", "")
    cfg["raw_backup_timetable"] = str(loaded.get("raw_backup_timetable", "") or "").replace("\ufeff", "")
    cfg["auto_apply_backup"] = bool(loaded.get("auto_apply_backup", True))
    cfg["fallback_same_slot_only"] = bool(loaded.get("fallback_same_slot_only", True))
    cfg["course_priorities"] = _normalize_priorities(loaded.get("course_priorities", {}))
    return cfg


def save_config(config, path=CONFIG_PATH):
    """Atomically persist configuration to JSON file."""
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    normalized = {
        "accounts": _normalize_accounts(config.get("accounts", [])),
        "raw_timetable": str(config.get("raw_timetable", "") or "").replace("\ufeff", ""),
        "raw_backup_timetable": str(config.get("raw_backup_timetable", "") or "").replace("\ufeff", ""),
        "auto_apply_backup": bool(config.get("auto_apply_backup", True)),
        "fallback_same_slot_only": bool(config.get("fallback_same_slot_only", True)),
        "course_priorities": _normalize_priorities(config.get("course_priorities", {})),
    }

    tmp_path = f"{abs_path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(normalized, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp_path, abs_path)


def normalize_dragged_path(raw_path):
    """Normalize a dragged/pasted file path across Windows and macOS/Linux."""
    cleaned = raw_path.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ("'", '"'):
        cleaned = cleaned[1:-1]
    else:
        cleaned = cleaned.strip("'").strip('"')

    shell_escape_pattern = r"\\([ \t()\[\]{}&;'\"$!])"
    if os.name != "nt":
        cleaned = re.sub(shell_escape_pattern, r"\1", cleaned)
    elif not os.path.exists(cleaned):
        unescaped = re.sub(shell_escape_pattern, r"\1", cleaned)
        if unescaped != cleaned and (
            os.path.exists(unescaped) or not re.match(r"^[A-Za-z]:\\", cleaned)
        ):
            cleaned = unescaped
    return cleaned


def parse_timetable_logic(text_content):
    """Parse UTAR timetable text into an ordered list of course dicts."""
    if not text_content:
        return []

    clean_text = text_content.replace("\ufeff", "")
    target_courses = []
    current_course = None
    in_note = False

    for line in clean_text.splitlines():
        stripped = line.replace("\t", " ").strip()
        if not stripped:
            in_note = False
            continue

        if re.match(r"^NOTE\b", stripped, re.I):
            in_note = True
            continue

        is_group_or_dash = bool(re.match(r"^([LPT]\(\d+\)|-)\b", stripped, re.I)) or stripped == "-"
        code_match = None
        if not is_group_or_dash:
            code_match = re.match(r"^([A-Z]{3,4}\d{4,5})\b", stripped)
            if not code_match and not in_note:
                code_match = re.search(r"\b([A-Z]{3,4}\d{4,5})\b", stripped)

        if code_match:
            in_note = False
            code = code_match.group(1).upper()
            rem = stripped[code_match.end():].strip()
            name = re.sub(r"[LPT]\(\d+\).*", "", rem, flags=re.I).strip(" -:\t")
            current_course = {"code": code, "name": name, "groups": {}}
            target_courses.append(current_course)

        if in_note:
            continue

        groups = re.findall(r"([LPT])\((\d+)\)", stripped, flags=re.I)
        if current_course:
            if groups:
                for t, n in groups:
                    current_course["groups"][t.upper()] = n
                if not current_course["name"]:
                    m_pos = re.search(r"[LPT]\(\d+\)", stripped, flags=re.I).start()
                    current_course["name"] = stripped[:m_pos].strip()
            elif not code_match and stripped != "-" and not current_course["name"]:
                current_course["name"] = stripped

    return target_courses


def apply_course_priorities(courses, priorities):
    """Return courses sorted by priority (1 = highest), preserving relative order."""
    norm_prio = _normalize_priorities(priorities)

    def sort_key(indexed_course):
        idx, course = indexed_course
        code = str(course.get("code", "")).strip().upper()
        if code in norm_prio:
            return (0, norm_prio[code], idx)
        return (1, 0, idx)

    return [course for _, course in sorted(enumerate(courses), key=sort_key)]


def format_priority_badge(code, priorities):
    """Return a display badge indicating whether a course has custom priority."""
    norm_prio = _normalize_priorities(priorities)
    prio = norm_prio.get(str(code).strip().upper())
    if prio is not None:
        return f"[🔥 P{prio}]"
    return "[  默认]"


# ============================================================
# --- 2. 交互式菜单（账号 / 课程优先级 / 时间表） ---
# ============================================================
def _choose_account_number(accounts, prompt):
    raw = input(prompt).strip()
    if raw.isdigit() and 1 <= int(raw) <= len(accounts):
        return int(raw) - 1
    print("  [!] 请输入有效的账号编号。")
    return None


def select_account(config):
    """Interactive student account selector; returns selected index or None on quit."""
    accounts = config["accounts"]
    while True:
        print("\n" + "=" * 65)
        print("       UTAR 自动选课助手  ·  学生账号")
        print("=" * 65)
        if accounts:
            print("\n  已储存账号：")
            for i, account in enumerate(accounts, 1):
                print(f"    [{i}]  {account['student_id']}")
            print("\n  请选择操作：")
            print("    [账号编号]  选择此账号并继续")
            print("    [A]         新增账号")
            print("    [U]         更新账号资料")
            print("    [D]         删除账号")
            print("    [Q]         退出程序")
        else:
            print("\n  尚未储存学生账号。")
            print("    [A]  新增账号")
            print("    [Q]  退出程序")

        choice = input("  > ").strip().lower()
        if choice == "q":
            print("\n  已退出程序。")
            return None

        if choice == "a":
            new_id = input("  Student ID：").strip()
            new_pw = getpass.getpass("  Password（输入内容将隐藏）：")
            if new_id and new_pw:
                accounts.append({"student_id": new_id, "password": new_pw})
                save_config(config)
                print("  [✓] 新账号已保存并选中。")
                return len(accounts) - 1
            print("  [!] 学号和密码不可为空。")

        elif choice == "u" and accounts:
            idx = _choose_account_number(accounts, "  要更新哪个账号？请输入编号：")
            if idx is not None:
                acc = accounts[idx]
                new_id = input(f"  Student ID（直接按回车保留 {acc['student_id']}）：").strip()
                new_pw = getpass.getpass("  新密码（直接按回车保留原密码）：")
                if new_id:
                    acc["student_id"] = new_id
                if new_pw:
                    acc["password"] = new_pw
                save_config(config)
                print("  [✓] 账号资料已更新并选中。")
                return idx

        elif choice == "d" and accounts:
            idx = _choose_account_number(accounts, "  要删除哪个账号？请输入编号：")
            if idx is not None:
                target_id = accounts[idx]["student_id"]
                confirm = input(f"  确认删除账号 {target_id}？(y/N)：").strip().lower()
                if confirm == "y":
                    accounts.pop(idx)
                    save_config(config)
                    print(f"  [✓] 已删除账号 {target_id}。")

        elif choice.isdigit() and accounts:
            idx = int(choice) - 1
            if 0 <= idx < len(accounts):
                print(f"  [✓] 已选择账号：{accounts[idx]['student_id']}")
                return idx
            print("  [!] 请输入有效的账号编号。")

        else:
            print("  [!] 无效选项，请重试。")


def _collect_unique_courses(config, extra_courses=None):
    """Collect deduplicated courses across main + backup timetables in effective priority order."""
    seen = set()
    combined = []
    sources = [
        parse_timetable_logic(config.get("raw_timetable", "")),
        parse_timetable_logic(config.get("raw_backup_timetable", "")),
        extra_courses or [],
    ]
    for group in sources:
        for course in group:
            code = course["code"].upper()
            if code not in seen:
                seen.add(code)
                combined.append(course)
    return apply_course_priorities(combined, config.get("course_priorities", {}))


def manage_course_priorities(config, courses_preview=None):
    """Interactive menu to configure hot-course bidding priorities."""
    while True:
        priorities = config["course_priorities"]
        ordered_courses = _collect_unique_courses(config, courses_preview)
        if not ordered_courses:
            print("\n  [!] 当前没有可设置优先级的课程，请先导入时间表。")
            return

        print("\n" + "=" * 65)
        print("       热门课程抢课优先级设置（数字越小越先抢）")
        print("=" * 65)
        print("\n  当前实际抢课顺序：\n")
        for idx, item in enumerate(ordered_courses, 1):
            badge = format_priority_badge(item["code"], priorities)
            g_str = "  ".join(f"{k}({v})" for k, v in item["groups"].items())
            print(f"    [{idx}] {badge}  {item['code']}  {item['name'][:28]:<28}  →  {g_str}")

        print("\n" + "-" * 65)
        print("  操作说明：")
        print("    [课程编号]  为单门课程设置优先级（1=最优先，0=取消优先级）")
        print("    [T]         快速置顶多门热门课（如输入 4 3 → 按顺序设为 P1, P2）")
        print("    [C]         清空所有自定义优先级（恢复 .txt 原顺序）")
        print("    [B / 回车]  返回上一级菜单")
        print("-" * 65)

        choice = input("  > ").strip().lower()
        if choice in ("", "b"):
            return

        if choice == "c":
            config["course_priorities"] = {}
            save_config(config)
            print("  [✓] 已清空所有课程优先级。")
            continue

        if choice == "t":
            raw_seq = input("  请按抢课先后顺序输入课程编号（空格或逗号分隔）：").strip()
            tokens = [tok for tok in re.split(r"[\s,]+", raw_seq) if tok]
            if not tokens:
                continue
            valid = True
            selected_codes = []
            for tok in tokens:
                if not tok.isdigit() or not (1 <= int(tok) <= len(ordered_courses)):
                    print(f"  [!] 无效课程编号：{tok}")
                    valid = False
                    break
                code = ordered_courses[int(tok) - 1]["code"].upper()
                if code not in selected_codes:
                    selected_codes.append(code)
            if not valid:
                continue

            # Keep existing priorities for unselected courses after the newly topped ones.
            remaining_existing = [
                (c, p)
                for c, p in sorted(priorities.items(), key=lambda kv: (kv[1], kv[0]))
                if c not in selected_codes
            ]
            new_priorities = {code: rank for rank, code in enumerate(selected_codes, 1)}
            next_rank = len(selected_codes) + 1
            for code, _ in remaining_existing:
                new_priorities[code] = next_rank
                next_rank += 1
            config["course_priorities"] = new_priorities
            save_config(config)
            print("  [✓] 热门课程抢课顺序已更新：", " → ".join(selected_codes))
            continue

        if choice.isdigit():
            idx = int(choice) - 1
            if not (0 <= idx < len(ordered_courses)):
                print("  [!] 请输入有效的课程编号。")
                continue
            course = ordered_courses[idx]
            code = course["code"].upper()
            raw_prio = input(f"  设置 {code} 的优先级（正整数，1 为最高；输入 0 取消）：").strip()
            if not raw_prio.isdigit():
                print("  [!] 请输入非负整数。")
                continue
            val = int(raw_prio)
            if val == 0:
                priorities.pop(code, None)
                save_config(config)
                print(f"  [✓] 已取消 {code} 的自定义优先级。")
            else:
                priorities[code] = val
                save_config(config)
                print(f"  [✓] 已将 {code} 设为 P{val}。")
            continue

        print("  [!] 无效选项，请重试。")


def _print_courses_with_order(courses, priorities):
    ordered = apply_course_priorities(courses, priorities)
    for idx, item in enumerate(ordered, 1):
        badge = format_priority_badge(item["code"], priorities)
        g_str = "  ".join(f"{k}({v})" for k, v in item["groups"].items())
        print(f"    {idx}. {badge}  {item['code']}  {item['name'][:28]:<28}  →  {g_str}")


def import_timetable(config, prompt, is_backup=False):
    """Prompt for a .txt timetable file, parse it, save to config, and optionally set priorities."""
    print(f"\n  请将 TTAP 导出的{prompt}时间表 (.txt) 文件拖入或粘贴路径到此窗口，然后按回车：")
    path = normalize_dragged_path(input("  > "))
    if not path:
        print("  [!] 路径为空，已取消。")
        return None
    try:
        with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
            new_text = f.read().replace("\ufeff", "")
        parsed = parse_timetable_logic(new_text)
        if not parsed:
            print("\n  [!] 文件解析结果为空，请检查时间表格式后重试。")
            return None

        key = "raw_backup_timetable" if is_backup else "raw_timetable"
        config[key] = new_text
        save_config(config)

        print(f"\n  ✅ {prompt}时间表解析并保存成功！当前抢课顺序：\n")
        _print_courses_with_order(parsed, config["course_priorities"])

        ask = input("\n  是否要为热门课程设置优先抢课顺序？(y/N)：").strip().lower()
        if ask == "y":
            manage_course_priorities(config, parsed)

        return new_text, apply_course_priorities(parsed, config["course_priorities"])
    except OSError as e:
        print(f"\n  [!] 文件读取失败：{e}")
        return None


def configure_timetables(config):
    """Main configuration menu for timetables, priorities, and backup policies."""
    while True:
        print("\n" + "=" * 65)
        print("       UTAR 自动选课助手  ·  初始配置")
        print("=" * 65)

        raw_main = config.get("raw_timetable", "")
        raw_backup = config.get("raw_backup_timetable", "")
        priorities = config.get("course_priorities", {})
        has_saved = len(raw_main.strip()) > 0
        has_backup = len(raw_backup.strip()) > 0

        if has_saved:
            saved_courses = parse_timetable_logic(raw_main)
            ordered_main = apply_course_priorities(saved_courses, priorities)
            print("\n  📋 已储存的主时间表（按当前抢课顺序）：\n")
            _print_courses_with_order(saved_courses, priorities)

            if has_backup:
                backup_cnt = len(parse_timetable_logic(raw_backup))
                print(f"\n  🛟 已储存备用时间表：{backup_cnt} 门课程")

            auto_status = "开启" if config.get("auto_apply_backup", True) else "关闭"
            slot_policy = (
                "仅同天同时段"
                if config.get("fallback_same_slot_only", True)
                else "允许任意时段"
            )
            print("\n" + "-" * 65)
            print("  请选择操作：")
            print("    [1]  导入新时间表")
            print("    [2]  沿用已储存时间表并开始抢课")
            print("    [3]  导入／更新备用时间表")
            print("    [4]  设置热门课程抢课优先级")
            print(f"    [5]  自动启用备用计划：{auto_status}")
            print(f"    [6]  备用组别策略：{slot_policy}")
            print("    [7]  退出程序")
            print("-" * 65)
            choice = input("  请输入选项（1/2/3/4/5/6/7）：").strip()
        else:
            print("\n  ⚠  暂无储存的时间表，请先导入 .txt 文件。")
            choice = "1"

        if choice == "1":
            result = import_timetable(config, "主", is_backup=False)
            if result:
                _, ordered_main = result
                ordered_backup = apply_course_priorities(
                    parse_timetable_logic(config.get("raw_backup_timetable", "")),
                    config["course_priorities"],
                )
                return ordered_main, ordered_backup

        elif choice == "2" and has_saved:
            ordered_main = apply_course_priorities(saved_courses, config["course_priorities"])
            ordered_backup = apply_course_priorities(
                parse_timetable_logic(raw_backup),
                config["course_priorities"],
            )
            print(f"\n  [✓] 已加载时间表，共 {len(ordered_main)} 门课程。")
            return ordered_main, ordered_backup

        elif choice == "3" and has_saved:
            import_timetable(config, "备用", is_backup=True)

        elif choice == "4" and has_saved:
            manage_course_priorities(config)

        elif choice == "5" and has_saved:
            config["auto_apply_backup"] = not config.get("auto_apply_backup", True)
            save_config(config)
            state = "开启" if config["auto_apply_backup"] else "关闭"
            print(f"\n  [✓] 自动启用备用计划已{state}。")

        elif choice == "6" and has_saved:
            config["fallback_same_slot_only"] = not config.get("fallback_same_slot_only", True)
            save_config(config)
            policy = "仅同天同时段" if config["fallback_same_slot_only"] else "允许任意时段"
            print(f"\n  [✓] 备用组别策略已切换为：{policy}。")

        else:
            print("\n  已退出程序。")
            return None, None


# ============================================================
# --- 3. 页面解析、时间检测与浏览器交互 ---
# ============================================================
def is_logged_out(driver):
    """Return True if the browser is currently on the login page."""
    try:
        return "login" in driver.current_url.lower()
    except WebDriverException:
        return False


def get_final_registered_status(driver, navigate=True):
    """Parse frmSummary on the registration page for Pending for Billing courses/groups."""
    if navigate:
        driver.get(REG_URL)
    actual_status = {}
    rows = driver.find_elements(By.XPATH, "//form[@name='frmSummary']//tr")
    current_code = None
    for row in rows:
        text = row.text.strip()
        code_header = re.search(r"([A-Z]{3,4}\d{4,5}) - (.*?) \[", text)
        if code_header:
            if "Pending for Billing" in text:
                current_code = code_header.group(1).upper()
                actual_status[current_code] = {
                    "name": code_header.group(2).strip(),
                    "groups": {},
                }
            else:
                current_code = None
            continue
        tds = row.find_elements(By.TAG_NAME, "td")
        if current_code and len(tds) >= 4:
            g_type = tds[1].text.strip().upper()
            g_num = tds[2].text.strip()
            if g_type in ("L", "P", "T"):
                actual_status[current_code]["groups"][g_type] = g_num
    return actual_status


def extract_start_time(html):
    """Extract registration opening timestamp (YYYY-MM-DD HH:MM:SS) from HTML."""
    if not html:
        return None

    date_pattern = r"(\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})"
    keyword_pattern = (
        r"(?:open|start|registration|begin|commence|available).{0,120}?" + date_pattern
    )
    m = re.search(keyword_pattern, html, flags=re.I | re.S)
    if not m:
        m = re.search(date_pattern, html)
    if not m:
        return None

    d, mon, y_t = m.group(1).split("/", 2)
    year, clock = y_t.split(" ", 1)
    return f"{year}-{mon}-{d} {clock}"


def wait_for_time(target_str):
    """Countdown until target_str (YYYY-MM-DD HH:MM:SS). Returns False if cancelled/invalid."""
    try:
        t_dt = datetime.strptime(target_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return False

    try:
        while True:
            rem = t_dt - datetime.now()
            if rem.total_seconds() <= 0:
                print()
                return True
            h, r = divmod(int(rem.total_seconds()), 3600)
            m, s = divmod(r, 60)
            print(f"  ⏳ 距离开放还有：{h:02d} 时 {m:02d} 分 {s:02d} 秒", end="\r")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n  [!] 倒计时已手动中断。")
        return False


def _classify_login_message(msg_lower):
    """Distinguish captcha errors from credential failures."""
    if any(k in msg_lower for k in ("captcha", "kaptcha", "verification", "security code")):
        return "RETRY_CAPTCHA"
    if "invalid" in msg_lower and any(
        k in msg_lower for k in ("password", "user", "student", "id", "credential", "login")
    ):
        return "FAIL_CREDENTIALS"
    if "invalid" in msg_lower:
        return "FAIL_CREDENTIALS"
    return "RETRY_CAPTCHA"


def login_attempt(curr_id, curr_pw, driver, ocr, wait):
    """Perform one login attempt with in-memory captcha OCR."""
    try:
        driver.get(LOGIN_URL)
        img = wait.until(
            EC.presence_of_element_located((By.XPATH, "//img[contains(@src, 'Kaptcha.jpg')]"))
        )
        res = ocr.classification(img.screenshot_as_png)
        driver.find_element(By.NAME, "reqFregkey").send_keys(curr_id)
        driver.find_element(By.NAME, "reqPassword").send_keys(curr_pw)
        driver.find_element(By.NAME, "kaptchafield").send_keys(res)
        driver.find_element(By.NAME, "_submit").click()

        try:
            alert = WebDriverWait(driver, 1.5).until(EC.alert_is_present())
            alert_text = alert.text or ""
            alert.accept()
            return _classify_login_message(alert_text.lower())
        except TimeoutException:
            pass

        if not is_logged_out(driver):
            return "SUCCESS"

        page_lower = (driver.page_source or "").lower()
        if "invalid" in page_lower:
            return _classify_login_message(page_lower)
        return "RETRY_CAPTCHA"

    except (TimeoutException, NoSuchElementException, NoAlertPresentException):
        return "RETRY_CAPTCHA"
    except WebDriverException:
        return "DRIVER_ERROR"


def login_loop(config, account_index, driver, ocr, wait):
    """Login with bounded retries and interactive recovery. Returns (ok, account_index)."""
    account = config["accounts"][account_index]
    curr_id = account["student_id"]
    curr_pw = account["password"]
    attempts = 0

    while True:
        attempts += 1
        status = login_attempt(curr_id, curr_pw, driver, ocr, wait)

        if status == "SUCCESS":
            print("\n  [✓] 登录成功！")
            return True, account_index

        if status == "DRIVER_ERROR":
            print("\n  [✗] 浏览器连接已断开或发生异常，无法继续登录。")
            return False, account_index

        if status == "FAIL_CREDENTIALS":
            print("\n  [✗] 学号或密码不正确。")
            print("      [1]  重新输入账号密码")
            print("      [2]  退出程序")
            if input("  请选择（1/2）：").strip() == "1":
                new_id = input("  Student ID：").strip()
                new_pw = getpass.getpass("  Password（输入内容将隐藏）：")
                if new_id and new_pw:
                    curr_id, curr_pw = new_id, new_pw
                    config["accounts"][account_index] = {
                        "student_id": curr_id,
                        "password": curr_pw,
                    }
                    save_config(config)
                    attempts = 0
                    print("  [✓] 已更新账号资料，将重新尝试登录。")
                    continue
                print("  [!] 学号和密码不可为空。")
            return False, account_index

        # RETRY_CAPTCHA
        if attempts >= MAX_LOGIN_ATTEMPTS:
            print(f"\n  [!] 连续 {MAX_LOGIN_ATTEMPTS} 次验证码登录未成功。")
            print("      [1]  继续再试一轮")
            print("      [2]  重新输入账号密码")
            print("      [3]  退出程序")
            sub_choice = input("  请选择（1/2/3）：").strip()
            if sub_choice == "1":
                attempts = 0
            elif sub_choice == "2":
                new_id = input("  Student ID：").strip()
                new_pw = getpass.getpass("  Password（输入内容将隐藏）：")
                if new_id and new_pw:
                    curr_id, curr_pw = new_id, new_pw
                    config["accounts"][account_index] = {
                        "student_id": curr_id,
                        "password": curr_pw,
                    }
                    save_config(config)
                    attempts = 0
                else:
                    print("  [!] 学号和密码不可为空。")
                    return False, account_index
            else:
                return False, account_index
        else:
            time.sleep(0.5)


def ensure_registration_open(config, account_index, driver, ocr, wait):
    """Wait/poll until registration is open and session is authenticated."""
    print("\n  正在检查选课系统状态...")

    while True:
        driver.get(REG_URL)
        if is_logged_out(driver):
            print("\n  [!] 登录会话已失效，正在重新登录...")
            ok, account_index = login_loop(config, account_index, driver, ocr, wait)
            if not ok:
                return False
            continue

        if "Registration is closed" not in driver.page_source:
            print("  [✓] 选课系统已开放！")
            return True

        det_t = extract_start_time(driver.page_source)
        print("\n  [!] 选课系统尚未开放。")
        if det_t:
            print(f"      预计开放时间：{det_t}")
        print("\n      [1]  自动倒计时等待开放")
        print("      [2]  手动刷新重试")
        print("      [3]  退出程序")
        c = input("  请选择（1/2/3）：").strip()

        if c == "1":
            if det_t:
                print()
                if not wait_for_time(det_t):
                    continue
                print("  [✓] 倒计时结束，正在轮询确认系统开放状态...")
                poll_deadline = time.time() + 30
                while time.time() < poll_deadline:
                    driver.get(REG_URL)
                    if is_logged_out(driver):
                        print("\n  [!] 等待期间会话已过期，正在自动重新登录...")
                        ok, account_index = login_loop(config, account_index, driver, ocr, wait)
                        if not ok:
                            return False
                        driver.get(REG_URL)
                    if "Registration is closed" not in driver.page_source and not is_logged_out(driver):
                        print("  [✓] 选课系统已开放！")
                        return True
                    time.sleep(1.5)
                print("  [!] 轮询 30 秒后系统仍显示未开放，返回检查菜单。")
            else:
                print("  [!] 无法从页面解析开放时间，将在 10 秒后自动刷新重试...")
                time.sleep(10)
        elif c == "2":
            continue
        else:
            return False


def register_courses(driver, wait, courses, plan_name, priorities, fallback_same_slot_only=True):
    """Register courses in priority order with DOM pre-checks and alert handling."""
    print("\n" + "=" * 65)
    print(f"  开始抢课：{plan_name}（共 {len(courses)} 门）")
    print("=" * 65 + "\n")

    for idx, course in enumerate(courses, 1):
        code = course["code"].upper()
        badge = format_priority_badge(code, priorities)
        try:
            print(f"  ▶ [{idx}/{len(courses)}] {badge}  {code}  {course['name']}")
            current_status = get_final_registered_status(driver, navigate=True)
            if is_logged_out(driver):
                print("     [✗] 会话已过期，请重新运行脚本。\n")
                break

            existing_groups = current_status.get(code, {}).get("groups", {})
            groups_needed = {}
            for t_type, t_grp in course["groups"].items():
                if t_type in existing_groups:
                    if existing_groups[t_type] == t_grp:
                        print(f"     [→] {t_type}({t_grp}) 已在待付款列表，跳过此组别。")
                    else:
                        print(
                            f"     [→] 已有 {t_type}({existing_groups[t_type]}) 在待付款列表，"
                            f"跳过 {t_type}({t_grp}) 以免冲突。"
                        )
                else:
                    groups_needed[t_type] = t_grp

            if not groups_needed:
                print("     [→] 所有所需组别均已注册，跳过。\n")
                continue

            wait.until(EC.element_to_be_clickable((By.NAME, "Register"))).click()
            box = wait.until(EC.presence_of_element_located((By.ID, "reqUnit")))
            box.clear()
            box.send_keys(code)
            driver.find_element(By.NAME, "Save").click()

            try:
                alert = WebDriverWait(driver, 2).until(EC.alert_is_present())
                alert_text = alert.text or ""
                alert.accept()
                if "invalid" in alert_text.lower():
                    print(f"     [✗] 课程代码 {code} 无效，跳过。\n")
                    continue
                print(f"     [!] 系统提示（已关闭）：{alert_text[:100]}")
            except TimeoutException:
                pass

            try:
                wait.until(
                    EC.presence_of_element_located((By.XPATH, f"//td[contains(text(), '{code}')]"))
                )
            except TimeoutException:
                print(f"     [✗] 搜索 {code} 无结果，跳过。\n")
                continue

            time.sleep(0.4)
            opts = []
            all_rows = driver.find_elements(
                By.XPATH,
                "//form//tr[td[2] and (td[2][normalize-space()='L'] or "
                "td[2][normalize-space()='P'] or td[2][normalize-space()='T'])]",
            )
            for row in all_rows:
                tds = row.find_elements(By.TAG_NAME, "td")
                if len(tds) >= 8:
                    opts.append(
                        {
                            "t": tds[1].text.strip().upper(),
                            "g": tds[2].text.strip(),
                            "d": tds[6].text.strip(),
                            "time": tds[7].text.strip(),
                            "cb": row.find_elements(By.NAME, "reqMid"),
                        }
                    )

            added = False
            selected_cnt = 0
            for t_type, t_grp in groups_needed.items():
                target = next((o for o in opts if o["t"] == t_type and o["g"] == t_grp), None)
                if target and target["cb"]:
                    target["cb"][0].click()
                    added = True
                    selected_cnt += 1
                    print(f"     [✓] 已选目标组别：{t_type}({t_grp})  {target['d']} {target['time']}")
                    continue

                if target:
                    print(f"     [!] {t_type}({t_grp}) 已满员。")
                    same_slot = [
                        o
                        for o in opts
                        if o["t"] == t_type
                        and o["cb"]
                        and o["d"] == target["d"]
                        and o["time"] == target["time"]
                    ]
                    choices = list(same_slot)
                    if not fallback_same_slot_only:
                        choices += [
                            o for o in opts if o["t"] == t_type and o["cb"] and o not in choices
                        ]
                else:
                    existing = ", ".join(o["g"] for o in opts if o["t"] == t_type)
                    print(f"     [✗] {t_type}({t_grp}) 不存在。现有组别：{existing or '无'}")
                    choices = []

                if choices:
                    pick = choices[0]
                    pick["cb"][0].click()
                    added = True
                    selected_cnt += 1
                    same_time = (
                        target is not None
                        and pick["d"] == target["d"]
                        and pick["time"] == target["time"]
                    )
                    tag = "同天同时段备选" if same_time else "跨时段备选"
                    print(
                        f"          → 自动选{tag}：{t_type}({pick['g']})  {pick['d']} {pick['time']}"
                    )
                elif target:
                    scope = "同天同时段" if fallback_same_slot_only else "所有"
                    print(f"          → {scope}可用组别均已满员，无法注册此组别。")

            if added:
                if selected_cnt < len(groups_needed):
                    print(f"     [!] 仅选中 {selected_cnt}/{len(groups_needed)} 个组别，将提交已选部分。")
                driver.find_element(By.NAME, "Submit").click()
                try:
                    post_alert = WebDriverWait(driver, 2).until(EC.alert_is_present())
                    alert_msg = (post_alert.text or "").strip()
                    post_alert.accept()
                    print(f"     [!] 提交后系统弹窗提示：{alert_msg}")
                except TimeoutException:
                    print("     [✓] 已提交注册请求。")
            else:
                print("     [!] 无任何组别可提交，跳过此课程。")
            print()

        except WebDriverException as e:
            print(f"     [✗] 处理出错：{str(e).splitlines()[0][:100]}\n")


# ============================================================
# --- 4. 对账报告与主入口 ---
# ============================================================
def failed_courses(courses, status):
    """Return courses not present in status or missing any required group type."""
    return [
        course
        for course in courses
        if course["code"].upper() not in status
        or any(
            status[course["code"].upper()]["groups"].get(t) is None
            for t in course["groups"]
        )
    ]


def build_reconciliation_report(courses, final_status):
    """Compare target courses against registered Pending for Billing status."""
    discrepancies = []
    for course in courses:
        code = course["code"].upper()
        if code in final_status:
            for g_type, target_num in course["groups"].items():
                actual_num = final_status[code]["groups"].get(g_type)
                if actual_num is None:
                    discrepancies.append(
                        f"  [缺失]  {code}  {course['name']}\n"
                        f"          {g_type} 组未出现在 Pending 列表，该组别可能未成功注册。"
                    )
                elif actual_num != target_num:
                    discrepancies.append(
                        f"  [变动]  {code}  {course['name']}\n"
                        f"          {g_type} 组 — 目标：{target_num}，实际抢到：{actual_num}（目标已满，已落入备选）"
                    )
        else:
            discrepancies.append(
                f"  [失败]  {code}  {course['name']}\n"
                f"          未在待付款列表中找到，可能已满员或提交失败。"
            )
    return discrepancies


def main():
    config = load_config()
    selected_idx = select_account(config)
    if selected_idx is None:
        return 0

    my_courses, backup_courses = configure_timetables(config)
    if my_courses is None:
        return 0

    priorities = config.get("course_priorities", {})
    auto_apply_backup = config.get("auto_apply_backup", True)
    fallback_same_slot_only = config.get("fallback_same_slot_only", True)

    import ddddocr

    chrome_options = Options()
    chrome_options.add_experimental_option("detach", True)
    chrome_options.add_argument("--log-level=3")
    driver = webdriver.Chrome(options=chrome_options)
    ocr = ddddocr.DdddOcr(show_ad=False)
    wait = WebDriverWait(driver, 5)

    try:
        print("\n" + "=" * 65)
        print("  正在尝试登录，请稍候...")
        print("=" * 65)

        ok, selected_idx = login_loop(config, selected_idx, driver, ocr, wait)
        if not ok:
            driver.quit()
            return 1

        if not ensure_registration_open(config, selected_idx, driver, ocr, wait):
            driver.quit()
            return 0

        register_courses(
            driver,
            wait,
            my_courses,
            "主时间表",
            priorities,
            fallback_same_slot_only=fallback_same_slot_only,
        )

        primary_status = get_final_registered_status(driver, navigate=True)
        primary_failed = failed_courses(my_courses, primary_status)
        backup_used = False

        if primary_failed and auto_apply_backup and backup_courses:
            print("\n  ⚠ 主时间表有课程未完成，已开启自动备用计划。")
            print("  未完成主课程：", ", ".join(c["code"] for c in primary_failed))
            register_courses(
                driver,
                wait,
                backup_courses,
                "备用时间表",
                priorities,
                fallback_same_slot_only=fallback_same_slot_only,
            )
            backup_used = True
        elif primary_failed and auto_apply_backup:
            print("\n  [!] 主时间表有课程未完成，但尚未储存备用时间表，无法自动启用。")

        print("=" * 65)
        print("  抢课流程完成，正在生成选课对账报告...")
        print("=" * 65 + "\n")

        final_status = get_final_registered_status(driver, navigate=True)
        discrepancies = build_reconciliation_report(my_courses, final_status)

        if discrepancies:
            print("  ⚠  以下课程存在变动或异常：\n")
            for msg in discrepancies:
                print(msg + "\n")
        else:
            print("  🎉 完美！所有课程均已按目标组别成功抢到。\n")

        if backup_used:
            backup_failed = failed_courses(backup_courses, final_status)
            print("  备用计划结果：")
            if backup_failed:
                print(
                    "  [!] 以下备用课程仍未完整注册：",
                    ", ".join(c["code"] for c in backup_failed),
                )
            else:
                print("  [✓] 备用时间表已完成注册。")
            print()

        print("=" * 65)
        input("\n  按回车键关闭程序（Chrome 浏览器将保持打开供核对）...")
        return 0
    except KeyboardInterrupt:
        print("\n\n  [!] 程序已被用户中断。")
        return 0


if __name__ == "__main__":
    sys.exit(main())
