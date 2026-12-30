# spec-forge · Turn Vague Requirements into Precise Specs

English | [简体中文](README.zh-CN.md)

**Turn "build a smart support bot — fast, easy to use, ship ASAP" into a spec you can estimate, quote, and accept against — for indie developers and small teams who want the fuzzy parts clarified before work starts.**

![Python](https://img.shields.io/badge/Python-3.8%2B-blue) ![Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![Tests](https://img.shields.io/badge/tests-17%20passing-brightgreen) ![CI](https://img.shields.io/badge/CI-exit%20codes-orange)

![spec-forge overview](docs/overview.png)

Pure local Python standard library; no network, no API key, no paid services. Note: the built-in vague-word list targets common Chinese terms.

## What it does

- **Generate a skeleton**: `new "<vague requirement>"` produces a 9-field spec skeleton — background / target users / functional / non-functional / data definitions / boundaries & edge cases / acceptance criteria (Given-When-Then) / out of scope / open questions.
- **Interrogate vague words**: 22 built-in vague words, longest-match first to avoid double counting, each paired with a ready-to-send clarifying question.
- **Score a spec**: `check file.md` gives a 0–100 completeness score with itemized deductions; below threshold it exits 1, so it can gate CI.
- **Content pack**: spec template, multi-round AI prompt pack, 12 vague-phrasing rewrites, and a filled-in high-scoring sample.
- **Covers the classic traps**: no "out of scope" so features creep, untestable acceptance criteria, unwritten edge cases (empty, duplicate, timeout, no permission) — each has a dedicated field you must fill.

**Example scenario**: a client says "build a smart support bot, make it fast" → run `new`; it flags the vague words and generates questions (e.g. "how many milliseconds is 'fast', on what device and data volume?"); you send the questions, fill the answers into the 9-field skeleton, then run `check` — below 80 it itemizes what's missing, and once it passes the spec is ready to estimate, quote, and accept against.

```mermaid
flowchart LR
    A["Vague request"] --> B["new: skeleton<br/>9 fields + vague-word questions"]
    B --> C["Fill the spec"]
    C --> D["check: score 0-100"]
    D -->|">= 80"| E["Pass: ready to build / quote"]
    D -->|"< 80, exit 1"| F["CI blocks; go fix"]
    F --> C
```

## Real sample output

`python3 spec_forge.py check sample/规格书样例.md` (exit code 0):

```text
文件：sample/规格书样例.md
完整度评分：100/100（阈值 80）— 优秀：可直接进入开发/报价
扣分项：无
结果：通过 ✅
```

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
| `new "<vague requirement>"` | 9-field spec skeleton (see above) |
| Vague-word detection | 22 built-in vague words, longest-match first, each with a ready-to-send clarifying question |
| `check file.md` | 0-100 completeness score with itemized deductions: missing fields (-8 each), empty fields, unfilled placeholders, vague words, acceptance criteria without Given-When-Then / numbers / enough items, weak edge-case coverage, undefined data terms, out-of-scope not itemized |
| CI-ready | Exit 1 below threshold (default 80, `--threshold` adjustable); exit 2 if file missing; `--json` for machine-readable output |
| `examples` | 3 vague→precise rewrite examples |
| Content pack | Spec template, multi-round AI prompt pack, 12 vague-phrasing rewrites, a filled-in high-scoring sample |

## Output and exit codes

| Case | Output | Exit code |
|---|---|---|
| `check` score ≥ threshold (default 80) | Score + deductions (or none) + pass | `0` |
| `check` score < threshold | Score + itemized deductions | `1` (CI can block) |
| Missing file / usage error | Error message | `2` |
| `check --json` | Machine-readable structured result | By score, as above |

## Layout

```
spec-forge/
├── README.md
├── spec_forge.py              # CLI (standard library)
├── docs/overview.png          # overview diagram
├── templates/                 # spec template / AI prompt pack / rewrite table
├── sample/                    # one vague requirement + filled sample scoring 100
├── tests/test_spec_forge.py   # 17 unittests
└── landing.html
```

## Tests

```bash
python3 -m unittest discover -s tests -v
# Ran 17 tests ... OK
```

## Honest limitations

- **It cannot guarantee the requirement itself is right.** It checks whether the spec is precise, complete, and testable — not whether the feature is worth building or a market exists. Verify the evidence in the background yourself.
- **Scoring is heuristic** (field completeness, vague words, numbers, structure). A high score doesn't mean no logical contradictions; a low score doesn't mean a bad idea — just not yet written to an acceptable standard.
- **The vague-word list is finite** (22 common Chinese terms); jargon and implicit assumptions slip through, and single-character words can false-positive on quoted text. Judge in context.
- **It doesn't replace conversation.** The question list helps you ask the right things, but answers must come from the requester; don't quote until open questions are cleared.
- Runs locally, no network, no data collection, no paid services.
