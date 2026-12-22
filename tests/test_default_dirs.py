"""默认目录对得上：行动卡巡检稿、打标评测结果、时间线都写进同一个数据目录，读的一方才找得到；每周留痕不提交时把原因说清楚。

公开版的脚本在 skill/、数据在 voc-reports/，两个目录不是同一个。这里把脚本拷成三种摆法来跑，环境变量 VOC_CONFIG、VOC_DATA_DIR 都不设，
和刚装好的电脑一样：完整仓（公开写法 / 本地写法）、只装了技能。
"""
import datetime as dt
import json
import pathlib
import shutil
import unittest

import test_weekly as W
import voctest as T

OWN = W.OWN
TODAY = dt.date.today().isoformat()
QUIET = ("--no-pull", "--no-tag", "--no-actions", "--no-feishu")
CARD = {"id": "A1", "problem": "测试", "adopt": "采纳", "status": "进行中", "verifyDate": None, "judgement": None, "review": None}
CARDS = json.dumps({"actions": [CARD]}, ensure_ascii=False)
GOLDEN = json.dumps({"items": [{"asin": OWN, "i": 0, "star": 5, "title": "", "en": "Love them", "golden": ["总体满意"]},
                               {"asin": OWN, "i": 1, "star": 1, "title": "", "en": "Not what I thought", "golden": ["总体不满"]}]}, ensure_ascii=False)

# 假模型：每条都照金标回答
FAKE_EVAL = """
import collections, sys
sys.argv = ["tag.py", "eval", *{args!r}]
sys.path.insert(0, {skill!r})
import tag
tag.channel = lambda: {{"model": "fake", "api": "none", "base": "none"}}
tag.run_batches = lambda rows, product, label, extra=False: ({{k: {{"tags": list(it["golden"]), "zh": ""}} for k, it in rows}}, collections.Counter())
tag.cmd_eval()
"""
# 假模型：回一段不是 JSON 的话，过不了校验
FAKE_BAD = """
import sys
sys.argv = ["tag.py", "eval"]
sys.path.insert(0, {skill!r})
import tag
tag.ask = lambda *a, **k: ("这不是 JSON", {{"in": 0, "out": 0}})
tag.run_batches([(0, {{"star": 5, "en": "Love them"}})], {{}}, "打标")
"""


def lay_out(dst, skill="skill", wb="workbench"):
    """把脚本拷成一份程序目录，带两条金标。公开写法 skill/ + workbench/，本地写法 现场分析/ + 工作台/；wb=None 就是只装了技能。"""
    s = pathlib.Path(dst) / skill
    W.copy_scripts(T.SKILL, s)
    if skill != "现场分析":
        T.make_config(s, own=OWN).rename(s / "voc.config.example.json")      # 样例口径：飞书、投影都是空的
    (s / "examples").mkdir()
    (s / "examples" / "golden.json").write_text(GOLDEN, encoding="utf-8")
    if wb:
        W.copy_scripts(T.WB, s.parent / wb)
        shutil.copy(T.SKILL / "voccfg.py", s.parent / wb / "voccfg.py")
    return s


def files(d):
    return {str(p.relative_to(d)): p.read_bytes() for p in sorted(pathlib.Path(d).rglob("*")) if p.is_file()}


class DefaultDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = T.tmpdir("dirs")
        self.env = T.env(self.tmp)
        del self.env["VOC_CONFIG"], self.env["VOC_DATA_DIR"]
        self.env["LARK_CLI"] = str(self.tmp / "不该叫到飞书")             # 真去叫就会报错
        self.home = self.tmp / "home"
        self.proj = self.tmp / "proj"                                  # 用户的项目目录
        self.proj.mkdir()

    def tearDown(self):
        T.rm(self.tmp)

    def py(self, *cmd, cwd, code=0, **env):
        r = T.run([T.PY, *cmd], env={**self.env, **env}, cwd=cwd)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r

    def eval(self, skill, *args, cwd, **env):
        return self.py("-c", FAKE_EVAL.format(skill=str(skill), args=list(args)), cwd=cwd, **env)

    def check_three(self, skill, data, cwd):
        """评测结果、行动卡巡检稿、时间线都落在 data；程序目录一个字节不动。"""
        before = files(skill)
        self.eval(skill, cwd=cwd)
        self.assertTrue((data / "_eval" / f"eval-{TODAY}.json").exists(), f"评测结果没写到 {data}")
        (data / "actions.json").write_text(CARDS, encoding="utf-8")
        self.py(skill / "actions.py", "check", "--draft", cwd=cwd)
        self.assertIn("行动项巡检", (data / "actions_check.md").read_text(encoding="utf-8"))
        self.py(skill / "timeline.py", cwd=cwd)
        self.assertTrue((data / "timeline.json").exists(), f"时间线没写到 {data}")
        if data != skill:
            self.assertEqual(files(skill), before)

    # ---------- 写到哪 ----------
    def test_config_only_public_layout(self):
        """只放了 voc.config.json，什么环境变量都不设：三样东西都在 voc-reports/。"""
        skill = lay_out(self.proj)
        T.make_config(self.proj, own=OWN)
        self.check_three(skill, self.proj / "voc-reports", cwd=self.tmp)

    def test_config_only_local_layout(self):
        """本地写法（现场分析/ 里既有脚本又有数据）：还是写在 现场分析/。"""
        skill = lay_out(self.proj, "现场分析", "工作台")
        T.make_config(self.proj, own=OWN)
        self.check_three(skill, skill, cwd=self.tmp)
        self.assertFalse((self.proj / "voc-reports").exists())

    def test_full_clone_without_config(self):
        """完整仓里直接用、还没建 voc.config.json：和以前一样写在仓库的 voc-reports/，不跟着当前目录走。"""
        skill = lay_out(self.proj)
        self.check_three(skill, self.proj / "voc-reports", cwd=self.tmp)
        self.assertFalse((self.tmp / "voc-reports").exists())

    def test_installed_skill_writes_to_current_dir(self):
        """只装了技能、没建 voc.config.json：写到当前目录的 voc-reports/，技能安装目录旁边什么都不多。"""
        skills = self.home / ".claude" / "skills"
        skill = lay_out(skills, "voc-agent", None)
        self.check_three(skill, self.proj / "voc-reports", cwd=self.proj)
        self.py(skill / "weekly.py", "--dry-run", cwd=self.proj)
        self.assertTrue((self.proj / "voc-reports" / "runs.jsonl").exists())
        self.assertEqual([p.name for p in skills.iterdir()], ["voc-agent"])

    def test_installed_skill_with_config_in_project(self):
        """只装了技能、项目目录里有 voc.config.json：写到这个项目的 voc-reports/，在子目录里跑也一样。"""
        skill = lay_out(self.home / ".claude" / "skills", "voc-agent", None)
        T.make_config(self.proj, own=OWN)
        sub = self.proj / "sub"
        sub.mkdir()
        self.check_three(skill, self.proj / "voc-reports", cwd=sub)
        self.assertFalse((sub / "voc-reports").exists())

    def test_installed_skill_still_reads_old_location(self):
        """以前的版本写在技能目录旁边：那里有产品数据就接着读，并提醒怎么挪；当前目录的 voc-reports/ 里也有产品数据了才换过去。"""
        skills = self.home / ".claude" / "skills"
        skill = lay_out(skills, "voc-agent", None)
        here, old = self.proj / "voc-reports", skills / "voc-reports"
        T.copy_example(old)
        r = self.py(skill / "timeline.py", cwd=self.proj)
        self.assertIn(f"旧位置 {old} 里还有产品数据，这次用的是 {old}", r.stderr)
        self.assertFalse(here.exists())
        (old / "timeline.json").unlink()                                 # 没写到旧位置，这里就会报错
        (here / "_eval").mkdir(parents=True)                             # 照升级提示只挪了旧评测：产品数据还在旧位置，不能就此读不到
        self.py(skill / "timeline.py", cwd=self.proj)
        self.assertTrue((old / "timeline.json").exists())
        T.copy_example(here)
        r = self.py(skill / "timeline.py", cwd=self.proj)
        self.assertIn(f"这次用的是 {here}", r.stderr)
        self.assertTrue((here / "timeline.json").exists())

    def test_env_settings_still_win(self):
        """设了 VOC_DATA_DIR 或 VOC_CONFIG，只装技能时也照它们的来。"""
        skill = lay_out(self.home / ".claude" / "skills", "voc-agent", None)
        self.eval(skill, cwd=self.proj, VOC_DATA_DIR=str(self.tmp / "elsewhere"))
        self.assertTrue((self.tmp / "elsewhere" / "_eval" / f"eval-{TODAY}.json").exists())
        other = self.tmp / "other"
        (other / "skill").mkdir(parents=True)
        sample = shutil.copy(skill / "voc.config.example.json", other / "skill")
        self.eval(skill, cwd=self.proj, VOC_CONFIG=str(sample))
        self.assertTrue((other / "voc-reports" / "_eval" / f"eval-{TODAY}.json").exists())
        self.assertFalse((self.proj / "voc-reports").exists())

    def test_relative_data_dir_is_one_place(self):
        """VOC_DATA_DIR 写相对路径：按当前目录算成绝对路径，每周运转自己和它拉起来的脚本写在同一个地方。"""
        skill = lay_out(self.proj)
        T.make_config(self.proj, own=OWN)
        work = self.tmp / "work"
        work.mkdir()
        r = self.py("-c", f"import sys; sys.path.insert(0, {str(skill)!r}); import voccfg; print(voccfg.data_dir())", cwd=work, VOC_DATA_DIR="mydata")
        self.assertEqual(r.stdout.strip(), str(work / "mydata"))
        self.py(skill / "weekly.py", "--dry-run", cwd=work, VOC_DATA_DIR="mydata")
        self.assertTrue((work / "mydata" / "runs.jsonl").exists())
        self.assertTrue((work / "mydata" / "timeline.json").exists())
        self.assertFalse((self.proj / "mydata").exists())

    def test_timeline_makes_data_dir(self):
        """刚装好、数据目录还不存在：时间线自己建目录，不报错。"""
        skill = lay_out(self.proj)
        T.make_config(self.proj, own=OWN)
        self.py(skill / "timeline.py", cwd=self.proj)
        self.assertTrue((self.proj / "voc-reports" / "timeline.json").exists())

    # ---------- 行动卡 ----------
    def test_check_without_cards_or_feishu(self):
        """没有行动卡、也没接飞书：只说一句「还没有行动卡」，正常退出，不去连飞书。"""
        skill = lay_out(self.proj)
        T.make_config(self.proj, own=OWN)
        for cmd in (["check", "--draft"], ["readback"], ["timeline"]):
            self.assertEqual(self.py(skill / "actions.py", *cmd, cwd=self.proj).stdout.strip(), "还没有行动卡")
        self.assertFalse((self.proj / "voc-reports" / "actions_check.md").exists())
        r = self.py(skill / "actions.py", "pull", cwd=self.proj, code=1)
        self.assertEqual(r.stderr.strip(), "voc.config.json 的 feishu.base / feishu.tables.actions 没填")

    # ---------- 评测和金标 ----------
    def test_trial_eval_keeps_official_result(self):
        """带 --golden 或 --n 是试跑：另存一份、名字不以 eval- 开头，不盖当天的正式结果，时间线也不读。"""
        skill = lay_out(self.proj)
        T.make_config(self.proj, own=OWN)
        out = self.proj / "voc-reports" / "_eval"
        self.eval(skill, cwd=self.proj)
        official = (out / f"eval-{TODAY}.json").read_bytes()
        self.assertEqual((json.loads(official)["n"], json.loads(official)["polarity_pct"]), (2, 100.0))
        mine = self.tmp / "mine.json"
        mine.write_text(json.dumps({"items": json.loads(GOLDEN)["items"][1:]}, ensure_ascii=False), encoding="utf-8")
        for args in (["--n", "1"], ["--golden", str(mine)]):
            r = self.eval(skill, *args, cwd=self.proj)
            self.assertIn("算试跑", r.stdout)
            self.assertEqual((out / f"eval-{TODAY}.json").read_bytes(), official)
            trial, = [p for p in out.iterdir() if not p.name.startswith("eval-")]
            self.assertEqual(json.loads(trial.read_text(encoding="utf-8"))["n"], 1)
            line = T.last_json(self.py(skill / "timeline.py", "--json", cwd=self.proj).stdout)
            self.assertEqual(line["kinds"].get("评测"), 1)
            trial.unlink()

    def test_bad_replies_go_to_data_dir(self):
        """没过校验的模型原始回复写到数据目录的 _eval/bad/，不写程序目录。"""
        skill = lay_out(self.proj)
        T.make_config(self.proj, own=OWN)
        before = files(skill)
        self.py("-c", FAKE_BAD.format(skill=str(skill)), cwd=self.proj)
        bad = list((self.proj / "voc-reports" / "_eval" / "bad").glob("打标-*.txt"))
        self.assertTrue(bad)
        self.assertIn("这不是 JSON", bad[0].read_text(encoding="utf-8"))
        self.assertEqual(files(skill), before)

    def test_golden_build_samples_data_dir(self):
        """自建金标从数据目录里的竞品抽，写到 <脚本目录>/_eval/golden.json；自带的样例金标一个字节不动。"""
        skill = lay_out(self.proj)
        T.make_config(self.proj, competitors=[OWN])
        T.copy_example(self.proj / "voc-reports", OWN)
        shipped = skill / "examples" / "golden.json"
        for args in ([], ["--force"]):
            self.py(skill / "tag.py", "golden-build", "--n", "3", *args, cwd=self.proj)
            self.assertEqual(shipped.read_text(encoding="utf-8"), GOLDEN)
            items = json.loads((skill / "_eval" / "golden.json").read_text(encoding="utf-8"))["items"]
            self.assertEqual([x["asin"] for x in items], [OWN] * 3)
        self.py(skill / "tag.py", "golden-build", cwd=self.proj, code=1)         # 已经建过：不加 --force 不重建


class KeepStepTest(W.WeeklyTest):
    """每周留痕：数据另放一个目录 voc-reports/（公开版写法），看它提交了什么、不提交时怎么说。"""

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "voc-reports"
        T.copy_example(self.data)
        self.env = T.env(self.tmp, self.data)

    def ignore(self, text="voc-reports/\n"):
        (self.tmp / ".gitignore").write_text(text, encoding="utf-8")

    def skipped(self, *args, why):
        """跑一次，确认没提交、没报失败，而且终端里和最后「完成」那行都写了原因。"""
        n = len(self.commits())
        r, rep = self.run_weekly(*args)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(rep["steps"]["留痕"]["ok"], rep["steps"]["留痕"])
        self.assertEqual(len(self.commits()), n)
        self.assertIn(why, rep["steps"]["留痕"]["commit"])
        lines = r.stdout.splitlines()
        self.assertTrue(any(l.startswith("  跳过提交：") and why in l for l in lines), r.stdout)
        done = next(l for l in lines if l.startswith("完成"))
        self.assertIn("没有自动提交（", done)
        self.assertIn(why, done.split("没有自动提交（")[1])
        return r

    def history_card(self):
        out = T.last_json(T.run([T.PY, self.skill / "timeline.py", "--json"], env=self.env, cwd=self.tmp).stdout)
        return next(f for f in out["features"] if f["key"] == "history")

    def test_ignored_data_dir_skips_commit(self):
        self.ignore()
        r = self.skipped(*QUIET, why="voc-reports/ 在 .gitignore 里")
        self.assertIn("私有仓", r.stdout)                                               # 想留历史该怎么做
        self.assertTrue((self.data / "_history").exists())                               # 周报照样写在本机

    def test_every_skip_reason_is_printed(self):
        self.skipped("--dry-run", why="--dry-run")
        self.skipped(*QUIET, "--no-commit", why="--no-commit")
        T.make_config(self.tmp, own=OWN, weekly={"commit": False})
        self.skipped(*QUIET, why="weekly.commit=false")
        T.make_config(self.tmp, own=OWN)
        self.env = T.env(self.tmp, self.tmp.parent / (self.tmp.name + "-out"))           # 数据目录在仓外面
        self.data = pathlib.Path(self.env["VOC_DATA_DIR"])
        self.addCleanup(T.rm, self.data)
        r = self.skipped(*QUIET, why="不在 git 仓里")
        self.assertIn("要在同一个 git 仓里才会自动提交", r.stdout)                          # 装成技能时，项目本身可能就是 git 仓
        self.assertIn("脚本和数据目录不在同一个 git 仓里", self.history_card()["does"])

    def test_force_added_data_is_skipped_not_failed(self):
        """以前用 git add -f 提交过、目录又在 .gitignore 里：照样跳过，不报「git add 失败」。"""
        self.ignore()
        self.run_weekly(*QUIET)
        T.git(self.tmp, "add", "-f", "voc-reports")
        T.git(self.tmp, "commit", "-q", "-m", "强制提交过")
        (self.data / "_history" / "周报-2020-01-01.md").write_text("# 旧周报\n", encoding="utf-8")
        self.skipped(*QUIET, why="voc-reports/ 在 .gitignore 里")

    def test_commit_includes_action_check(self):
        """数据目录进 git 时照常提交，行动卡巡检稿也在里面。"""
        (self.data / "actions_check.md").write_text("巡检：卡住 1 处\n", encoding="utf-8")
        r, rep = self.run_weekly(*QUIET)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(rep["steps"]["留痕"]["commit"], r"^[0-9a-f]{7,}$")
        self.assertIn("voc-reports/actions_check.md", T.git(self.tmp, "show", "--name-only", "--format=", "HEAD").stdout.split())
        self.assertNotIn("没有自动提交", r.stdout)

    def test_history_card_tells_the_truth(self):
        """「资产沉淀」那张功能卡：会自动提交才说会，不会就说清原因和怎么留历史。"""
        self.assertIn("自动 commit", self.history_card()["does"])
        self.ignore()
        card = self.history_card()
        self.assertNotIn("自动 commit", card["does"])
        self.assertIn("不会自动提交（voc-reports/ 在 .gitignore 里，不进 git）", card["does"])
        self.assertIn("私有仓", card["note"])
        self.ignore("")
        T.make_config(self.tmp, own=OWN, weekly={"commit": False})
        self.assertIn("不会自动提交（weekly.commit=false）", self.history_card()["does"])

    def test_page_reuses_the_card_text(self):
        """工作台「运行记录」下面那句话跟着功能卡走，不写死「自动 commit」。"""
        page = next(p for p in (T.ROOT / "模拟稿" / "VOC工作台模拟稿.html", T.WB / "index.html") if p.exists()).read_text(encoding="utf-8")
        self.assertNotIn("每次运转完自动 commit", page)
        self.assertIn("f.key==='history'", page)

    def test_gitignore_keeps_private_files_out(self):
        """照提示去掉忽略整个数据目录的那一行以后：真实店铺数据、原始拉取、日志、运行记录、群草稿还是进不了 git，别的进得去。"""
        rules = (T.ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.ignore("\n".join(l for l in rules if l.strip() != "voc-reports/") + "\n")
        data = self.tmp / ("品线/测试/数据" if (T.ROOT / "品线").exists() else "现场分析" if T.LOCAL else "voc-reports")
        private = ["_real/B0REAL0001/data.json", "_real/projection.json", f"{OWN}/_raw/reviews-1.raw.json", "_runs/weekly-20260101-0900.log", "_eval/bad/打标-090000-0.txt",
                   "runs.jsonl", "weekly_draft.md", "_events_rows.json", "_events_pull.ndjson", "_actions_pull.ndjson", "导出.manifest.json"]
        public = [f"{OWN}/data.json", "timeline.json", "actions_check.md", "_history/周报-2026-01-01.md", "_eval/eval-2026-01-01.json"]
        for f in private + public:
            (data / f).parent.mkdir(parents=True, exist_ok=True)
            (data / f).write_text("x", encoding="utf-8")
        T.git(self.tmp, "add", "-A")
        staged = set(T.git(self.tmp, "ls-files").stdout.splitlines())
        rel = data.relative_to(self.tmp)
        self.assertEqual([f for f in private if f"{rel}/{f}" in staged], [])
        self.assertEqual([f for f in public if f"{rel}/{f}" not in staged], [])


for _n in [n for n in dir(KeepStepTest) if n.startswith("test_") and n not in KeepStepTest.__dict__]:
    setattr(KeepStepTest, _n, None)                                                       # 只借用准备步骤，父类的测试不重跑


if __name__ == "__main__":
    unittest.main()
