"""凑合做法 / 人群 / 场景三个附加字段，和机会分：词表清洗、tag.py 的校验、analyze.py 的三张榜。离线，手拼数据，不调模型。"""
import json
import sys
import unittest

import voctest as T

sys.path.insert(0, str(T.SKILL))
import voccfg  # noqa: E402


def review(i, star, tags, diy=(), who=(), where=(), read=True):
    r = {"star": star, "t": T.ms(2026, 11, 1 + i % 20), "sku": "米色 · 15 片", "vine": False, "verified": True, "title": "t", "en": f"review {i}", "zh": f"评论 {i}", "tags": list(tags)}
    if read:
        r.update({"diy": list(diy), "who": list(who), "where": list(where), "xtagger": "test"})
    return r


def synth(cfg, read=True):
    """40 条：边角翘 12 条（8 条在 4–5 星，其中 5 条自己加了胶带）；伤地板 4 条全在租房的人里（租房共 10 条）；其余只夸好看。"""
    rv, i = [], 0
    for k in range(12):
        rv.append(review(i, 5 if k < 8 else 2, ["边角翘、粘不住"], diy=["另加胶带或胶"] if k < 5 else [], who=["养狗"] if k < 3 else [], read=read)); i += 1
    for k in range(4):
        rv.append(review(i, 1, ["伤地板"], who=["租房"], read=read)); i += 1
    for k in range(6):
        rv.append(review(i, 5, ["好看"], who=["租房"], read=read)); i += 1
    for k in range(18):
        rv.append(review(i, 5, ["好看"], diy=["自己裁剪"] if k < 2 else [], where=["室外或门廊"] if k == 0 else [], read=read)); i += 1
    stage = {**cfg["tags"]["neg"], **cfg["tags"]["pos"]}
    used = ("边角翘、粘不住", "伤地板", "好看")
    return {"role": "自家", "product": {"asin": "B0SYNTH0002", "name": "合成品", "brand": "测试"}, "pulled": {}, "stars": {}, "reviews": rv,
            "tagsNeg": ["边角翘、粘不住", "伤地板"], "tagsPos": ["好看"], "tagStage": {t: stage[t] for t in used},
            "problems": [{"name": "边角翘、粘不住", "owner": "产品", "fix": "换胶"}], "praises": [], "summary": "", "insight": ""}


class ExtraFieldsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = T.tmpdir("extra")
        self.cfgp = T.make_config(self.tmp)
        self.cfg = json.loads(self.cfgp.read_text(encoding="utf-8"))
        self.env = T.env(self.tmp)

    def tearDown(self):
        T.rm(self.tmp)

    def analyze(self, d):
        p = self.tmp / d["product"]["asin"] / "data.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        r = T.run([T.PY, T.SKILL / "analyze.py", p], env=self.env, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return json.loads(p.read_text(encoding="utf-8"))["calc"], r.stdout

    def test_vocab_cleaning(self):
        c = self.cfg
        X = voccfg.extras(c)
        self.assertTrue(X["diy"] and X["who"] and X["where"])
        self.assertEqual(voccfg.extra(c, "who", ["狗", "养狗", "外星人", 3]), ["养狗"])            # 别名 → 一级词、去重、丢掉词表外的
        self.assertEqual(voccfg.extra(c, "diy", "另买胶带"), ["另加胶带或胶"])                      # 写成字符串也认
        self.assertEqual(voccfg.extra(c, "who", None), [])
        self.assertEqual(len(voccfg.extra(c, "who", X["who"], 2)), 2)                             # 最多留 2 个
        self.assertEqual(voccfg.diy_cost(c, "另加胶带或胶"), "另花钱")
        self.assertEqual(voccfg.extras({"tags": {}}), {"diy": [], "who": [], "where": []})        # 旧口径文件没有这几块：不报错

    def test_opportunity_is_high_star_mentions(self):
        calc, out = self.analyze(synth(self.cfg))
        row = next(r for r in calc["pareto"]["rows"] if r["name"] == "边角翘、粘不住")
        self.assertEqual((row["count"], row["hiCount"]), (12, 8))
        self.assertEqual(row["opportunity"], 20.0)                                               # 8 ÷ 40
        self.assertEqual(row["priority"], round(30.0 * 33.3 / 100, 1))                           # 原来的优先级分不变：30% × 33.3%
        self.assertEqual([r["name"] for r in calc["opportunity"]], ["边角翘、粘不住"])            # 伤地板全在 1 星里，不上机会榜
        self.assertEqual(calc["priority"][0]["name"], "伤地板" if calc["priority"][0]["priority"] > row["priority"] else "边角翘、粘不住")
        self.assertIn("机会分", out)

    def test_diy_board(self):
        calc, _ = self.analyze(synth(self.cfg))
        dy = calc["diy"]
        self.assertEqual((dy["n"], dy["people"], dy["share"]), (40, 7, 17.5))
        tape, cut = dy["rows"]
        self.assertEqual((tape["name"], tape["count"], tape["cost"], tape["hiShare"]), ("另加胶带或胶", 5, "另花钱", 100.0))
        self.assertEqual(tape["top"][0], {"name": "边角翘、粘不住", "count": 5})
        self.assertTrue(tape["act"])                                                             # 5 人、12.5%：过两条线
        self.assertEqual((cut["name"], cut["count"]), ("自己裁剪", 2))
        self.assertFalse(cut["act"])                                                             # 2 人：不到 min_count

    def test_segment_hot(self):
        calc, _ = self.analyze(synth(self.cfg))
        who = calc["segments"]["who"]
        self.assertEqual((who["n"], who["said"]), (40, 13))
        rent = next(r for r in who["rows"] if r["name"] == "租房")
        self.assertEqual((rent["n"], rent["avgStar"], rent["negShare"]), (10, 3.4, 40.0))
        self.assertEqual(rent["top"][0]["name"], "伤地板")
        dog = next(r for r in who["rows"] if r["name"] == "养狗")
        self.assertTrue(dog["small"])                                                            # 3 条：样本少
        self.assertEqual([(h["seg"], h["name"], h["lift"]) for h in who["hot"]], [("租房", "伤地板", 4.0)])   # 40% ÷ 10%
        self.assertEqual(calc["segments"]["where"]["rows"][0]["name"], "室外或门廊")

    def test_unread_reviews_skip_boards(self):
        calc, out = self.analyze(synth(self.cfg, read=False))
        self.assertNotIn("diy", calc)
        self.assertNotIn("segments", calc)
        self.assertEqual(calc["opportunity"][0]["hiCount"], 8)                                    # 机会分不依赖新字段
        self.assertNotIn("凑合", out)

    def test_projection_uses_real_sample_size(self):
        """投影数据（条数 = 真实 × k）：门槛按真实样本量判断，8 条变体 = 1 条真实评论，不能算「3 人以上」。"""
        d = synth(self.cfg)
        d["projection"] = {"k": 8, "realReviews": 5}
        calc, _ = self.analyze(d)
        self.assertEqual(calc["opportunity"], [])                                                # 8 条高星 ÷ 8 = 1 条真实
        self.assertFalse(calc["diy"]["rows"][0]["act"])
        self.assertEqual(calc["segments"]["who"]["hot"], [])
        self.assertTrue(all(r["small"] for r in calc["segments"]["who"]["rows"]))

    def test_feishu_row_has_extra_columns(self):
        """写飞书的评论行：有值才带三列，空的不带。"""
        tools = next(p for p in (T.TOOLS, T.SKILL) if (p / "events_to_feishu.py").exists())
        r1, r2 = review(0, 5, ["好看"], diy=["另加胶带或胶"], who=["养狗"]), review(1, 5, ["好看"])
        code = ("import sys, json; sys.argv=['x']; sys.path[:0]=[%r, %r]; import events_to_feishu as E;"
                "print(json.dumps([E.review_row('B0X','B0X',r,'R-1',{}) for r in json.loads(%r)], ensure_ascii=False))") % (str(tools), str(T.SKILL), json.dumps([r1, r2]))
        r = T.run([T.PY, "-c", code], env=self.env, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        a, b = json.loads(r.stdout)
        self.assertEqual((a["买家自己补救"], a["谁在买"]), (["另加胶带或胶"], ["养狗"]))
        self.assertNotIn("用在哪", a)
        self.assertFalse({"买家自己补救", "谁在买", "用在哪"} & set(b))

    def test_validate_extra(self):
        code = ("import sys, json; sys.argv=['tag.py','x']; sys.path.insert(0, %r); import tag;"
                "ok, bad, _ = tag.validate_extra([{'i':0,'diy':['另买胶带','瞎编'],'who':['狗'],'where':['门廊','室外']},{'i':1,'diy':[],'who':[]},{'i':3,'diy':[],'who':[],'where':'门廊'},'x'], [0,1,2,3]);"
                "print(json.dumps({'ok':ok,'bad':bad}, ensure_ascii=False))") % str(T.SKILL)
        r = T.run([T.PY, "-c", code], env=self.env, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["ok"], {"0": {"diy": ["另加胶带或胶"], "who": ["养狗"], "where": ["室外或门廊"]},
                                      "3": {"diy": [], "who": [], "where": ["室外或门廊"]}})          # 单个值写成字符串也收
        self.assertEqual(out["bad"], [1, 2])                                                      # 缺字段 / 没回 → 重打

    def test_main_prompt_untouched(self):
        """打标签的提示词里不出现三个附加字段：它们走单独一次调用。"""
        code = ("import sys; sys.argv=['tag.py','x']; sys.path.insert(0, %r); import tag;"
                "a = tag.system_prompt({'name':'x'}); b = tag.extra_system_prompt({'name':'x'});"
                "print(int('diy' in a), int('diy' in b and 'who' in b and 'where' in b))") % str(T.SKILL)
        r = T.run([T.PY, "-c", code], env=self.env, cwd=self.tmp)
        self.assertEqual(r.stdout.strip(), "0 1", r.stderr)


if __name__ == "__main__":
    unittest.main()
