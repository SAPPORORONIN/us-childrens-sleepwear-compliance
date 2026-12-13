# -*- coding: utf-8 -*-
"""资料库编号规则：校验脚本和构建脚本共用这一份，改编号前缀只改这里（并同步 kb/README.md 的前缀表）。

只用 Python 标准库。
"""
import re

# 来源编号前缀（全部登记在 kb/sources.md 一张表里）。
# 顺序有讲究：长前缀放前面，避免 “ST2” 之类被 “ST” 先匹配。
SRC_PREFIXES = {
    "FF": "阻燃（易燃性）：16 CFR 1610、1615、1616，相关联邦公报和 CPSC 指南",
    "CP": "CPSC / CPSIA：铅、邻苯、追踪标签、第三方测试、CPC，及 CPSC 其他儿童产品规则",
    "FT": "FTC：纺织品纤维成分标签（16 CFR 303）、护理标签（16 CFR 423）等",
    "ST": "州法：Prop 65、儿童产品化学品申报、纺织品 PFAS、阻燃剂禁令等",
    "RC": "召回和上市后报告",
    "CO": "原产国标识",
    "FL": "强迫劳动进口禁令与 UFLPA",
}
# 90 文件的事项编号前缀（不是来源）
Q_PREFIXES = {
    "Q": "待查问题",
    "L": "需要律师意见",
    "D": "需要决定",
    "U": "等待补充资料",
}

SRC_PREFIX = "(?:" + "|".join(sorted(SRC_PREFIXES, key=len, reverse=True)) + ")"
Q_PREFIX = "(?:" + "|".join(sorted(Q_PREFIXES, key=len, reverse=True)) + ")"
ID_TAIL = r"-\d{2,3}"

SRC_REF = re.compile(r"(?<![A-Za-z0-9\-])(" + SRC_PREFIX + ID_TAIL + r")(?![0-9A-Za-z])")
Q_REF = re.compile(r"(?<![A-Za-z0-9\-])(" + Q_PREFIX + ID_TAIL + r")(?![0-9A-Za-z])")
# 表格第一格就是编号的行，即登记行（允许加粗、方括号、删除线）
SRC_ROW = re.compile(r"^\*{0,2}\[?(" + SRC_PREFIX + ID_TAIL + r")\]?\*{0,2}$")
Q_ROW = re.compile(r"^~{0,2}\*{0,2}(" + Q_PREFIX + ID_TAIL + r")\*{0,2}~{0,2}$")

# 状态标记
STATUS_MARKS = ["✅", "🟡", "❓", "💡"]
