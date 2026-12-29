#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
spec-forge —— 模糊需求转精确规格书
日更三作 ThreeADay · 日更三个 AI 项目，成败都公开

纯 Python 标准库，无需联网 / API key。
子命令:
  new "模糊需求" [-o 输出文件]   生成规格书骨架 Markdown，并标出模糊词、生成追问
  check 文件.md [--threshold 80] [--json]  完整度评分 0-100，低于阈值退出码非 0（CI 可用）
  examples                       输出内置示例
"""
import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------- 模糊词表
# 词 -> 追问模板。注意长词在前，避免「快速」被「快」重复计数时误判次数。
FUZZY_QUESTIONS = {
    "尽快": "「尽快」具体是哪一天/几点前？逾期有什么后果？",
    "快速": "「快速」指响应时间多少毫秒/秒？在什么数据量下测？",
    "好用": "「好用」由谁判断？完成哪个任务算好用，有无步数/时长上限？",
    "智能": "「智能」具体自动做什么？输入什么、输出什么、错了怎么办？",
    "等等": "「等等」后面还有哪些？请逐条列全，未列的是否不在范围内？",
    "友好": "「友好」指什么可观察行为？例如报错是否给出下一步操作？",
    "稳定": "「稳定」指可用率多少（如 99.9%）？统计周期多长？",
    "高效": "「高效」比现在快多少？用什么指标（耗时/吞吐）衡量？",
    "简单": "「简单」指几步内完成？目标用户需要什么前置知识？",
    "方便": "「方便」具体省了哪一步？和现状相比少几次点击/输入？",
    "差不多": "「差不多」允许的误差范围是多少？超出如何处理？",
    "大概": "「大概」请给确切数字或区间，区间上下限各是多少？",
    "尽量": "「尽量」做不到时可接受的底线是什么？谁来判定？",
    "适当": "「适当」由什么规则决定？请写成可执行的判断条件。",
    "合理": "「合理」的判定标准是什么？请给例子和反例各一个。",
    "及时": "「及时」是事件发生后多久内？超时是否告警？",
    "灵活": "「灵活」指哪些项可配置？配置项清单和默认值是什么？",
    "完善": "「完善」包含哪些功能点？请逐条列出验收方式。",
    "优化": "「优化」优化哪个指标？从多少到多少算达标？",
    "支持": "「支持」到什么程度？只读、读写，还是含异常情况？",
    "快": "「快」指多少毫秒/秒内？在什么设备和数据量下？",
    "好": "「好」好在哪里？请换成可测量的指标或具体例子。",
}
# 长词优先匹配
FUZZY_WORDS = sorted(FUZZY_QUESTIONS, key=len, reverse=True)

REQUIRED_SECTIONS = [
    "背景", "目标用户", "功能需求", "非功能需求", "数据口径",
    "边界与异常", "验收条件", "不在范围内", "待确认问题",
]
# 章节别名（标题里含任一即算命中该字段）
SECTION_ALIASES = {
    "背景": ["背景", "问题背景"],
    "目标用户": ["目标用户", "用户与场景", "使用者"],
    "功能需求": ["功能需求"],
    "非功能需求": ["非功能需求", "性能与约束"],
    "数据口径": ["数据口径", "数据定义", "口径"],
    "边界与异常": ["边界与异常", "异常处理", "边界情况"],
    "验收条件": ["验收条件", "验收标准"],
    "不在范围内": ["不在范围内", "非目标", "范围外"],
    "待确认问题": ["待确认问题", "待确认", "开放问题"],
}
PLACEHOLDERS = ["待填", "TODO", "TBD", "XXX", "<填写", "（填写", "待补充"]
EXCEPTION_KEYWORDS = ["失败", "错误", "异常", "为空", "空值", "超时", "无权限",
                      "不存在", "重复", "超限", "中断", "回滚", "重试", "降级"]


def find_fuzzy(text):
    """返回 {模糊词: 出现次数}。长词优先并遮罩已匹配区域，避免重复计数。"""
    masked = list(text)
    found = {}
    for word in FUZZY_WORDS:
        start = 0
        while True:
            idx = "".join(masked).find(word, start)
            if idx == -1:
                break
            found[word] = found.get(word, 0) + 1
            for i in range(idx, idx + len(word)):
                masked[i] = "\u0000"
            start = idx + len(word)
    return found


def questions_for(text):
    """根据文本中的模糊词生成追问列表。"""
    return [(w, FUZZY_QUESTIONS[w]) for w in find_fuzzy(text)]


# ---------------------------------------------------------------- 骨架生成
def generate_skeleton(requirement, title=None):
    title = title or "未命名需求"
    fuzzy = find_fuzzy(requirement)
    if fuzzy:
        fuzzy_lines = "\n".join(
            f"- 模糊词「{w}」出现 {c} 次 → 追问：{FUZZY_QUESTIONS[w]}"
            for w, c in fuzzy.items())
    else:
        fuzzy_lines = "- 未检出内置模糊词表中的词；仍请逐项核对下面的字段是否可测。"
    questions = "\n".join(f"- [ ] {q}" for _, q in questions_for(requirement)) \
        or "- [ ] （填写：还有哪些信息没确认？负责人和确认期限是什么？）"
    return f"""# 规格书：{title}

> 原始模糊需求：{requirement}
> 由 spec-forge 生成骨架。把每处「待填」换成可验收的事实后，用
> `python3 spec_forge.py check 本文件.md` 自查完整度。

## 模糊词检出与追问

{fuzzy_lines}

## 背景

- 现状：（待填：现在谁在什么场景下遇到什么问题？）
- 证据：（待填：数据/反馈/日志，注明来源和时间范围；没有就写「无数据，属假设」）
- 不做的代价：（待填：量化，如每周多花 X 小时 / 每月损失 X 元）

## 目标用户

- 主要用户：（待填：角色 + 规模，如「独立开发者，约 50 人」）
- 使用场景：（待填：何时、何地、用什么设备触发）
- 不是给谁用的：（待填）

## 功能需求

| 编号 | 功能 | 输入 | 输出 | 规则 |
|---|---|---|---|---|
| F1 | （待填） | （待填） | （待填） | （待填：判断条件写成可执行规则） |
| F2 | （待填） | （待填） | （待填） | （待填） |

## 非功能需求

- 性能：（待填：如「1000 条数据下，列表接口 P95 ≤ 300ms」）
- 可用性：（待填：如「月可用率 ≥ 99.9%，维护窗口除外」）
- 安全与权限：（待填：谁能看/改什么，敏感数据如何处理）
- 兼容：（待填：浏览器/系统/版本范围）

## 数据口径

| 指标/字段 | 定义 | 计算方式 | 数据来源 | 更新频率 |
|---|---|---|---|---|
| （待填） | （待填） | （待填） | （待填） | （待填） |

## 边界与异常

- 输入为空时：（待填）
- 数据不存在/重复时：（待填）
- 超时/失败时：（待填：重试几次、是否回滚、给用户看什么）
- 无权限时：（待填）
- 超出上限时：（待填：上限是多少，超限后拒绝还是截断）

## 验收条件

> 每条用 Given-When-Then 写，且包含具体数字或具体断言。

- Given （待填：前置状态），When （待填：用户动作），Then （待填：可观察结果，含数字）
- Given （待填），When （待填），Then （待填）

## 不在范围内

- （待填：明确不做的事，至少 2 条，防止范围蔓延）

## 待确认问题

{questions}
"""


# ---------------------------------------------------------------- 评分
def split_sections(text):
    """按 Markdown 标题切分，返回 {标准字段名: 章节正文}。"""
    # 收集 (标题, 正文)
    parts = re.split(r"(?m)^#{1,6}\s+(.*)$", text)
    # parts: [前言, 标题1, 正文1, 标题2, 正文2, ...]
    raw = {}
    for i in range(1, len(parts) - 1, 2):
        raw[parts[i].strip()] = parts[i + 1]
    sections = {}
    for field, aliases in SECTION_ALIASES.items():
        for heading, body in raw.items():
            if any(a in heading for a in aliases):
                sections[field] = body
                break
    return sections


def check_text(text):
    """返回 (score, deductions)。deductions 为 [(扣分, 原因), ...]。"""
    deductions = []
    sections = split_sections(text)

    # 1) 缺字段：每个 -8
    for field in REQUIRED_SECTIONS:
        if field not in sections:
            deductions.append((8, f"缺字段「{field}」"))

    # 2) 字段过空：正文有效字符 < 20，每个 -4（上限 16）
    empty_penalty = 0
    for field, body in sections.items():
        cleaned = re.sub(r"[\s|#>\-*`]", "", body)
        if len(cleaned) < 20 and empty_penalty < 16:
            deductions.append((4, f"字段「{field}」内容过少（有效字符 {len(cleaned)} < 20）"))
            empty_penalty += 4

    # 3) 占位符未填：按处数扣分（至少 -3），总上限 18；骨架未填不应得高分
    ph_penalty = 0
    for ph in PLACEHOLDERS:
        n = text.count(ph)
        if n and ph_penalty < 18:
            d = min(max(3, n), 18 - ph_penalty)
            deductions.append((d, f"仍有占位符「{ph}」共 {n} 处未填写"))
            ph_penalty += d

    # 4) 模糊词：每个不同模糊词 -3，上限 15
    fuzzy = find_fuzzy(text)
    fuzzy_penalty = 0
    for word, count in sorted(fuzzy.items(), key=lambda kv: -kv[1]):
        if fuzzy_penalty >= 15:
            break
        d = min(3, 15 - fuzzy_penalty)
        deductions.append((d, f"含模糊词「{word}」{count} 次 → {FUZZY_QUESTIONS[word]}"))
        fuzzy_penalty += d

    # 5) 验收条件可测性
    acc = sections.get("验收条件", "")
    if acc:
        gwt = len(re.findall(r"Given", acc)) + len(re.findall(r"假如|前提", acc))
        when = len(re.findall(r"When", acc)) + len(re.findall(r"当用户|当.*时", acc))
        then = len(re.findall(r"Then", acc)) + len(re.findall(r"那么|则", acc))
        if not (gwt and when and then):
            deductions.append((10, "验收条件未使用 Given-When-Then 结构（缺 Given/When/Then 之一）"))
        if not re.search(r"\d", acc):
            deductions.append((10, "验收条件无任何数字，无法判定是否达标（如 ≤300ms、≥95%）"))
        items = len(re.findall(r"(?m)^\s*[-*\d]", acc))
        if items < 2:
            deductions.append((5, f"验收条件条数过少（{items} 条，建议至少 2 条）"))

    # 6) 异常处理
    exc = sections.get("边界与异常", "")
    if exc:
        hits = [k for k in EXCEPTION_KEYWORDS if k in exc]
        if len(hits) < 3:
            deductions.append((8, f"边界与异常覆盖不足（仅提及 {hits or '无'}，建议覆盖为空/失败/超时/无权限/超限等至少 3 类）"))

    # 7) 数据口径无表格/定义
    data = sections.get("数据口径", "")
    if data and "|" not in data and "定义" not in data:
        deductions.append((5, "数据口径未给出字段定义或表格，口径容易各说各话"))

    # 8) 不在范围内为空泛
    scope = sections.get("不在范围内", "")
    if scope:
        items = len(re.findall(r"(?m)^\s*[-*]", scope))
        if items < 1:
            deductions.append((5, "「不在范围内」未逐条列出，范围蔓延风险高"))

    score = max(0, 100 - sum(d for d, _ in deductions))
    return score, deductions


def grade(score):
    if score >= 90:
        return "优秀：可直接进入开发/报价"
    if score >= 80:
        return "良好：补齐扣分项即可开工"
    if score >= 60:
        return "及格边缘：仍有关键信息缺失，先补再估工时"
    return "不及格：还是模糊需求，不要据此报价或排期"


# ---------------------------------------------------------------- 示例
EXAMPLES = """\
内置示例（模糊 → 精确）
========================

示例 1
  模糊：「做个智能客服，要快、好用，尽快上线」
  检出模糊词：智能 / 快 / 好用 / 尽快
  追问示例：「快」指多少毫秒/秒内？在什么设备和数据量下？
  改写后验收：Given 用户在工作日 9:00-18:00 提问，When 发送文本消息，
              Then 3 秒内返回首条回复；无法回答时转人工并在 60 秒内接入。

示例 2
  模糊：「报表要实时、数据要准，等等功能都要」
  改写要点：「实时」→ 数据延迟 ≤ 60 秒；「准」→ 与财务系统日终对账差异 = 0；
            「等等」→ 逐条列全，未列功能写进「不在范围内」。

示例 3
  模糊：「用户体验要友好，系统要稳定」
  改写要点：「友好」→ 表单报错时定位到字段并给出修改示例；
            「稳定」→ 月可用率 ≥ 99.9%，故障 15 分钟内告警到值班人。

用法：
  python3 spec_forge.py new "做个智能客服，要快、好用，尽快上线" -o 规格书.md
  python3 spec_forge.py check 规格书.md
  python3 spec_forge.py check sample/规格书样例.md
"""


# ---------------------------------------------------------------- CLI
def cmd_new(args):
    text = generate_skeleton(args.requirement, title=args.title)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        fuzzy = find_fuzzy(args.requirement)
        print(f"已生成规格书骨架：{args.output}")
        if fuzzy:
            print("检出模糊词：" + "、".join(fuzzy))
            for w, q in questions_for(args.requirement):
                print(f"  追问[{w}] {q}")
        else:
            print("未检出内置模糊词，仍请逐字段填写。")
    else:
        print(text)
    return 0


def cmd_check(args):
    path = Path(args.file)
    if not path.is_file():
        print(f"错误：文件不存在：{args.file}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8", errors="replace")
    score, deductions = check_text(text)
    passed = score >= args.threshold
    if args.json:
        print(json.dumps({
            "file": args.file, "score": score, "threshold": args.threshold,
            "passed": passed, "grade": grade(score),
            "deductions": [{"points": d, "reason": r} for d, r in deductions],
        }, ensure_ascii=False, indent=2))
    else:
        print(f"文件：{args.file}")
        print(f"完整度评分：{score}/100（阈值 {args.threshold}）— {grade(score)}")
        if deductions:
            print("扣分项：")
            for d, r in deductions:
                print(f"  -{d}  {r}")
        else:
            print("扣分项：无")
        print("结果：" + ("通过 ✅" if passed else "未通过 ❌（低于阈值）"))
    return 0 if passed else 1


def cmd_examples(args):
    print(EXAMPLES)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="spec_forge.py",
        description="spec-forge：把一句模糊需求转成可验收的精确规格书（日更三作 ThreeADay）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_new = sub.add_parser("new", help="由模糊需求生成规格书骨架 Markdown")
    p_new.add_argument("requirement", help="模糊需求原文，如 \"做个智能客服，要快、好用\"")
    p_new.add_argument("-o", "--output", help="输出文件路径（不填则打印到终端）")
    p_new.add_argument("--title", help="规格书标题")
    p_new.set_defaults(func=cmd_new)

    p_check = sub.add_parser("check", help="对规格书做完整度评分 0-100")
    p_check.add_argument("file", help="规格书 Markdown 文件")
    p_check.add_argument("--threshold", type=int, default=80,
                         help="通过阈值，默认 80；低于阈值退出码为 1（CI 可用）")
    p_check.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    p_check.set_defaults(func=cmd_check)

    p_ex = sub.add_parser("examples", help="输出内置示例")
    p_ex.set_defaults(func=cmd_examples)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
