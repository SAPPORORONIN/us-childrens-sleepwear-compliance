# -*- coding: utf-8 -*-
"""从 kb/*.md 生成离线单文件 HTML 手册。

用法：python handbook/build_handbook.py             生成公开版并覆盖 handbook/index.html
      python handbook/build_handbook.py --internal  内部版：附录保留 00 进度表，不改写工作说明。只在本地看，不要提交
      python handbook/build_handbook.py --check     只检查：仓库里的 HTML 是否与资料库一致（忽略“本文件生成”日期），
                                                    不一致或有坏链接时退出码为 1，不写文件
输出：handbook/index.html（构建产物，禁止手改；改内容请改 kb/*.md 后重跑本脚本）
资料库是唯一内容来源：本脚本只做排版、链接和交互，不改写内容。
本脚本由 us-toy-compliance 的 build_handbook.py 改来，去掉了年龄标尺、年龄定位导读、一页速览、
潮玩产品卡和评审工作台这些玩具专用部分。编号规则在 scripts/kb_rules.py，与校验脚本共用。
"""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from markdown_it.common.utils import escapeHtml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KB = ROOT / "kb"
OUT = HERE / "index.html"
sys.path.insert(0, str(ROOT / "scripts"))
import kb_rules  # noqa: E402

TITLE = "美国儿童睡衣合规手册"
CHECK = "--check" in sys.argv
# 公开版（默认，GitHub Pages 发布的就是公开版）：附录不收 00 进度表；90 改名“未决问题”；
# 资料库里记录资料来路的工作说明（如“用户下载的”“用户提供的正本”）在渲染时改为中性措辞。资料库 md 不改。
PUBLIC = "--internal" not in sys.argv
PUBLIC_TITLES = {"90": "90 未决问题"}
# (正则, 替换)，按顺序执行；只处理工作痕迹，不碰“用户手册”“最终用户”等正文用语
PUBLIC_REWORD = [
    # 2026-12-19 起各批改用“负责人”记录资料来路（谁打印、谁粘贴、谁提供），公开版同样改为中性措辞。
    # “升级律师或负责人”（82 章，指品牌方的负责人）和“项目负责人定的规则”（README）不是工作说明，不改。
    # 读取渠道的工作用语（会话、代理、云端）改为中性说法，只说直连官方站点没成功；“经网页抓取工具读到存档副本”等实情保留。
    (r"本会话直连被(?:代理)?拦截", "直连官方站点未成功"),
    (r"因直连被(?:代理)?拦截", "因直连官方站点未成功"),
    (r"本会话直连([^被，。；|]*?)被代理拦截(?:（403）)?", r"直连\1未成功"),
    (r"本会话未能直连", "未能直连"),
    (r"云端会话连(\S+?)都被拦截（403）", r"\1都未能直连"),
    (r"拒绝云端自动读取", "拒绝自动读取"),
    # 资料库规则第 5 条点名的零售商：公开版网页改为“零售商”，仓库里的规则原文不动（负责人 2026-12-19 决定）
    # 正则里写成 [T] 是为了不让校验脚本的禁用词检查把这一行本身当成违规
    (r"(?<![A-Za-z])[T]arget(?![A-Za-z]) ?", "零售商"),
    (r"项目负责人定的规则，原样照录", "项目负责人定的规则，照录（网页版把零售商名称写作“零售商”）"),
    (r"经(?:他本人|负责人)更正作废", "经更正作废"),
    (r"负责人此前粘贴的", "此前粘贴的"),
    (r"负责人又粘贴了", "另有粘贴的"),
    (r"负责人给了 (\S+) 链接并粘贴", r"取得 \1 链接和粘贴的"),
    (r"负责人给的 ", " "),
        (r"由负责人 (20\d\d-\d\d-\d\d) 粘贴", r"为 \1 粘贴的文本"),
    (r"由负责人 (20\d\d-\d\d-\d\d) ", r"于 \1 "),
    (r"与负责人 (20\d\d-\d\d-\d\d) 提供的", r"与 \1 取得的"),
    (r"负责人 (20\d\d-\d\d-\d\d) 从", r" \1 从"),
    (r"（负责人提供，", "（"),
    (r"负责人提供了", "取得了"),
    (r"负责人提供的", ""),
    (r"负责人粘贴的第一句", "粘贴的文本第一句"),
    (r"负责人粘贴的", "粘贴的"),
    (r"由负责人从", "从"),
    (r"负责人从", "从"),
    (r"待负责人打印", "待打印"),
    (r"负责人打印件", "打印件"),
    (r"负责人打印(的|了)", r"打印\1"),
    (r"负责人在页面内", "在页面内"),
    (r"等待用户提供资料", "等待补充资料"),
    (r"需要用户决定", "需要决定"),
    (r"用户同意后下载", "下载"),
    (r"用户从", "从"),
    (r"用户已提供正本", "已取得正本"),
    (r"用户提供原文：", "原文："),
    (r"用户提供：", "原文："),
    (r"用户提供的", ""),
    (r"用户购买的正本|用户购买正本", "购买的正本"),
    (r"由用户下载", "需人工取得"),
    (r"用户下载被拦截", "人工取得被拦截"),
    (r"；用户下载）", "）"),
    (r"（用户下载）", ""),
    (r"用户下载的", ""),
    (r"用户下载", "取得"),
    (r"用户粘贴", "粘贴的文本"),
    (r"用户(决定|确定|确认)", r"\1"),
    (r"用户若有", "如有"),
    (r"由用户 (20\d\d-\d\d-\d\d) 决定", r"于 \1 决定"),
    (r"用户 (20\d\d-\d\d-\d\d) ", r"\1 "),
]

PUBLIC_NOTE = ("\n- 这是公开版：附录不收项目进度表；资料库里记录资料来路的工作说明（谁下载、谁提供了原文）"
               "改为中性措辞，事实、数值和来源编号不变。") if PUBLIC else ""


# 公开版自检：改写后仍留下的工作说明用词。ALLOW 里是正文用语，不算工作说明。
PUBLIC_LEFTOVER = re.compile(r"负责人|他本人|用户(?:提供|下载|粘贴|决定|确认|购买)|本会话|云端|被代理拦截|转贴|(?<![A-Za-z])[T]arget(?![A-Za-z])")
PUBLIC_LEFTOVER_ALLOW = re.compile(r"律师或负责人|项目负责人定的规则")


def public_leftovers(texts):
    out = []
    for key, text in texts.items():
        for n, line in enumerate(text.splitlines(), 1):
            for m in PUBLIC_LEFTOVER.finditer(PUBLIC_LEFTOVER_ALLOW.sub("", line)):
                out.append(f"{CTX.files.get(key, key)}:{n}:{m.group(0)}")
    return out


def public_text(text):
    for pat, rep in PUBLIC_REWORD:
        text = re.sub(pat, rep, text)
    return text


GEN_DATE = re.compile(r"本文件生成 \d{4}-\d{2}-\d{2}")

# ---------------------------------------------------------------- 章节编排
# (部分名, [(key, 文件名)])；key 用于锚点和“NN 文件”“NN §”引用。
# 各部分依次编为第 1、2… 部分，章编号“部分.序号”（如 2.1）由脚本按此处顺序生成；资料库文件编号不变。
PARTS = [
    ("产品判定", [("10", "10_sleepwear-determination.md")]),
    ("阻燃", [("20", "20_flammability-testing.md"),
            ("21", "21_tight-fitting-labeling.md"),
            ("22", "22_general-apparel-flammability-guaranty.md")]),
    ("CPSC 儿童产品要求", [("30", "30_cpsia.md"),
                       ("31", "31_phthalates-drawstrings.md"),
                       ("32", "32_testing-frequency-matrix.md"),
                       ("33", "33_mechanical-hazards.md")]),
    ("FTC 标签", [("40", "40_ftc-labeling.md")]),
    ("州法", [("50", "50_prop65.md"),
            ("51", "51_childrens-chemical-reporting.md"),
            ("52", "52_textile-pfas.md"),
            ("53", "53_flame-retardant-bans.md"),
            ("54", "54_state-obligation-matrix.md")]),
    ("召回", [("60", "60_recalls-reporting.md"),
            ("61", "61_post-market-obligations.md")]),
    ("进口", [("70", "70_country-of-origin.md"),
            ("80", "80_uflpa.md")]),
    ("审核工具", [("82", "82_supplier-document-checklist.md"),
                ("83", "83_label-master-table.md"),
                ("84", "84_compliance-calendar.md")]),
    ("附录", [("91", "91_glossary.md"),
            ("sources", "sources.md"),
            ("90", "90_open-questions.md"),
            ("00", "00_project-status.md"),
            ("readme", "README.md")]),
]
# kb/ 里不进手册的文件（范围外存档、内部草案等），写明原因。kb/ 里的 .md 必须在 PARTS 或这里出现，否则构建报错。
EXCLUDED = {}
if PUBLIC:
    PARTS = [(part, [(k, f) for k, f in items if k != "00"]) for part, items in PARTS]
    EXCLUDED = dict(EXCLUDED, **{"00_project-status.md": "公开版不收进度表"})

# 阅读编号：key -> "部分.序号"
NUM = {}
PART_NO = {}
for _p, (_part, _items) in enumerate(PARTS, 1):
    PART_NO[_part] = _p
    for _i, (_k, _f) in enumerate(_items, 1):
        NUM[_k] = f"{_p}.{_i}"


def part_label(part):
    return f"第 {PART_NO[part]} 部分 · {part}" if part in PART_NO else part


SRC_PREFIX = kb_rules.SRC_PREFIX
Q_PREFIX = kb_rules.Q_PREFIX
SRC_ROW = kb_rules.SRC_ROW
Q_ROW = kb_rules.Q_ROW
ID_TAIL = kb_rules.ID_TAIL

STATUS = {
    "✅": "ok", "🟡": "y", "❓": "q", "💡": "idea", "⛔": "out", "⭐": "star",
    "⚠️": "warn", "✔": "done", "❌": "no",
}

TOKEN_RE = re.compile(
    r"(?P<url>https?://[^\s<>\"'，；。、（）【】「」]+[^\s<>\"'，；。、（）【】「」.,;:)])|"
    r"(?P<src>(?<![A-Za-z0-9-])" + SRC_PREFIX + ID_TAIL + r"(?![0-9A-Za-z]))"
    r"|(?P<q>(?<![A-Za-z0-9-])" + Q_PREFIX + ID_TAIL + r"(?![0-9A-Za-z]))"
    r"|(?P<fref>(?<![\w.\-:/–~])\d\d[abc]?(?:\s?文件|(?=\s?(?:§|第\s?\d))))"
    r"|(?P<emo>⚠️|✅|🟡|❓|💡|⛔|⭐|✔|❌)"
)
CODE_FILE_RE = re.compile(r"^(\d\d[abc]?)_[\w.\-]+\.md$|^(sources|README)\.md$")


def chap_id(key):
    return "c-" + key


class Ctx:
    def __init__(self):
        self.src = {}        # id -> dict(file, grade, title, url)
        self.src_dups = []
        self.q = {}          # id -> text
        self.files = {}      # key -> filename
        self.titles = {}     # key -> h1 text
        self.unresolved = {}  # token -> count
        self.counts = {k: 0 for k in STATUS.values()}
        self.cur = None      # 当前渲染章节 key
        self.nolink = False  # 正在渲染链接文字：不再套链接
        self.heads = {}      # key -> [(id, 级别, 标题纯文本)]
        self.sec_used = []   # (目标, 解析到的标题)


CTX = Ctx()
MISMATCH = []  # (章节, 原文标记数, 渲染出的标记数)


def cells(line):
    s = line.strip()
    if not s.startswith("|"):
        return None
    parts = [c.strip() for c in s.strip("|").split("|")]
    return parts


def scan_registries(texts):
    for key, text in texts.items():
        for line in text.splitlines():
            c = cells(line)
            if not c or len(c) < 2:
                continue
            m = SRC_ROW.match(c[0])
            if m:
                sid = m.group(1)
                rec = {"file": key, "grade": c[1] if len(c) > 1 else "",
                       "title": c[2] if len(c) > 2 else "",
                       "url": c[3] if len(c) > 3 else ""}
                if sid in CTX.src:
                    CTX.src_dups.append((sid, CTX.src[sid]["file"], key))
                else:
                    CTX.src[sid] = rec
            if key == "90":
                m = Q_ROW.match(c[0])
                if m and m.group(1) not in CTX.q:
                    CTX.q[m.group(1)] = c[1]


def plain(s):
    s = re.sub(r"\*\*|~~|`", "", s)
    return s


def link_token(m):
    g = m.lastgroup
    t = m.group(0)
    if CTX.nolink and g in ("url", "src", "q", "fref"):
        return t
    if g == "src":
        rec = CTX.src.get(t)
        if not rec:
            CTX.unresolved[t] = CTX.unresolved.get(t, 0) + 1
            return t
        tip = f"{t} · {plain(rec['grade'])} · {plain(rec['title'])}"
        return (f'<a class="sref" href="#src-{t}" title="{html.escape(tip, quote=True)}">{t}</a>')
    if g == "q":
        txt = CTX.q.get(t)
        if txt is None:
            return t
        tip = f"{t} · {plain(txt)}"
        return f'<a class="qref" href="#q-{t}" title="{html.escape(tip[:300], quote=True)}">{t}</a>'
    if g == "fref":
        # “07 文件” → “第 5.2 章”；“07 §1” → “5.2 §1”（显示阅读编号，悬停显示资料库文件编号）
        key = re.match(r"\d\d[abc]?", t).group(0)
        if key not in CTX.files or key not in NUM:
            return t
        disp = f"第 {NUM[key]} 章" if "文件" in t else NUM[key]
        if CTX.nolink or key == CTX.cur:
            return disp
        tip = f"资料库 {key} 文件 · {CTX.titles.get(key, '')}"
        return f'<a class="fref" href="#{chap_id(key)}" title="{html.escape(tip, quote=True)}">{disp}</a>'
    if g == "url":
        u = html.unescape(t)
        return f'<a class="url" href="{html.escape(u, quote=True)}" target="_blank" rel="noopener">{t}</a>'
    if g == "emo":
        cls = STATUS[t]
        CTX.counts[cls] += 1
        return f'<span class="st st-{cls}">{t}</span>'
    return t


def render_text(self, tokens, idx, options, env):
    CTX.nolink = bool(tokens[idx].meta.get("nolink"))
    out = TOKEN_RE.sub(link_token, escapeHtml(tokens[idx].content))
    CTX.nolink = False
    return out


def render_code_inline(self, tokens, idx, options, env):
    content = tokens[idx].content
    m = CODE_FILE_RE.match(content.strip())
    esc = escapeHtml(content)
    if m:
        key = m.group(1) or ("sources" if m.group(2) == "sources" else "readme")
        if key in CTX.files:
            return f'<a class="fref" href="#{chap_id(key)}"><code>{esc}</code></a>'
    return f"<code>{esc}</code>"


MD = MarkdownIt("commonmark", {"html": False, "breaks": True}).enable(["table", "strikethrough"])
MD.add_render_rule("text", render_text)
MD.add_render_rule("code_inline", render_code_inline)


def index_headings(key, text):
    """预先登记每章的标题和 id（与 render_md 的编号规则一致），供“#sec:”小节链接解析。"""
    tokens = MD.parse(text)
    out = []
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open":
            out.append((f"{key}-h{len(out) + 1}", int(tok.tag[1]), plain(tokens[i + 1].content).strip()))
    CTX.heads[key] = out


def resolve_sec(target):
    """#sec:KEY/标题开头[::下级标题开头] → 标题 id。先按“开头是”匹配，再按“包含”匹配；找不到就报错。"""
    key, _, path = target.partition("/")
    heads = CTX.heads.get(key)
    if heads is None:
        raise SystemExit(f"小节链接：没有这一章 {key}（{target}）")
    start, hit = 0, None
    for needle in path.split("::"):
        found = next((j for j in range(start, len(heads)) if heads[j][2].startswith(needle)), None)
        if found is None:
            found = next((j for j in range(start, len(heads)) if needle in heads[j][2]), None)
        if found is None:
            raise SystemExit(f"小节链接找不到标题：{target}")
        start, hit = found + 1, heads[found]
    CTX.sec_used.append((target, hit[2]))
    return hit[0]


def render_md(text, key, toc):
    """渲染一个 md；给标题、来源行、待查行加锚点；收集 h2/h3 目录。"""
    CTX.cur = key
    tokens = MD.parse(text)
    n = 0
    for i, tok in enumerate(tokens):
        if tok.type == "inline" and tok.children:
            depth = 0
            for ch in tok.children:
                if ch.type == "link_open":
                    depth += 1
                    href = unquote(ch.attrGet("href") or "")
                    if href.startswith("#sec:"):
                        ch.attrSet("href", "#" + resolve_sec(href[5:]))
                        ch.attrSet("class", "fref")
                elif ch.type == "link_close":
                    depth -= 1
                elif depth and ch.type == "text":
                    ch.meta["nolink"] = True
        if tok.type == "heading_open":
            n += 1
            hid = f"{key}-h{n}"
            tok.attrSet("id", hid)
            lvl = int(tok.tag[1])
            if toc is not None and lvl in (2, 3):
                t = plain(tokens[i + 1].content)
                t = re.sub(r"\[(?:[A-Z0-9]+-\d+[a-z]?)\]|⚠️|✅|🟡|❓|💡|⛔|⭐|✔|❌", "", t)
                toc.append((lvl, re.sub(r"\s+", " ", t).strip(), hid))
        elif tok.type == "tr_open":
            # 第一个单元格内容
            j = i + 1
            while j < len(tokens) and tokens[j].type not in ("inline", "tr_close"):
                j += 1
            if j < len(tokens) and tokens[j].type == "inline":
                first = tokens[j].content.strip()
                m = SRC_ROW.match(first)
                if m and CTX.src.get(m.group(1), {}).get("file") == key:
                    tok.attrSet("id", "src-" + m.group(1))
                    tok.attrSet("class", "srcrow")
                elif key == "90":
                    m = Q_ROW.match(first)
                    if m:
                        tok.attrSet("id", "q-" + m.group(1))
                        tok.attrSet("class", "qrow")
    out = MD.renderer.render(tokens, MD.options, {})
    # 任务清单
    out = re.sub(r"<li>\[ \] ?", '<li class="task"><input type="checkbox" class="tk"> ', out)
    out = re.sub(r"<li>\[x\] ?", '<li class="task"><input type="checkbox" class="tk" checked> ', out)
    # 表格横向滚动
    out = out.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
    return out


def lawyer_items():
    """90 文件“## B. 需要律师意见”一节中各表“涉及”列 → 每章的待律师意见条目。没有这一节时返回空。"""
    text = (KB / "90_open-questions.md").read_text(encoding="utf-8")
    found = re.search(r"^## B\. 需要律师意见.*?(?=^## |\Z)", text, re.S | re.M)
    per = {}
    if not found:
        return per
    sec = found.group(0)
    for line in sec.splitlines():
        c = cells(line)
        if not c or not Q_ROW.match(c[0]):
            continue
        qid = Q_ROW.match(c[0]).group(1)
        for k in re.findall(r"\d\d[abc]?", c[-1]):
            per.setdefault(k, []).append((qid, plain(c[1])))
    return per


def meta_line(text, label):
    m = re.search(r"^" + label + r"[:：]\s*(.+)$", text, re.M)
    return m.group(1).strip() if m else ""




EMO_RE = re.compile(r"⚠️|✅|🟡|❓|💡|⛔|⭐|✔|❌")


def inline(s):
    CTX.cur = "inline"
    return MD.renderInline(s)

def split_code(key, title):
    if title.startswith(key + " "):
        return key, title[len(key) + 1:]
    return "", title


def disp_title(key):
    """阅读编号 + 章名（不带资料库文件编号）"""
    return f"{NUM[key]} {split_code(key, CTX.titles[key])[1]}"


def chips(key, text, n_src):
    n = {k: 0 for k in ("✅", "🟡", "❓", "💡")}
    for m in EMO_RE.findall(text):
        if m in n:
            n[m] += 1
    out = []
    asof = meta_line(text, "截至")
    if asof:
        out.append(f'<span class="chip">截至 {html.escape(asof[:40])}</span>')
    if n_src:
        label = "登记来源" if key == "sources" else "引用来源"
        out.append(f'<span class="chip">{label} {n_src} 条</span>')
    names = {"✅": "已核原文", "🟡": "二手", "❓": "未查到", "💡": "推理 / 建议"}
    cls = {"✅": "ok", "🟡": "y", "❓": "q", "💡": "idea"}
    for k, v in n.items():
        if v:
            out.append(f'<span class="chip c-{cls[k]}" title="{names[k]}：本章出现 {v} 处">{k} {v}</span>')
    return "".join(out), n




def main():
    texts = {}
    order = []
    part_of = {}
    listed = set()
    for part, items in PARTS:
        for key, fn in items:
            p = KB / fn
            if not p.exists():
                raise SystemExit(f"缺文件：{p}")
            listed.add(fn)
            texts[key] = p.read_text(encoding="utf-8")
            if PUBLIC:
                texts[key] = public_text(texts[key])
            CTX.files[key] = fn
            m = re.search(r"^# (.+)$", texts[key], re.M)
            CTX.titles[key] = plain(m.group(1)) if m else fn
            if PUBLIC and key in PUBLIC_TITLES:
                CTX.titles[key] = PUBLIC_TITLES[key]
            order.append(key)
            part_of[key] = part
    orphans = sorted(p.name for p in KB.glob("*.md") if p.name not in listed and p.name not in EXCLUDED)
    if orphans:
        raise SystemExit("kb/ 里有文件既不在 PARTS 也不在 EXCLUDED：" + "、".join(orphans))
    scan_registries(texts)
    for k in order:
        index_headings(k, texts[k])
    lawyer = lawyer_items()
    src_count = {}
    for k in order:
        if k == "sources":
            src_count[k] = len(CTX.src)
        else:
            src_count[k] = len(set(kb_rules.SRC_REF.findall(texts[k])))

    nav = []      # (part, [(key, title, toc)])
    sections = []  # (key, title, html)

    # ---- 首页
    status_text = (KB / "00_project-status.md").read_text(encoding="utf-8")
    kb_date = meta_line(status_text, "更新")[:10]
    scope = meta_line(status_text, "范围")
    reader = meta_line(status_text, "读者")
    if not (kb_date and scope and reader):
        raise SystemExit("00_project-status.md 缺“更新：”“范围：”“读者：”行（首页要用）")
    rule2 = re.search(r"^2\. \*\*来源等级\*\*.*\n((?:   - .*\n)+)", texts["readme"], re.M)
    rule3 = re.search(r"^3\. \*\*状态标记\*\*.*\n((?:   - .*\n)+)", texts["readme"], re.M)
    if not (rule2 and rule3):
        raise SystemExit("kb/README.md 缺规则 2“来源等级”或规则 3“状态标记”（首页要用）")
    info_md = [
        f"""## 这本手册怎么来的

- 全部内容由 `kb/` 资料库的 Markdown 文件自动生成，没有另外改写。资料库更新后重新运行 `handbook/build_handbook.py` 即可。{PUBLIC_NOTE}
- 每章开头的“截至”日期是该章内容的核对日期。法规会变，引用前请看日期。
- 来源编号（形如 FF-xx、CP-xx）可以点击，跳到附录的来源登记表；鼠标停在编号上会显示来源标题。
- 待查和待律师意见的编号（如 Q-01）可以点击，跳到附录“{disp_title("90")}”。
- 章节按阅读顺序编号。资料库文件编号保留在每章开头的文件名里，对照表在本页最后。
""",
        f"""## 标记说明（资料库规则原文）

- {rule3.group(0).split(". ", 1)[1]}
- {rule2.group(0).split(". ", 1)[1]}""",
        f"""## 怎么用

- **查某个问题**：用顶部搜索框，搜全部章节。
- **核对来源**：点来源编号看登记表里的官方链接、条款号和原句摘录，以官方原文为准。
- **区分事实和判断**：顶部“标出 💡”会把含 💡（推理 / 建议，非法规事实）的段落和表格行标黄；“标出 ❓”标出尚未查清的内容。
- **看还没查清的问题**：附录“{disp_title("90")}”。
""",
    ]
    # 首页“从哪里开始”：按审核任务指路，只放章节链接，不写法规内容
    def go(k):
        return f"[{disp_title(k)}](#{chap_id(k)})"
    start_md = f"""- **审一款儿童睡衣**：先看 {go("10")}，定下是不是睡衣、归哪一类；再按 {go("82")} 逐组审文件，标签对照 {go("83")}。
- **安排测试和证书**：{go("32")}；阻燃要求见 {go("20")}、{go("21")}，一般服装见 {go("22")}；铅、追踪标签和 CPC 见 {go("30")}；小零件和附件脱落见 {go("33")}。
- **查州法**：先看 {go("54")}，各州细节在第 {PART_NO["州法"]} 部分各章。
- **出了问题（投诉、伤害报告、召回）**：{go("60")}、{go("61")}。
- **看日期**：{go("84")}。
"""
    CTX.files["home"] = "（首页）"
    tot = {k: 0 for k in kb_rules.STATUS_MARKS}
    for k in order:
        for m in EMO_RE.findall(texts[k]):
            if m in tot:
                tot[m] += 1
    figs = [(str(len(order)), "章", "资料库文件"), (str(len(CTX.src)), "条", "登记来源"),
            (str(tot["✅"]), "处", "✅ 已核对原文"), (str(tot["🟡"]), "处", "🟡 仅二手来源 / 未复核"),
            (str(tot["❓"]), "处", "❓ 暂时查不到"), (str(tot["💡"]), "处", "💡 推理 / 建议")]
    fig_html = "".join(
        f'<div class="fig"><b>{a}<small>{u}</small></b><span>{html.escape(l)}</span></div>' for a, u, l in figs)
    part_cards = []
    kbmap = []
    for part, items in PARTS:
        keys = [k for k, _ in items]
        lis = "".join(
            f'<a href="#{chap_id(k)}"><span class="code">{NUM[k]}</span>'
            f'<span>{html.escape(disp_title(k).split(" ", 1)[1])}</span></a>' for k in keys)
        part_cards.append(f'<div class="pcard"><h3>{html.escape(part_label(part))}</h3>{lis}</div>')
        for k in keys:
            kbmap.append(f'<tr><td>{NUM[k]}</td><td><code>{html.escape(CTX.files[k])}</code></td>'
                         f'<td><a class="fref" href="#{chap_id(k)}">{html.escape(disp_title(k).split(" ", 1)[1])}</a></td></tr>')
    disc = (f'本手册不构成法律意见。内容截至资料库日期 {html.escape(kb_date)}，法规会变，'
            '一切以官方原文为准；💡 标记的内容属于编者个人判断，未经律师确认。')
    home_html = (
        f'<aside class="disc disc-top" role="note"><b>免责声明</b><div>{disc}</div></aside>'
        '<div class="hero">'
        f'<div class="hero-t"><h1 id="home-h1">{TITLE}</h1>'
        f'<p class="lede">{inline(scope)}</p>'
        f'<p class="sub">读者：{inline(reader)}</p>'
        f'<p class="sub">资料库版本 {kb_date}　本文件生成 {date.today().isoformat()}</p>'
        '<div class="hero-go"><a class="btn" href="#home-start">从哪里开始</a>'
        '<a class="btn ghost" href="#c-readme">资料库规则</a>'
        '<a class="btn ghost" href="#c-sources">来源登记表</a>'
        '<a class="btn ghost" href="#c-90">未决问题</a></div></div>'
        f'<div class="figs">{fig_html}<p class="figs-n">✅🟡❓💡 为资料库中标记出现的次数</p></div>'
        '</div>'
        '<section class="hsec"><h2 id="home-start">从哪里开始</h2>'
        f'<div class="icard">{render_md(start_md, "homestart", None)}</div></section>'
        f'<section class="hsec"><h2 id="home-parts">章节</h2><div class="pcards">{"".join(part_cards)}</div></section>'
        '<section class="hsec info">' + "".join(
            f'<div class="icard">{render_md(m, "home" + str(i), None)}</div>' for i, m in enumerate(info_md)) +
        '</section>'
        '<section class="hsec"><h2 id="home-kbmap">章节编号对照</h2>'
        '<p class="from">左列是手册里的阅读编号，中列是 kb 资料库的文件名（内部引用、表格“涉及”列用的是文件编号）。</p>'
        f'<div class="tw"><table><thead><tr><th>阅读编号</th><th>资料库文件</th><th>章名</th></tr></thead>'
        f'<tbody>{"".join(kbmap)}</tbody></table></div></section>')
    sections.append(("home", "首页", home_html))
    nav.append(("开始", [("home", "首页", [])]))

    # ---- 正文章节
    for part, items in PARTS:
        entries = []
        for key, fn in items:
            toc = []
            body = render_md(texts[key], key, toc)
            raw_n = len(EMO_RE.findall(texts[key]))
            got_n = body.count('class="st st-')
            if raw_n != got_n:
                MISMATCH.append((key, raw_n, got_n))
            # 取出 h1，放进章头
            m = re.match(r'\s*<h1 id="([^"]+)">(.*?)</h1>\s*', body, re.S)
            h1_id, h1_inner = (m.group(1), m.group(2)) if m else (f"{key}-h1", html.escape(CTX.titles[key]))
            if m:
                body = body[m.end():]
            code, _ = split_code(key, CTX.titles[key])
            if code and h1_inner.startswith(code + " "):
                h1_inner = h1_inner[len(code) + 1:]
            chip_html, _n = chips(key, texts[key], src_count.get(key, 0))
            banner = ""
            if key in lawyer:
                lis = "".join(
                    f'<li><a class="qref" href="#q-{q}">{q}</a> {html.escape(t[:120])}{"…" if len(t) > 120 else ""}</li>'
                    for q, t in lawyer[key])
                banner = (f'<aside class="lawyer"><b>本章涉及待律师意见的判断</b>'
                          f'<span>摘自 {NUM["90"]}（资料库 90 文件）B 部分；💡 判断在律师背书前不作为审核标准</span><ul>{lis}</ul></aside>')
            head = (f'<header class="chead"><div class="crumb">{html.escape(part_label(part))}</div>'
                    f'<div class="ctl"><span class=code>{NUM[key]}</span><h1 id="{h1_id}">{h1_inner}</h1></div>'
                    f'<div class="cmeta">{chip_html}<span class="chip file"><code>kb/{fn}</code></span></div></header>')
            sections.append((key, disp_title(key), head + banner + f'<div class="md">{body}</div><!--/md-->'))
            entries.append((key, CTX.titles[key], toc))
        nav.append((part, entries))

    # ---- 上一章 / 下一章
    seq = [k for k, _, _ in sections]
    titles = {k: t for k, t, _ in sections}
    final = []
    for i, (k, t, b) in enumerate(sections):
        pn = '<nav class="pn">'
        if i > 0:
            p = seq[i - 1]
            pn += f'<a class="prev" href="#{chap_id(p)}"><small>上一章</small><b>{html.escape(titles[p])}</b></a>'
        else:
            pn += '<span></span>'
        if i < len(seq) - 1:
            q = seq[i + 1]
            pn += f'<a class="next" href="#{chap_id(q)}"><small>下一章</small><b>{html.escape(titles[q])}</b></a>'
        pn += '</nav>'
        final.append((k, t, b + pn))

    # ---- 组装
    nav_html = []
    for gi, (part, entries) in enumerate(nav, 1):
        # 每个板块一个分组，颜色在 handbook.css 的 .g1–.g9（g1 = 开始，g2 起依次为第 1、2… 部分）
        if gi > 1:
            nav_html.append('</div>')
        nav_html.append(f'<div class="ng g{gi}"><div class="np">{html.escape(part_label(part))}</div>')
        for key, title, toc in entries:
            code, rest = split_code(key, title)
            code = NUM.get(key, code)
            sub = "".join(
                f'<a class="nh nh{lvl}" href="#{hid}">{html.escape(t)}</a>' for lvl, t, hid in toc)
            nav_html.append(
                f'<div class="nc" data-key="{key}"><a class="nt" href="#{chap_id(key)}" title="双击收起 / 展开小标题">'
                f'<span class="code">{html.escape(code)}</span><span class="tt">{html.escape(rest)}</span></a>'
                f'<div class="nsub">{sub}</div></div>')
    if nav:
        nav_html.append('</div>')
    sec_html = "\n".join(
        f'<section class="chap" id="{chap_id(k)}" data-key="{k}" data-title="{html.escape(t, quote=True)}">{b}'
        + ('' if k == 'home' else f'<aside class="disc disc-foot" role="note"><b>免责声明</b><div>{disc}</div></aside>')
        + '</section>'
        for k, t, b in final)

    css = (HERE / "handbook.css").read_text(encoding="utf-8")
    js = (HERE / "handbook.js").read_text(encoding="utf-8")
    mark = ('<svg class="mark" viewBox="0 0 28 28" aria-hidden="true">'
            '<rect x="3" y="6" width="22" height="3" rx="1.5" class="m1"/>'
            '<rect x="3" y="12.5" width="15" height="3" rx="1.5" class="m1"/>'
            '<rect x="3" y="19" width="9" height="3" rx="1.5" class="m1"/>'
            '<rect x="20" y="3" width="2.4" height="22" rx="1.2" class="m2"/></svg>')
    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<style>{css}</style></head>
<body>
<header class="top">
  <button id="navbtn" class="ib" aria-label="目录"><span></span><span></span><span></span></button>
  <a class="brand" href="#c-home">{mark}<span class="bt">{TITLE}</span><span class="ver">资料库 {html.escape(kb_date[:10])}</span></a>
  <div class="search"><input id="q" type="search" placeholder="搜索全部章节" autocomplete="off"><kbd>/</kbd></div>
  <div class="tools">
    <label class="tg"><input type="checkbox" id="hl-idea"><span>标出 💡</span></label>
    <label class="tg"><input type="checkbox" id="hl-q"><span>标出 ❓</span></label>
    <button id="printbtn" class="ib txt" title="打印本章">打印本章</button>
  </div>
  <div id="prog"></div>
</header>
<nav id="nav">{''.join(nav_html)}</nav>
<main id="main">
<div id="results" hidden></div>
{sec_html}
</main>
<button id="totop" aria-label="回到顶部" hidden>↑</button>
<script>{js}</script>
</body></html>
"""
    stale = False
    if CHECK:
        old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        stale = GEN_DATE.sub("", old) != GEN_DATE.sub("", page)
        print(f"检查模式：未写文件；仓库中的 HTML {'与资料库不一致，请重跑本脚本并提交' if stale else '与资料库一致'}")
    else:
        OUT.write_text(page, encoding="utf-8", newline="\n")
        if not PUBLIC:
            print("注意：这是内部版，只在本地看，不要提交；提交前请不带 --internal 重新生成公开版。")

    # ---- 自检报告
    print(f"输出：{OUT.relative_to(ROOT)}  ({len(page.encode('utf-8'))/1024:.0f} KB，{'公开版' if PUBLIC else '内部版'})")
    print(f"章节 {len(sections)}；来源登记 {len(CTX.src)}；待查登记 {len(CTX.q)}")
    print("资料库标记计数：", json.dumps(tot, ensure_ascii=False))
    print("各章 ✅🟡❓💡 等标记与原文数量不一致（多为代码块内不着色）：", MISMATCH or "无")
    if CTX.src_dups:
        print("来源编号重复登记（只链接到第一处）：", CTX.src_dups)
    if CTX.unresolved:
        print("未找到登记行的来源编号：", json.dumps(CTX.unresolved, ensure_ascii=False))
    nojs = re.sub(r"<script>.*?</script>", "", page, flags=re.S)
    ids = re.findall(r'\sid="([^"]+)"', nojs)
    dup_ids = sorted({i for i in ids if ids.count(i) > 1})
    hrefs = re.findall(r'href="#([^"]+)"', nojs)
    broken = sorted({h for h in hrefs if h not in set(ids)})
    print(f"内部链接 {len(hrefs)}，坏链接 {len(broken)}", broken[:30])
    print("重复的 id：", dup_ids[:20] or "无")
    print(f"小节链接（#sec:）{len(CTX.sec_used)} 个，全部解析成功")
    # 统一章节模板：一页结论 → 适用范围 → 要求 → 对审核的含义 → 待查 → 来源
    # 附录不套模板；以后的工具类章节（供应商文件审核清单、标签总表）加进 TPL_SKIP。
    TPL = ["一页结论", "适用范围", "要求", "对审核的含义", "待查", "来源"]
    TPL_SKIP = {"91", "sources", "90", "00", "readme", "82", "83", "84"}
    bad = []
    for k in [k for _p, items in PARTS for k, _f in items if k not in TPL_SKIP]:
        h2 = re.findall(r"^## (.+)$", texts[k], re.M)
        pos = [next((i for i, h in enumerate(h2) if w in h), None) for w in TPL[:-1]]
        # “来源”取最后一个（正文标题里可能出现“官方来源”等字样）
        pos.append(next((i for i in range(len(h2) - 1, -1, -1) if "来源" in h2[i]), None))
        if None in pos or pos != sorted(pos):
            bad.append(f"{k}:{['缺' + w if q is None else w for w, q in zip(TPL, pos)]}")
    print("统一模板顺序不符的章：", bad or "无")
    leftovers = public_leftovers(texts) if PUBLIC else []
    print("公开版仍留下的工作说明用词（补 PUBLIC_REWORD）：", leftovers[:20] or "无")
    if CHECK and (stale or broken or dup_ids or CTX.unresolved or leftovers):
        sys.exit(1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
