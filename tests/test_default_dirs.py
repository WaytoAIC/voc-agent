"""默认目录对得上：行动卡巡检稿、打标评测结果都写进数据目录，时间线和每周留痕才读得到；数据目录被 .gitignore 忽略时留痕跳过，不报失败。

公开版的脚本在 skill/、数据在 voc-reports/，两个目录不是同一个；以前按脚本目录写，读的一方找不到。
"""
import datetime as dt
import json
import unittest

import test_weekly as W
import voctest as T

OWN = W.OWN

FAKE_EVAL = """
import collections, sys
sys.argv = ["tag.py", "eval"]
sys.path.insert(0, {skill!r})
import tag
tag.channel = lambda: {{"model": "fake", "api": "none", "base": "none"}}
tag.run_batches = lambda rows, product, label, extra=False: ({{k: {{"tags": list(it["golden"]), "zh": ""}} for k, it in rows}}, collections.Counter())
tag.cmd_eval()
"""


class DefaultDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = T.tmpdir("dirs")
        self.data = self.tmp / "data"
        self.data.mkdir()
        T.make_config(self.tmp, own=OWN)
        self.env = T.env(self.tmp, self.data)

    def tearDown(self):
        T.rm(self.tmp)

    def test_action_check_draft_goes_to_data_dir(self):
        beside = T.SKILL / "actions_check.md"
        before = beside.read_bytes() if beside.exists() else None
        card = {"id": "A1", "problem": "测试", "adopt": "采纳", "status": "进行中", "verifyDate": None, "judgement": None, "review": None}
        (self.data / "actions.json").write_text(json.dumps({"actions": [card]}, ensure_ascii=False), encoding="utf-8")
        r = T.run([T.PY, T.SKILL / "actions.py", "check", "--draft"], env=self.env, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("行动项巡检", (self.data / "actions_check.md").read_text(encoding="utf-8"))
        self.assertEqual(beside.read_bytes() if beside.exists() else None, before)       # 脚本目录一个字节不动

    @unittest.skipUnless(any((T.SKILL / d / "golden.json").exists() for d in ("_eval", "examples")), "这份代码没带金标集")
    def test_eval_result_goes_to_data_dir(self):
        r = T.run([T.PY, "-c", FAKE_EVAL.format(skill=str(T.SKILL))], env=self.env, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = self.data / "_eval" / f"eval-{dt.date.today().isoformat()}.json"
        self.assertTrue(out.exists(), r.stdout)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["polarity_pct"], 100.0)


class IgnoredDataDirTest(W.WeeklyTest):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "voc-reports"                                             # 公开版写法：数据另放一个目录
        T.copy_example(self.data)
        self.env = T.env(self.tmp, self.data)

    def test_ignored_data_dir_skips_commit(self):
        (self.tmp / ".gitignore").write_text("voc-reports/\n", encoding="utf-8")
        r, rep = self.run_weekly("--no-pull", "--no-tag", "--no-actions", "--no-feishu")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        keep = rep["steps"]["留痕"]
        self.assertTrue(keep.get("ok"), keep)
        self.assertIn(".gitignore", keep["commit"])
        self.assertEqual(len(self.commits()), 1)
        self.assertTrue((self.data / "_history").exists())                               # 周报照样写在本机

    def test_not_ignored_data_dir_commits(self):
        r, rep = self.run_weekly("--no-pull", "--no-tag", "--no-actions", "--no-feishu")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(rep["steps"]["留痕"]["commit"], r"^[0-9a-f]{7,}$")


for _n in [n for n in dir(IgnoredDataDirTest) if n.startswith("test_") and n not in IgnoredDataDirTest.__dict__]:
    setattr(IgnoredDataDirTest, _n, None)                                                 # 只借用准备步骤，父类的测试不重跑


if __name__ == "__main__":
    unittest.main()
