"""offsite/to_feishu.py：站外讨论写飞书前先读表里已有的行。用假的 lark-cli，不连飞书。

覆盖：已有的行跨两页都认得出、只补新的；没有链接的帖子按标题认；返回格式不认识、命令报错、没翻完时一行不写并报错；写入失败退出码不是 0；试跑不写。
"""
import json
import unittest

import voctest as T

SCRIPT = T.SKILL / "offsite" / "to_feishu.py"
FAKE = '''#!{py}
import json, pathlib, sys
here = pathlib.Path(__file__).parent
args = sys.argv[1:]
with open(here / "calls.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps(args) + "\\n")
plan = json.loads((here / "plan.json").read_text(encoding="utf-8"))
if "+record-list" in args and args[args.index("--format") + 1 if "--format" in args else 0] != "json":
    print("Saved 2 records to records.ndjson")                             # 真命令不带 --format json：数据存成文件，屏幕上只有一句摘要
elif "+record-list" in args:
    offset = args[args.index("--offset") + 1] if "--offset" in args else "0"
    answer = plan["list"].get(offset, plan["list"]["0"])
    print(json.dumps(answer), file=sys.stdout if answer.get("ok", True) else sys.stderr)  # 真命令报错时写在 stderr
else:
    print(json.dumps(plan.get("write", {{"ok": True}})))
'''


def link(n):
    return f"https://www.reddit.com/r/test/comments/{n}/demo_{n}/"


def page(numbers, more):
    """lark-cli 1.0.98 的 --format json 外形：列名一份、每行一个数组。"""
    return {"ok": True, "data": {"fields": ["讨论串", "原帖链接"], "data": [[f"帖 {n}", link(n)] for n in numbers],
                                 "record_id_list": [f"rec{n}" for n in numbers], "has_more": more}}


@unittest.skipUnless(SCRIPT.exists(), "这个仓没有站外同步")
class OffsiteFeishuTest(unittest.TestCase):
    def setUp(self):
        self.tmp = T.tmpdir("offsite")
        self.addCleanup(T.rm, self.tmp)
        T.make_config(self.tmp, feishu={"base": "bascnTEST", "tables": {"events": "", "actions": "", "reddit": "tblTEST"}})
        self.off = self.tmp / "offsite"
        self.off.mkdir()
        posts = {str(n): {"title": f"帖 {n}", "subreddit": "test", "created": "2026-10-01", "permalink": link(n), "comments": [],
                          "via": ["rss:test"]} for n in (1, 2, 3)}
        (self.off / "raw.json").write_text(json.dumps({"runs": [{"at": "2026-10-28 12:49"}], "posts": posts}), encoding="utf-8")
        (self.off / "tags.json").write_text(json.dumps({n: {"relevant": True} for n in posts}), encoding="utf-8")
        self.lark = self.tmp / "lark-cli"
        self.lark.write_text(FAKE.format(py=T.PY), encoding="utf-8")
        self.lark.chmod(0o755)

    def sync(self, plan, *options):
        (self.tmp / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        (self.tmp / "calls.jsonl").write_text("", encoding="utf-8")
        done = T.run([T.PY, SCRIPT, self.off, *options], env=T.env(self.tmp, LARK_CLI=str(self.lark)))
        calls = [json.loads(x) for x in (self.tmp / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        return done, [c for c in calls if "+record-batch-create" in c]

    def written(self):
        rows = json.loads((self.off / "_feishu_rows.json").read_text(encoding="utf-8"))["create_records"]
        return [r["原帖链接"] for r in rows]

    def test_only_rows_missing_from_every_page_are_written(self):
        done, writes = self.sync({"list": {"0": page([1], True), "1": page([2], False)}})
        self.assertEqual((done.returncode, len(writes)), (0, 1), done.stderr)
        self.assertEqual(self.written(), [link(3)])
        self.assertIn("待写入 1 行（表里已有 2）", done.stdout)

    def test_a_post_without_a_link_is_recognised_by_its_title(self):
        raw = json.loads((self.off / "raw.json").read_text(encoding="utf-8"))
        raw["posts"]["2"]["permalink"] = ""
        (self.off / "raw.json").write_text(json.dumps(raw), encoding="utf-8")
        listed = page([1, 2, 3], False)
        listed["data"]["data"][1][1] = None  # 表里那一行的链接也是空的
        done, writes = self.sync({"list": {"0": listed}})
        self.assertEqual((done.returncode, writes), (0, []), done.stderr)

    def test_nothing_new_writes_nothing(self):
        done, writes = self.sync({"list": {"0": page([1, 2, 3], False)}})
        self.assertEqual((done.returncode, writes), (0, []), done.stderr)

    def test_unreadable_table_stops_before_writing(self):
        summary = {"output": "records.ndjson", "count": 3}  # 新版命令行不带 --format json 时屏幕上的样子
        old_shape = {"ok": True, "data": {"items": [{"fields": {"原帖链接": link(1)}}]}}
        no_flag = {"ok": True, "data": {k: v for k, v in page([1], False)["data"].items() if k != "has_more"}}  # 看不出后面还有没有
        for plan in (summary, old_shape, no_flag, {"ok": False, "error": {"message": "unknown flag: --format"}}, page([], True)):
            with self.subTest(plan=plan):
                done, writes = self.sync({"list": {"0": plan}})
                self.assertNotEqual(done.returncode, 0)
                self.assertIn("先不写", done.stderr)
                self.assertIn((plan.get("error") or {}).get("message", ""), done.stderr)
                self.assertEqual(writes, [])

    def test_failed_write_is_not_reported_as_success(self):
        done, writes = self.sync({"list": {"0": page([1, 2], False)}, "write": {"ok": False, "error": {"message": "no permission"}}})
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("no permission", done.stderr)
        self.assertEqual(len(writes), 1)

    def test_dry_run_never_writes(self):
        done, writes = self.sync({"list": {"0": page([], False)}}, "--dry-run")
        self.assertEqual((done.returncode, writes), (0, []), done.stderr)
        self.assertIn("待写入 3 行", done.stdout)


if __name__ == "__main__":
    unittest.main()
