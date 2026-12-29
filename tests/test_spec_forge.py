#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spec-forge 测试：评分 / 模糊词检出 / 骨架生成 / 退出码。
运行：python3 -m unittest discover -s tests -v
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import spec_forge  # noqa: E402


class TestFuzzyDetection(unittest.TestCase):
    def test_detects_common_fuzzy_words(self):
        found = spec_forge.find_fuzzy("做个智能客服，要快、好用，尽快上线，等等功能都要")
        for word in ("智能", "好用", "尽快", "等等"):
            self.assertIn(word, found)

    def test_long_word_not_double_counted(self):
        # 「快速」应计为快速，不应再计一次「快」
        found = spec_forge.find_fuzzy("响应要快速")
        self.assertEqual(found.get("快速"), 1)
        self.assertNotIn("快", found)

    def test_clean_text_has_no_fuzzy(self):
        found = spec_forge.find_fuzzy("列表页 P95 不超过 2000 毫秒，逾期每 24 小时提醒 1 次")
        self.assertEqual(found, {})

    def test_questions_generated_per_fuzzy_word(self):
        qs = spec_forge.questions_for("要智能、要及时")
        words = [w for w, _ in qs]
        self.assertIn("智能", words)
        self.assertIn("及时", words)
        for _, q in qs:
            self.assertTrue(len(q) > 5)


class TestSkeleton(unittest.TestCase):
    def test_skeleton_contains_all_sections(self):
        text = spec_forge.generate_skeleton("做个智能客服，要快、好用，尽快上线")
        for field in spec_forge.REQUIRED_SECTIONS:
            self.assertIn(field, text, f"骨架缺少字段 {field}")

    def test_skeleton_flags_fuzzy_and_asks_questions(self):
        text = spec_forge.generate_skeleton("要智能、好用，等等都要")
        self.assertIn("模糊词检出", text)
        self.assertIn("智能", text)
        self.assertIn("追问", text)
        self.assertIn("Given", text)  # 验收条件模板

    def test_skeleton_without_fuzzy_still_complete(self):
        text = spec_forge.generate_skeleton("给 5 人团队做到期提醒，邮件通知")
        self.assertIn("未检出内置模糊词", text)
        for field in spec_forge.REQUIRED_SECTIONS:
            self.assertIn(field, text)


class TestScoring(unittest.TestCase):
    def test_sample_scores_high(self):
        sample = ROOT / "sample" / "规格书样例.md"
        score, deductions = spec_forge.check_text(sample.read_text(encoding="utf-8"))
        self.assertGreaterEqual(score, 90, f"样例应高分，实际 {score}，扣分 {deductions}")

    def test_empty_doc_scores_low(self):
        score, deductions = spec_forge.check_text("# 标题\n随便写点什么，要快要好用。\n")
        self.assertLess(score, 60)
        reasons = " ".join(r for _, r in deductions)
        self.assertIn("缺字段", reasons)

    def test_fuzzy_words_deduct(self):
        base = (ROOT / "sample" / "规格书样例.md").read_text(encoding="utf-8")
        dirty = base + "\n\n补充：界面要友好，系统要稳定，尽快完善。\n"
        clean_score, _ = spec_forge.check_text(base)
        dirty_score, deductions = spec_forge.check_text(dirty)
        self.assertLess(dirty_score, clean_score)
        self.assertTrue(any("模糊词" in r for _, r in deductions))

    def test_unmeasurable_acceptance_deducts(self):
        doc = """# 规格书
## 背景
团队五人用表格记录客户，每月漏跟进二十三次，来源为内部复盘记录。
## 目标用户
五到二十人的销售团队成员与一名负责人，在电脑浏览器使用。
## 功能需求
录入客户与到期提醒，输入电话与日期，输出提醒列表。
## 非功能需求
列表页两秒内打开，月可用率百分之九十九点五。
## 数据口径
| 指标 | 定义 | 计算方式 | 来源 | 更新频率 |
|---|---|---|---|---|
| 到期数 | 当日到期客户数 | 去重计数 | 客户表 | 每日 |
## 边界与异常
为空拒绝保存，失败重试，超时告警，无权限返回拒绝，重复时指出已有记录。
## 验收条件
- 体验流畅，客户满意。
## 不在范围内
- 不做短信提醒。
## 待确认问题
- [ ] 发件域名由谁确认？
"""
        score, deductions = spec_forge.check_text(doc)
        reasons = " ".join(r for _, r in deductions)
        self.assertIn("Given-When-Then", reasons)
        self.assertIn("无任何数字", reasons)
        self.assertLess(score, 100)

    def test_score_bounds(self):
        for text in ("", "快好用智能尽快等等" * 50):
            score, _ = spec_forge.check_text(text)
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 100)


class TestCLIExitCodes(unittest.TestCase):
    def run_cli(self, *argv):
        return subprocess.run(
            [sys.executable, str(ROOT / "spec_forge.py"), *argv],
            capture_output=True, text=True, cwd=str(ROOT))

    def test_check_sample_exit_zero(self):
        r = self.run_cli("check", "sample/规格书样例.md")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("/100", r.stdout)

    def test_check_below_threshold_exit_nonzero(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.md"
            bad.write_text("# 需求\n要快、好用、智能，尽快上线。\n", encoding="utf-8")
            r = self.run_cli("check", str(bad))
            self.assertEqual(r.returncode, 1)
            self.assertIn("未通过", r.stdout)

    def test_threshold_parameter(self):
        # 样例 100 分，阈值设 101 应未通过（退出码 1）
        r = self.run_cli("check", "sample/规格书样例.md", "--threshold", "101")
        self.assertEqual(r.returncode, 1)
        r2 = self.run_cli("check", "sample/规格书样例.md", "--threshold", "60")
        self.assertEqual(r2.returncode, 0)

    def test_check_missing_file_exit_two(self):
        r = self.run_cli("check", "不存在的文件.md")
        self.assertEqual(r.returncode, 2)

    def test_new_writes_file_and_examples_runs(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "规格书.md"
            r = self.run_cli("new", "做个智能客服，要快、好用", "-o", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            content = out.read_text(encoding="utf-8")
            self.assertIn("验收条件", content)
            self.assertIn("模糊词", r.stdout)
        r = self.run_cli("examples")
        self.assertEqual(r.returncode, 0)
        self.assertIn("示例", r.stdout)


if __name__ == "__main__":
    unittest.main()
