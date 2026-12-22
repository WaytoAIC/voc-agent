"""install.sh 升级：换掉 examples/ 之前先留下以前的评测结果，并告诉用户放在哪。全程离线，从本仓装到临时目录。"""
import pathlib
import unittest

import voctest as T


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = T.tmpdir("install")
        self.dst = self.tmp / "skills" / "voc-agent"

    def tearDown(self):
        T.rm(self.tmp)

    def install(self):
        r = T.run(["bash", T.ROOT / "install.sh", "--repo", T.ROOT, "--dest", self.dst.parent])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def put(self, rel, text):
        p = self.dst / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def results(self):
        return {p.name: p.read_text(encoding="utf-8") for p in (self.dst / "_eval").glob("eval-*.json")}

    def test_fresh_install(self):
        out = self.install()
        self.assertTrue((self.dst / "SKILL.md").exists())
        self.assertTrue((self.dst / "examples" / "golden.json").exists())
        self.assertNotIn("评测结果", out)
        self.assertFalse((self.dst / "_eval").exists())

    def test_upgrade_keeps_old_eval_results(self):
        self.put("examples/eval-2026-11-07.json", '{"jaccard": 0.71}')
        self.put("examples/eval-2026-12-01.json", '{"jaccard": 0.78}')
        self.put("examples/旧样例.json", "{}")
        self.put("_eval/golden.json", '{"items": []}')                              # 用户自己建的金标
        out = self.install()
        self.assertEqual(self.results(), {"eval-2026-11-07.json": '{"jaccard": 0.71}', "eval-2026-12-01.json": '{"jaccard": 0.78}'})
        self.assertIn(f"以前的 2 份评测结果留在 {self.dst / '_eval'}/", out)            # 告诉用户放在哪、怎么接着用
        self.assertIn("voc-reports/_eval/", out)
        self.assertEqual((self.dst / "_eval" / "golden.json").read_text(encoding="utf-8"), '{"items": []}')
        self.assertFalse((self.dst / "examples" / "旧样例.json").exists())            # 自带样例照旧整个换新
        self.assertEqual((self.dst / "examples" / "golden.json").read_bytes(), (T.SKILL / "examples" / "golden.json").read_bytes())

    def test_upgrade_never_overwrites_a_kept_result(self):
        """留过一份以后又来一份同名的：内容一样不重复留，不一样就加序号，两份都在。"""
        self.put("_eval/eval-2026-11-07.json", "第一次")
        for text, want in (("第一次", ["第一次"]), ("第二次", ["第一次", "第二次"]), ("第三次", ["第一次", "第二次", "第三次"])):
            self.put("examples/eval-2026-11-07.json", text)
            self.install()
            self.assertEqual(sorted(self.results().values()), sorted(want))
            self.assertEqual(self.results()["eval-2026-11-07.json"], "第一次")

    def test_send_log_stays_out_of_git(self):
        """工作台发到群的记录写在 workbench/sent.log，不在数据目录里，也不能被一起提交。"""
        T.run(["cp", T.ROOT / ".gitignore", self.tmp / ".gitignore"])
        (self.tmp / "workbench").mkdir()
        for f in ("sent.log", "serve.py"):
            (self.tmp / "workbench" / f).write_text("x", encoding="utf-8")
        T.git_repo(self.tmp)
        self.assertEqual(T.git(self.tmp, "ls-files", "workbench").stdout.split(), ["workbench/serve.py"])


if __name__ == "__main__":
    unittest.main()
