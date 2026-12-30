# spec-forge · 模糊需求转精确规格书

把一句「做个智能客服，要快、好用，尽快上线」，转成一份能估工时、能报价、
能验收的精确规格书。纯本地 Python 标准库，无需联网、无需 API key、零额外付费。

## 解决什么问题

独立开发者 / 小团队接需求时最常见的坑：

- 客户说「快、好用、智能、尽快」，双方理解完全不同，交付时扯皮；
- 没有「不在范围内」，功能越加越多，工时失控；
- 验收条件不可测（「体验要好」），做完了也不知道算不算完成；
- 异常情况没写（为空、重复、超时、无权限），上线后全是补丁。

spec-forge 做三件事：**生成骨架并追问模糊词 → 给已有规格书打分并逐项指出扣分 →
提供模板、提示词包与改写对照表**，让你在开工前把模糊处问清楚。

## 快速开始

环境：Python 3.8+，无第三方依赖。

```bash
cd spec-forge

# 1) 由一句模糊需求生成规格书骨架（自动标出模糊词并生成追问）
python3 spec_forge.py new "做个智能客服，要快、好用，尽快上线" -o 我的规格书.md

# 2) 填完后自查完整度（0-100 分，低于 80 分退出码为 1，可进 CI）
python3 spec_forge.py check 我的规格书.md
python3 spec_forge.py check sample/规格书样例.md        # 样例 100 分
python3 spec_forge.py check 我的规格书.md --threshold 90 --json

# 3) 看内置示例
python3 spec_forge.py examples

# 4) 跑测试
python3 -m unittest discover -s tests -v
```

## 功能清单

| 功能 | 说明 |
|---|---|
| `new "模糊需求"` | 生成含 9 个字段的规格书骨架：背景 / 目标用户 / 功能需求 / 非功能需求 / 数据口径 / 边界与异常 / 验收条件（Given-When-Then）/ 不在范围内 / 待确认问题 |
| 模糊词检出 | 内置 22 个模糊词（快、好用、智能、尽快、等等、及时、稳定……），长词优先匹配防重复计数，每个词配一条可直接发给客户的追问 |
| `check 文件.md` | 完整度评分 0-100，逐项列扣分原因：缺字段（-8/个）、字段过空、占位符未填、含模糊词、验收条件无 Given-When-Then / 无数字 / 条数过少、异常覆盖不足、数据口径无定义、不在范围内未逐条列 |
| CI 可用 | 分数低于阈值（默认 80，`--threshold` 可调）退出码为 1；文件不存在退出码为 2；`--json` 输出机器可读结果 |
| `examples` | 3 组模糊→精确改写示例 |
| 内容包 | 规格书模板、给 AI 的多轮提示词包、12 组模糊话术改写对照表、填好的高分样例 |

## 诚实边界

- **不能保证需求本身正确。** 工具只检查「写得是否精确、完整、可测」，不判断
  「这个功能值不值得做、市场是否存在」。背景里的证据仍需你自己核实。
- **评分是启发式。** 基于字段齐全度、模糊词、数字与结构等规则打分；高分不等于
  规格书没有逻辑矛盾，低分也不等于想法不好——只说明还没写到可验收的程度。
- **模糊词表有限。** 内置 22 个中文常见模糊词，行业黑话、隐含假设检不出来；
  「好」「快」这类单字词可能误伤正常表述（如引用原文时），请结合上下文判断，
  必要时改写措辞或在评审中说明。
- **不替代沟通。** 追问清单帮你问对问题，但答案必须来自需求方；工具不会替
  客户做决定，待确认问题没清零前不要据此报价。
- 本地运行、不联网、不收集数据；不含任何付费服务。

## 目录结构

```
spec-forge/
├── README.md                  # 本文件
├── spec_forge.py              # CLI 主程序（标准库）
├── templates/
│   ├── 规格书模板.md           # 完整字段 + 填写说明
│   ├── 提示词包.md             # 给 AI 的多轮提示词：澄清→生成→审查→改写验收
│   └── 模糊话术改写对照表.md    # 12 组前后对照
├── sample/
│   ├── 模糊需求.txt            # 一句原始模糊需求
│   └── 规格书样例.md           # 填好的样例，check 得 100 分
├── tests/
│   └── test_spec_forge.py     # unittest：评分/模糊词/骨架/退出码
└── landing.html               # 单文件落地页（内联 CSS，无外部资源）
```

---

# spec-forge · Turn Vague Requirements into Precise Specs (English)

Turn "build a smart support bot — fast, easy to use, ship ASAP" into a spec you can estimate, quote, and accept against. Pure local Python standard library; no network, no API key.

## The problem

The classic traps when indie developers / small teams take on requirements:

- The client says "fast, easy, smart, ASAP" and both sides mean different things; delivery turns into an argument.
- No explicit "out of scope", so features keep creeping and hours blow up.
- Acceptance criteria are untestable ("good experience"), so nobody knows when it's done.
- Edge cases are unwritten (empty, duplicate, timeout, no permission), so launch means patches.

spec-forge does three things: **generate a skeleton and interrogate vague words → score an existing spec and itemize every deduction → provide templates, a prompt pack, and a rewrite table**, so the fuzzy parts get clarified before work starts. Note: the built-in vague-word list targets common Chinese terms.

## Quick start

Python 3.8+, no third-party dependencies.

```bash
cd spec-forge
python3 spec_forge.py new "做个智能客服，要快、好用，尽快上线" -o spec.md   # skeleton + vague-word questions
python3 spec_forge.py check spec.md                                        # completeness score 0-100; exit 1 below 80 (CI-ready)
python3 spec_forge.py check sample/规格书样例.md                            # sample scores 100
python3 spec_forge.py check spec.md --threshold 90 --json
python3 spec_forge.py examples
python3 -m unittest discover -s tests -v
```

## Features

| Feature | Description |
|---|---|
| `new "<vague requirement>"` | 9-field spec skeleton: background / target users / functional / non-functional / data definitions / boundaries & edge cases / acceptance criteria (Given-When-Then) / out of scope / open questions |
| Vague-word detection | 22 built-in vague words, longest-match first to avoid double counting, each paired with a ready-to-send clarifying question |
| `check file.md` | 0-100 completeness score with itemized deductions: missing fields (-8 each), empty fields, unfilled placeholders, vague words, acceptance criteria without Given-When-Then / numbers / enough items, weak edge-case coverage, undefined data terms, out-of-scope not itemized |
| CI-ready | Exit 1 below threshold (default 80, `--threshold` adjustable); exit 2 if file missing; `--json` for machine-readable output |
| `examples` | 3 vague→precise rewrite examples |
| Content pack | Spec template, multi-round AI prompt pack, 12 vague-phrasing rewrites, a filled-in high-scoring sample |

## Honest limitations

- **It cannot guarantee the requirement itself is right.** It checks whether the spec is precise, complete, and testable — not whether the feature is worth building or a market exists. Verify the evidence in the background yourself.
- **Scoring is heuristic** (field completeness, vague words, numbers, structure). A high score doesn't mean no logical contradictions; a low score doesn't mean a bad idea — just not yet written to an acceptable standard.
- **The vague-word list is finite** (22 common Chinese terms); jargon and implicit assumptions slip through, and single-character words can false-positive on quoted text. Judge in context.
- **It doesn't replace conversation.** The question list helps you ask the right things, but answers must come from the requester; don't quote until open questions are cleared.
- Runs locally, no network, no data collection, no paid services.

## Layout

```
spec-forge/
├── README.md
├── spec_forge.py              # CLI (standard library)
├── templates/                 # spec template / AI prompt pack / rewrite table
├── sample/                    # one vague requirement + filled sample scoring 100
├── tests/test_spec_forge.py
└── landing.html
```
