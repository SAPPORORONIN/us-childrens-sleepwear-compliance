#!/usr/bin/env python3
"""资料库校验脚本（只用 Python 标准库）。

用法：在仓库根目录运行 `python scripts/validate_kb.py`。
分两级输出：ERROR 使退出码非零；WARNING 只列出，不影响退出码。

由 us-toy-compliance 的 validate_kb.py 改来。编号前缀在 scripts/kb_rules.py，与构建脚本共用。

检查项：
1. 正文引用的来源编号都在 kb/sources.md 登记表里存在。
2. 登记表每条来源都有 URL 和访问日期；没有被任何正文引用的登记条目报错（写明“未使用”的除外）。
3. 正文没有指向已删除源文件（下载件、本地路径）的引用。
4. 内部 Markdown 链接指向的文件或小节存在。
5. ❓ 标记与 90_open-questions.md 对应；正文引用的 Q-/L-/D-/U- 编号在 90 中存在。
6. 每个 kb 文件写有“截至：YYYY-MM-DD”。
7. 仓库里没有 PDF、Excel、CSV、Word、PPT、压缩包等原件（图片只警告）。
8. 没有像实验室报告号的字符串，没有禁用词（零售商名称）。
   禁用词只在 kb/README.md 和 CLAUDE.md 的“版权与保密规则”小节里允许出现（那里照录的是规则原文）。
9. 引用 ASTM、AATCC、ISO 等标准的行不写页码（标准只写条款号和数值）。
10. GitHub Pages 入口齐全：根目录 index.html、.nojekyll、handbook/index.html 都在，根目录 index.html 里的相对链接指向存在的文件；
    手册 HTML 不从外部加载脚本、样式、图片或框架（单文件、离线可用）。
11. “截至”日期不晚于今天（按 UTC 放宽一天）；各章“截至”不晚于 00 进度表“更新”日期（手册首页的资料库版本取自那一行），晚了只警告。
12. 资料库和 README 里没有“待补”“TODO”“TBD”“占位”之类的占位词（只警告）。
13. 登记表“等级”一栏只用 A-法规 / A-指引 / A-标准 / B / C（README 规则 2）；正文每个 ✅ 管的来源不能全是 A-指引、B、C 级
    （README 规则 3：只有工作人员指引或州主管部门说明页支持的不标 ✅）。按标记查：同一行有几个 ✅ 的，
    每个 ✅ 先看同一格里它到下一个 ✅ / 🟡 / ❓ 之间引的编号，那里没有编号就看整行。
    同一个 ✅ 既引 A-法规又引州主管部门页面（ST 前缀的 A-指引）的，只警告：提醒确认每一部分都有法规原文支持。

Q-、L-、D-、U- 是 90 文件的事项编号，不是来源，不参与第 1、2 项。
"""
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kb_rules  # noqa: E402

KB = ROOT / "kb"
OPEN_Q = KB / "90_open-questions.md"
SOURCES = KB / "sources.md"
SELF = Path(__file__).resolve()

SRC_REF, Q_REF, SRC_ROW, Q_ROW = kb_rules.SRC_REF, kb_rules.Q_REF, kb_rules.SRC_ROW, kb_rules.Q_ROW
UNUSED = re.compile(r"(" + kb_rules.SRC_PREFIX + kb_rules.ID_TAIL + r")\s*未使用")
URL = re.compile(r"https?://")
URL_TOKEN = re.compile(r"https?://\S+")
DATE = re.compile(r"20\d\d-\d\d(-\d\d)?")
ASOF = re.compile(r"^截至[:：]\s*20\d\d-\d\d-\d\d", re.M)
DOWNLOAD_EXT = r"(?:pdf|xls|xlsx|xlsm|csv|doc|docx|ppt|pptx|zip|rar|7z)"
DOWNLOAD_NAME = re.compile(r"[^\s`'\"()（）\[\]<>|]+\." + DOWNLOAD_EXT + r"(?![A-Za-z0-9])", re.I)
LOCAL_PATH = re.compile(r"[A-Za-z]:\\|/Users/|/home/|Administrator|Desktop[\\/]|本地存档")
MD_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
CODE_PATH = re.compile(r"`([^`\s]+\.(?:md|py|html|json|yml|yaml|txt))`")
PENDING_URL = re.compile(r"待查|原件不公开")

# 第 7 项：不许进仓库的原件
BLOCKED_FILE = re.compile(r"\." + DOWNLOAD_EXT + r"$", re.I)
IMAGE_FILE = re.compile(r"\.(?:jpe?g|png|gif|webp|heic|tiff?|bmp)$", re.I)
# 第 8 项：报告号样式（2–6 个字母 + 6 位以上数字；1 个字母 + 7 位以上数字；6 位以上数字 + 字母；
# 括号四位 + 三位-四位；写明“报告号 / Report No.”后跟编号）
REPORT_NO = [
    re.compile(r"(?<![A-Za-z0-9])[A-Z]{2,6}\d{6,}(?![A-Za-z0-9])"),
    re.compile(r"(?<![A-Za-z0-9])[A-Z]\d{7,}(?![A-Za-z0-9])"),            # 单个字母 + 一长串数字，如 A 后接 10 位数
    re.compile(r"(?<![A-Za-z0-9])\d{6,}[A-Z]{2,}"),                       # 数字在前、字母在后
    re.compile(r"\(\d{4}\)\s?\d{3}-\d{4}"),
    re.compile(r"报告(?:编)?号\s*[:：]?\s*[A-Za-z0-9]"),
    re.compile(r"Report\s+No\.?\s*[:：]?\s*[A-Za-z0-9]", re.I),
]
BANNED = re.compile(r"(?<![A-Za-z])(?:Target|TARGET)(?![A-Za-z])|塔吉特")
RULES_HEADING = re.compile(r"^(#{1,6})\s+版权与保密规则")
# 零售商名称只在这两个文件的“版权与保密规则”小节里放行（那里照录的是规则原文）
BANNED_ALLOWED_FILES = {ROOT / "kb" / "README.md", ROOT / "CLAUDE.md"}
HEADING = re.compile(r"^(#{1,6})\s")
TEXT_EXT = {".md", ".py", ".js", ".css", ".yml", ".yaml", ".txt", ".html", ""}
# 第 9 项：标准引用不写页码
STANDARD = re.compile(r"ASTM|AATCC|ISO|CAN/CGSB|ANSI")
PAGE_NO = re.compile(r"第\s*\d+\s*页|(?<![A-Za-z])pp?\.\s*\d+|(?<![A-Za-z])[Pp]ages?\s+\d+")

errors, warnings = [], []


def rel(f):
    return f.relative_to(ROOT) if f.is_absolute() else f


def err(f, n, msg):
    errors.append(f"{rel(f)}:{n}: {msg}")


def warn(f, n, msg):
    warnings.append(f"{rel(f)}:{n}: {msg}")


def cells(line):
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    return [c.strip() for c in s[1:-1].split("|")]


def is_sep(c):
    return all(re.fullmatch(r":?-{2,}:?", x or "--") for x in c)


def strip_code(text):
    """去掉围栏代码块，保留行号。"""
    out, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            out.append("")
            continue
        out.append("" if fence else line)
    return out


def repo_files():
    """仓库里的文件：优先用 git 列出已跟踪和未忽略的新文件；没有 git 时遍历目录。"""
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                             cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
        return sorted({ROOT / p for p in out.split("\0") if p and (ROOT / p).is_file()})
    except (OSError, subprocess.CalledProcessError):
        return sorted(p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts)


files = sorted(KB.glob("*.md"))
texts = {f: strip_code(f.read_text(encoding="utf-8")) for f in files}

if not SOURCES.exists():
    err(SOURCES, 0, "缺来源登记表 kb/sources.md")
if not OPEN_Q.exists():
    err(OPEN_Q, 0, "缺待查表 kb/90_open-questions.md")

# ---- 来源登记表（只认 kb/sources.md 一张表）----
registry = {}          # id -> (file, line)
grades = {}            # id -> 等级
GRADES = ("A-法规", "A-指引", "A-标准", "B", "C")
NOT_FOR_CHECK = {"A-指引", "B", "C"}   # 只靠这些等级的内容不标 ✅
has_url = set()        # 登记行带官方 URL 的来源编号
declared_unused = set()
for f, lines in texts.items():
    header = None
    for i, line in enumerate(lines, 1):
        for m in UNUSED.finditer(line):
            declared_unused.add(m.group(1))
        c = cells(line)
        if c is None:
            header = None
            continue
        if is_sep(c):
            continue
        m = SRC_ROW.match(c[0])
        if not m:
            if header is None:
                header = c
            continue
        sid = m.group(1)
        if f != SOURCES:
            err(f, i, f"来源编号 {sid} 登记在了 {f.name}；所有来源只登记在 kb/sources.md 一张表里")
            continue
        if sid in registry:
            err(f, i, f"来源编号 {sid} 重复登记（第 {registry[sid][1]} 行已有）")
            continue
        registry[sid] = (f, i)
        grade = c[1].strip() if len(c) > 1 else ""
        grades[sid] = grade
        if grade not in GRADES:
            err(f, i, f"{sid} 等级“{grade}”不在 {'、'.join(GRADES)} 之内（README 规则 2）")
        rest = " | ".join(c[1:])
        if URL.search(rest):
            has_url.add(sid)
        elif PENDING_URL.search(rest):
            warn(f, i, f"{sid} 没有官方链接（已标待查或原件不公开）")
        else:
            err(f, i, f"{sid} 没有 URL，也没有标“待查”")
        hdr = header or []
        date_cols = [k for k, h in enumerate(hdr) if re.search(r"访问|日期", h)]
        if date_cols:
            k = date_cols[0]
            val = c[k] if k < len(c) else ""
            if not DATE.search(val) and not re.search(r"待查|未注明", val):
                err(f, i, f"{sid} 访问日期一栏为空")
        else:
            err(f, i, f"{sid} 所在的表没有访问日期栏")

# ---- 90 文件事项编号 ----
q_items = set()
for i, line in enumerate(texts.get(OPEN_Q, []), 1):
    c = cells(line)
    if c and not is_sep(c):
        q_items.update(Q_REF.findall(c[0]))
q_text = "\n".join(texts.get(OPEN_Q, []))


# ---- 标题索引（与 build_handbook.py 的 #sec: 解析规则一致：先“开头是”，再“包含”）----
def file_key(f):
    if f.name == "sources.md":
        return "sources"
    if f.name == "README.md":
        return "readme"
    return f.stem.split("_")[0]


def plain(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return re.sub(r"[*`]", "", s).strip()


heads = {file_key(f): [plain(m.group(2)) for m in (re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", l) for l in lines) if m]
         for f, lines in texts.items()}


def resolve_sec(target):
    key, _, path = target.partition("/")
    hs = heads.get(key)
    if hs is None:
        return False
    start = 0
    for needle in path.split("::"):
        found = next((j for j in range(start, len(hs)) if hs[j].startswith(needle)), None)
        if found is None:
            found = next((j for j in range(start, len(hs)) if needle in hs[j]), None)
        if found is None:
            return False
        start = found + 1
    return True


# ---- 逐行检查资料库正文 ----
cited = set()
for f, lines in texts.items():
    if not ASOF.search("\n".join(lines)):
        err(f, 0, "没有写“截至：YYYY-MM-DD”")
    for i, line in enumerate(lines, 1):
        c = cells(line)
        is_reg_row = f == SOURCES and c is not None and bool(SRC_ROW.match(c[0]))
        # 检查 1：来源编号存在；登记行本身不算引用
        for m in SRC_REF.finditer(line):
            sid = m.group(1)
            if not (is_reg_row and c[0].strip("*[]") == sid):
                cited.add(sid)
            if sid not in registry and sid not in declared_unused:
                err(f, i, f"引用的来源编号 {sid} 没有登记")
        # 检查 3：指向已删除源文件
        if LOCAL_PATH.search(line):
            err(f, i, "含本地路径或“本地存档”字样：" + LOCAL_PATH.search(line).group(0))
        names = DOWNLOAD_NAME.findall(URL_TOKEN.sub("", line))
        if names:
            backticked = re.findall(r"`[^`]*\." + DOWNLOAD_EXT + r"`", line, re.I)
            official = URL.search(line) or any(s in has_url for s in SRC_REF.findall(line))
            if backticked or not official:
                err(f, i, "引用了不在仓库中的下载文件，且同一行没有官方来源：" + "、".join(names))
        # 检查 4：内部链接
        for m in MD_LINK.finditer(line):
            target = m.group(1).strip("<>")
            if target.startswith("#sec:"):
                if not resolve_sec(target[5:]):
                    err(f, i, f"小节链接找不到对应标题：{target}")
                continue
            if re.match(r"(https?:|mailto:|#)", target):
                continue
            path = target.split("#")[0]
            if path and not (f.parent / path).exists():
                err(f, i, f"内部链接指向不存在的文件：{target}")
        for m in CODE_PATH.finditer(line):
            p = m.group(1)
            if any((base / p).exists() for base in (f.parent, KB, ROOT)):
                continue
            if "/" in p or p.endswith(".md"):
                warn(f, i, f"提到的文件在仓库里找不到：{p}")
        # 检查 5：事项编号存在
        if f != OPEN_Q:
            for m in Q_REF.finditer(line):
                qid = m.group(1)
                if qid not in q_items:
                    err(f, i, f"引用的事项编号 {qid} 在 90 文件中不存在")
        # 检查 9：标准不写页码
        if STANDARD.search(line) and PAGE_NO.search(URL_TOKEN.sub("", line)):
            err(f, i, "标准引用写了页码（标准只写条款号和数值）：" + PAGE_NO.search(URL_TOKEN.sub("", line)).group(0))

# 检查 2：登记了但没有被引用
for sid, (f, i) in sorted(registry.items()):
    if sid not in cited and sid not in declared_unused:
        err(f, i, f"{sid} 已登记但没有被任何正文引用（如确实不用，在备注写“{sid} 未使用”）")

# ---- 资料库以外的说明文件（README、CLAUDE.md 等）：只查本地路径、下载件、内部链接 ----
for f in sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.parts and KB not in p.parents):
    for i, line in enumerate(strip_code(f.read_text(encoding="utf-8")), 1):
        if LOCAL_PATH.search(line):
            err(f, i, "含本地路径或“本地存档”字样：" + LOCAL_PATH.search(line).group(0))
        names = DOWNLOAD_NAME.findall(URL_TOKEN.sub("", line))
        if names and not URL.search(line):
            err(f, i, "引用了不在仓库中的下载文件：" + "、".join(names))
        for m in MD_LINK.finditer(line):
            target = m.group(1).strip("<>")
            if re.match(r"(https?:|mailto:|#)", target):
                continue
            path = target.split("#")[0]
            if path and not (f.parent / path).exists():
                err(f, i, f"内部链接指向不存在的文件：{target}")

# 检查 5：❓ 与 90 对应（按章）
for f, lines in texts.items():
    if f.name in ("90_open-questions.md", "README.md", "00_project-status.md"):
        continue
    n = sum(l.count("❓") for l in lines)
    if not n:
        continue
    stem = f.stem.split("_")[0]
    body = "\n".join(lines)
    has_local = re.search(r"^#{2,3} .*(待查|未决|存疑)", body, re.M)
    in_90 = re.search(r"(?<![\w.])" + re.escape(stem) + r"(?![\w.])", q_text)
    if not (has_local or in_90):
        warn(f, 0, f"有 {n} 个 ❓，但本章没有待查小节，90 文件也没有提到本章")

# ---- 检查 7、8：全仓库文件 ----
GENERATED = {ROOT / "handbook" / "index.html"}  # 由 kb 生成，内容已在 kb 里查过
for f in repo_files():
    r = rel(f)
    if BLOCKED_FILE.search(f.name):
        err(r, 0, "仓库里不放 PDF、Excel、CSV、Word、PPT、压缩包等原件，请删除并改为在来源登记表写官方链接")
        continue
    if IMAGE_FILE.search(f.name):
        warn(r, 0, "仓库里有图片文件：确认不是法规、标准或检测报告的原件或截图，也不含公司名和报告号")
        continue
    if f.suffix.lower() not in TEXT_EXT or f == SELF or f in GENERATED or ".github" in f.parts and f.suffix == "":
        continue
    try:
        raw = f.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    allow_level = None  # 在“版权与保密规则”小节里时，记下该标题的级别
    for i, line in enumerate(raw.splitlines(), 1):
        if f.suffix.lower() == ".md":
            h = HEADING.match(line)
            if h:
                lvl = len(h.group(1))
                if RULES_HEADING.match(line):
                    allow_level = lvl
                elif allow_level is not None and lvl <= allow_level:
                    allow_level = None
        bare = URL_TOKEN.sub("", line)
        for pat in REPORT_NO:
            m = pat.search(bare)
            if m:
                err(r, i, "疑似实验室报告号（实验室资料只放去掉报告号和公司名的要点）：" + m.group(0))
                break
        m = BANNED.search(line)
        if m and (allow_level is None or f not in BANNED_ALLOWED_FILES):
            err(r, i, f"出现禁用词“{m.group(0)}”（零售商内部资料不用、不提，见“版权与保密规则”）")

# ---- 检查 10：GitHub Pages 入口 ----
for name in ("index.html", ".nojekyll", "handbook/index.html"):
    if not (ROOT / name).exists():
        err(ROOT / name, 0, "GitHub Pages 入口文件缺失")
root_index = ROOT / "index.html"
if root_index.exists():
    raw = root_index.read_text(encoding="utf-8")
    targets = re.findall(r'(?:href|src)="([^"]+)"|url=([^"\s;]+)|location\.replace\("([^"]+)"', raw)
    targets = sorted({next(t for t in g if t) for g in targets})
    if not any(t.split("#")[0] == "handbook/index.html" for t in targets):
        err(root_index, 0, "根目录 index.html 没有指向 handbook/index.html")
    for t in targets:
        if re.match(r"(https?:|mailto:|#|/)", t):
            if t.startswith("/"):
                err(root_index, 0, f"根目录 index.html 用了以 / 开头的绝对路径（Pages 项目站点下会失效）：{t}")
            continue
        if not (ROOT / t.split("#")[0]).exists():
            err(root_index, 0, f"根目录 index.html 的链接指向不存在的文件：{t}")
handbook_html = ROOT / "handbook" / "index.html"
if handbook_html.exists():
    hraw = re.sub(r"<script>.*?</script>|<style>.*?</style>", "", handbook_html.read_text(encoding="utf-8"), flags=re.S)
    for m in re.finditer(r"<(script|link|img|iframe|object|embed)\b[^>]*>", hraw, re.I):
        err(handbook_html, 0, "手册 HTML 从外部加载资源（应为单文件、离线可用）：" + m.group(0)[:80])
    for m in re.finditer(r'href="(?!#|https?:|mailto:)([^"]*)"', hraw):
        err(handbook_html, 0, f"手册 HTML 有站内相对链接（Pages 上可能失效，应改为 # 锚点或官方链接）：{m.group(1)}")

# ---- 检查 11：“截至”日期 ----
# 放宽一天：CI 按 UTC 算“今天”，东八区早上 8 点前写当天日期也不误报
today = (date.today() + timedelta(days=1)).isoformat()
status_md = KB / "00_project-status.md"
kb_ver = ""
if status_md in texts:
    m = re.search(r"^更新[:：]\s*(20\d\d-\d\d-\d\d)", "\n".join(texts[status_md]), re.M)
    kb_ver = m.group(1) if m else ""
for f, lines in texts.items():
    m = re.search(r"^截至[:：]\s*(20\d\d-\d\d-\d\d)", "\n".join(lines), re.M)
    if not m:
        continue
    if m.group(1) > today:
        err(f, 0, f"“截至”日期 {m.group(1)} 晚于今天（按 UTC 放宽一天，最晚 {today}）")
    elif kb_ver and m.group(1) > kb_ver:
        warn(f, 0, f"“截至” {m.group(1)} 晚于 00 进度表“更新” {kb_ver}（手册首页显示的资料库版本会偏旧）")

# ---- 检查 13：✅ 不能只靠工作人员指引或二手来源 ----
SKIP_MARK_CHECK = {SOURCES, KB / "00_project-status.md", KB / "README.md"}
MARK_SPLIT = re.compile(r"(✅|🟡|❓|💡)")


def mark_ids(line):
    """逐个 ✅ 找它管的来源编号：先看同一格里这个 ✅ 到下一个 ✅ / 🟡 / ❓ 之间（中间的 💡 不断开）；
    那里没有编号就看整行（表格里标记和来源编号常分在不同格）。"""
    cells = line.split("|") if line.lstrip().startswith("|") else [line]
    line_ids = [x for x in kb_rules.SRC_REF.findall(line) if x in grades]
    for cell in cells:
        parts = MARK_SPLIT.split(cell)
        for k in range(1, len(parts), 2):
            if parts[k] != "✅":
                continue
            text = parts[k + 1]
            j = k + 2
            while j < len(parts) and parts[j] == "💡":  # 💡 插在句中时，来源编号可能写在它后面
                text += parts[j + 1]
                j += 2
            ids = [x for x in kb_rules.SRC_REF.findall(text) if x in grades]
            yield ids or line_ids


for f, lines in texts.items():
    if f in SKIP_MARK_CHECK:
        continue
    for i, line in enumerate(lines, 1):
        if "✅" not in line:
            continue
        mixed_warned = False
        for ids in mark_ids(line):
            if ids and all(grades[x] in NOT_FOR_CHECK for x in ids):
                err(f, i, f"✅ 引用的来源全是 A-指引 / B / C 级（{'、'.join(sorted(set(ids)))}）：改 🟡 并写明性质，或补法规来源（README 规则 3）")
                break
            state_guide = sorted({x for x in ids if x.startswith("ST-") and grades[x] == "A-指引"})
            if not mixed_warned and state_guide and any(grades[x] == "A-法规" for x in ids):
                warn(f, i, f"同一个 ✅ 既引法规原文又引州主管部门页面（{'、'.join(state_guide)}）：确认 ✅ 的每一部分都有法规原文支持，只靠主管部门页面的部分拆出来标 🟡")
                mixed_warned = True

# ---- 检查 12：占位词 ----
# 用引号括起来的（如在说明文字里提到“待补”）不算
PLACEHOLDER = re.compile(r"(?<!“)(?:待补(?!充)|待写|占位|TODO|TBD|FIXME|XXX)(?!”)")
for f in sorted(files) + [ROOT / "README.md"]:
    lines = texts[f] if f in texts else strip_code(f.read_text(encoding="utf-8"))
    for i, line in enumerate(lines, 1):
        m = PLACEHOLDER.search(URL_TOKEN.sub("", line))
        if m:
            warn(f, i, f"占位词“{m.group(0)}”：公开前补完或改成 ❓ 并登记到 90 文件")

for e in errors:
    print("ERROR   " + e)
for w in warnings:
    print("WARNING " + w)
print(f"\n资料库文件 {len(files)} 个；来源登记 {len(registry)} 个；90 文件事项编号 {len(q_items)} 个")
print(f"错误 {len(errors)} 个，警告 {len(warnings)} 个")
sys.exit(1 if errors else 0)
