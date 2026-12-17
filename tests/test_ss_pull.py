"""ss_pull.py（卖家精灵 MCP v2）--merge --new-only 的去重和返回解析：用 VOC_SS_STUB 离线桩（从样例评论拼出的 v2 原始响应），不联网。

覆盖：首次并入、重复页全是已有评论就停、旧库压缩 / 截断行按实词重合认同一条并换真原话、新评论排最前、--no-detail、缺页报错、演示数据不并；
v2 的：SSE 外形、扣费单位按 billing 记、报错不当成功、没抓全（allStarsDone=false）就重查、没有星级 / 日期的评论不并入、三种日期写法都换成北京时间 0 点毫秒、
增量一页 20 条且条数上限 = --pages × 100、不留买家名；联网那条路（握手、翻页排序参数、404 会话找不到原样重发）对本机假服务器跑。
"""
import datetime as dt
import json
import re
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import voctest as T

ASIN = "B0TEST00001"
BJ = dt.timezone(dt.timedelta(hours=8))


def rpc(data, charged=1):
    """v2 成功体：result.content = [数据, billing]，structuredContent = 数据（照 2026-12-17 实测返回的外形）。"""
    bill = {"billing": {"chargedUnits": charged, "remainingUnits": 900, "requestId": "test"}}
    return {"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)},
                                                              {"type": "text", "text": json.dumps(bill)}],
                                                  "structuredContent": data, "isError": False}}


def rpc_error(code, message, retryable=False):
    err = {"error": {"code": code, "message": message, "retryable": retryable}}
    bill = {"billing": {"chargedUnits": 0, "remainingUnits": 900, "requestId": "test"}}
    return {"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": json.dumps(err, ensure_ascii=False)},
                                                              {"type": "text", "text": json.dumps(bill)}],
                                                  "structuredContent": err, "isError": True}}


def sse(msg):
    return f"id: test\nevent: message\ndata: {json.dumps(msg, ensure_ascii=False)}\n\n"


def bj_day(ms):
    return dt.datetime.fromtimestamp(ms / 1000, BJ).strftime("%Y-%m-%d")


def bj_ms(day):
    return int(dt.datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=BJ).timestamp() * 1000)


def detail_payload():
    return {"items": [{"asin": ASIN, "parentAsin": "B0TESTPAR01", "brand": "TestBrand", "seller": {"type": "FBA", "id": "A1TEST", "name": "Seller"},
                       "title": "Test stair treads", "price": 29.99, "rating": 4.3, "reviewCount": 120, "bsr": 3456, "bsrLabel": "Home & Kitchen",
                       "subcategories": [{"rank": 12, "code": "1234", "label": "Stair Treads"}], "availableDate": "2024-05-01",
                       "zoomImageUrl": "https://example.invalid/img.jpg", "resultStatus": "success"}]}


def review_item(i, r):
    """v2 asin_review_list 的一条评论（字段照 2026-12-17 真返回：date 是 UTC 0 点的 date-time，已购叫 verified）。"""
    return {"reviewId": f"R{i:04d}", "date": bj_day(r["t"]) + "T00:00:00.000Z", "star": r["star"], "title": r.get("title") or f"Title {i}",
            "content": r["en"], "author": "Some Buyer", "verified": True, "vine": False, "free": False, "likes": None, "image": False,
            "images": None, "video": False, "videos": None, "skus": [f"Size: {r['sku']}"] if r.get("sku") else None,
            "asin": ASIN, "parent": "B0TESTPAR01", "createTime": "2026-11-30T04:49:12.150Z"}


def items_from_example(n, min_words=12):
    rows = [r for r in T.example_data()["reviews"] if not r.get("vine") and len(r["en"].split()) >= min_words]
    out = [review_item(i, r) for i, r in enumerate(rows[:n])]
    assert len(out) == n, f"样例里够长的评论不够 {n} 条"
    return out


def reviews_payload(items, done=True):
    """顶层只剩这几个（12 月起没有 collectionStatus 了）。"""
    return {"reviews": items, "allStarsDone": done, "totalReviewCount": len(items), "totalReviewsAllStars": len(items), "translated": False}


def stub_dir(tmp, items, name="stub", done=True):
    d = tmp / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "detail.raw.json").write_text(sse(rpc(detail_payload())), encoding="utf-8")          # 详情桩按 SSE 原样存，走一遍 SSE 解析
    (d / "reviews-1.raw.json").write_text(json.dumps(rpc(reviews_payload(items, done), charged=1 if items else 0), ensure_ascii=False),
                                          encoding="utf-8")                                    # 空结果不扣
    return d


class SsPullTest(unittest.TestCase):
    def setUp(self):
        self.tmp = T.tmpdir("sspull")
        self.data = self.tmp / "data"
        self.data.mkdir()
        T.make_config(self.tmp)
        self.items = items_from_example(12)
        self.stub = stub_dir(self.tmp, self.items)

    def tearDown(self):
        T.rm(self.tmp)

    def pull(self, *args, stub=None):
        r = T.run([T.PY, T.SS_PULL, ASIN, "--merge", "--json", *args], env=T.env(self.tmp, self.data, VOC_SS_STUB=str(stub or self.stub), VOC_SS_WAIT="0"), cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return T.last_json(r.stdout), r.stderr

    def data_json(self):
        return json.loads((self.data / ASIN / "data.json").read_text(encoding="utf-8"))

    def test_first_merge_then_nothing_new(self):
        j, _ = self.pull("--pages", "3")
        self.assertEqual((j["new"], j["calls"], j["units"], j["pages"], j["detail"], j["errors"], j["upgraded"], j["allStarsDone"]),
                         (12, 2, 2, 1, True, [], 0, True))
        d = self.data_json()
        self.assertEqual(len(d["reviews"]), 12)
        self.assertEqual([r["t"] for r in d["reviews"]], sorted((r["t"] for r in d["reviews"]), reverse=True))
        self.assertTrue(all(r["zh"] == "" and r["tags"] == [] and "title" in r for r in d["reviews"]))
        # 评论时间 = 北京时间当天 0 点（和 v1 存的 t 同口径）；verified 取 purchased；不留买家名
        self.assertEqual(sorted(r["t"] for r in d["reviews"]), sorted(bj_ms(it["date"][:10]) for it in self.items))
        self.assertTrue(all(r["verified"] for r in d["reviews"]))
        self.assertNotIn("Some Buyer", json.dumps(d, ensure_ascii=False))
        p = d["product"]
        self.assertEqual((p["asin"], p["parent"], p["brand"], p["seller"], p["price"], p["rating"], p["ratings"]),
                         (ASIN, "B0TESTPAR01", "TestBrand", "Seller", 29.99, 4.3, 120))
        self.assertEqual(p["bsr"], "Stair Treads 第 12 名")
        self.assertEqual(p["launched"], "2024-05-01")
        self.assertEqual(p["image"], "https://example.invalid/img.jpg")
        self.assertEqual(d["pulled"]["total"], 12)
        self.assertEqual((d["pulled"]["calls"], d["pulled"]["units"]), (2, 2))
        self.assertEqual((d["pulled"]["lastPull"]["stopped"], d["pulled"]["lastPull"]["allStarsDone"]), ("拉完", True))
        self.assertEqual(sum(d["stars"].values()), 12)
        # 第二次：同一页全是已有评论 → 一条不加（不满一页，停止原因仍是「拉完」）
        j, _ = self.pull("--pages", "3", "--new-only")
        self.assertEqual((j["new"], j["upgraded"], j["pages"], j["calls"]), (0, 0, 1, 2))
        d2 = self.data_json()
        self.assertEqual(len(d2["reviews"]), 12)
        self.assertEqual(d2["pulled"]["lastPull"]["stopped"], "拉完")
        self.assertEqual((d2["pulled"]["calls"], d2["pulled"]["units"]), (4, 4))
        self.assertEqual([r["en"] for r in d2["reviews"]], [r["en"] for r in d["reviews"]])

    def test_full_page_of_known_reviews_stops(self):
        """整整一页（--limit 20）都是已有评论：--new-only 第一页就停，不翻第二页，停止原因记下来。"""
        stub20 = stub_dir(self.tmp, items_from_example(20, min_words=1), "stub20")
        j, _ = self.pull("--pages", "1", "--limit", "20", stub=stub20)
        self.assertEqual((j["new"], j["errors"]), (20, []))
        j, _ = self.pull("--pages", "3", "--new-only", "--limit", "20", stub=stub20)
        self.assertEqual((j["new"], j["pages"], j["calls"], j["errors"]), (0, 1, 2, []))
        self.assertEqual(self.data_json()["pulled"]["lastPull"]["stopped"], "这一页全是已有评论")

    def test_legacy_rows_upgraded_not_duplicated(self):
        """旧库里 Agent 手工压缩过的行：没有 title、原话截断、时间戳差 1 小时跨天 → 认作同一条，换真原话、补 title，tags / id 不动。"""
        self.pull("--pages", "1")
        d = self.data_json()
        legacy_idx = [0, 3, 7]
        for i in legacy_idx:
            r = d["reviews"][i]
            r["en"] = " ".join(r["en"].split()[:8])                        # 短于 160 字，精确键对不上，只能靠实词重合认
            del r["title"]
            r["t"] = r["t"] + 3600 * 1000
            r["tags"] = ["好看"]
            r["zh"] = "旧中文"
            r["id"] = f"R-{ASIN}-{i:03d}"
        (self.data / ASIN / "data.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        j, _ = self.pull("--pages", "2", "--new-only")
        self.assertEqual((j["new"], j["upgraded"]), (0, 3))
        d2 = self.data_json()
        self.assertEqual(len(d2["reviews"]), 12)
        full = {it["content"] for it in self.items}
        for r in d2["reviews"]:
            self.assertIn(r["en"], full)
            self.assertIn("title", r)
        for i in legacy_idx:
            r = d2["reviews"][i]
            self.assertEqual((r["tags"], r["zh"], r["id"]), (["好看"], "旧中文", f"R-{ASIN}-{i:03d}"))
        self.assertEqual(d2["pulled"]["lastPull"]["upgraded"], 3)

    def test_new_review_goes_first(self):
        self.pull("--pages", "1")
        extra = {**review_item(99, {"t": bj_ms("2026-11-01"), "star": 1, "en": "They peeled right off the stairs after one week and the dog slid down."}),
                 "title": "Peeled off", "skus": ["Color: Grey"]}
        stub2 = stub_dir(self.tmp, [extra] + self.items, "stub2")
        j, _ = self.pull("--pages", "2", "--new-only", stub=stub2)
        self.assertEqual((j["new"], j["upgraded"]), (1, 0))
        d = self.data_json()
        self.assertEqual(len(d["reviews"]), 13)
        self.assertEqual(d["reviews"][0]["en"], extra["content"])
        self.assertEqual((d["reviews"][0]["sku"], d["reviews"][0]["star"], d["reviews"][0]["tags"], d["reviews"][0]["zh"]), ("Grey", 1, [], ""))
        self.assertEqual(d["reviews"][0]["t"], bj_ms("2026-11-01"))
        self.assertEqual(d["pulled"]["lastPull"]["new"], 1)

    def test_no_detail_and_missing_page(self):
        j, _ = self.pull("--pages", "1", "--no-detail")
        self.assertEqual((j["calls"], j["units"], j["detail"]), (1, 1, False))
        self.assertNotIn("brand", self.data_json()["product"])
        # 整整一页（--limit 20）且 --pages 2：第二页桩文件不存在 → errors 里记下来，第一页照样并入
        items20 = items_from_example(20, min_words=1)
        j, _ = self.pull("--pages", "2", "--limit", "20", stub=stub_dir(self.tmp, items20, "stub20"))
        self.assertEqual(j["errors"], ["reviews-2.raw.json"])
        self.assertEqual(j["pages"], 1)
        both = {(it["star"], it["content"]) for it in self.items + items20}                   # 两次拉的去重合并（样例评论变多时，前 12 条长评论不一定都在前 20 条里）
        self.assertEqual(len(self.data_json()["reviews"]), len(both))

    def test_error_is_not_success(self):
        """卖家精灵报错（isError）不当成功：不算调用、不扣单位，errors 记下来，报错原文打出来。"""
        bad = self.tmp / "bad"
        bad.mkdir()
        (bad / "detail.raw.json").write_text(json.dumps(rpc(detail_payload())), encoding="utf-8")
        (bad / "reviews-1.raw.json").write_text(json.dumps(rpc_error("ERROR_PARAM", "offset 超出范围"), ensure_ascii=False), encoding="utf-8")
        j, err = self.pull("--pages", "1", stub=bad)
        self.assertEqual((j["calls"], j["units"], j["errors"], j["new"], j["pages"]), (1, 1, ["reviews-1.raw.json"], 0, 0))
        self.assertIn("ERROR_PARAM", err)

    def test_not_done_rechecks_then_merges(self):
        """评论还没抓全（allStarsDone=false）：等 VOC_SS_WAIT 秒再查第 1 页，最多 2 次；还没抓全也照样并入，并标出来。"""
        j, err = self.pull("--pages", "1", stub=stub_dir(self.tmp, self.items, "fetching", done=False))
        self.assertEqual((j["new"], j["calls"], j["units"], j["pages"], j["allStarsDone"], j["errors"]), (12, 4, 4, 1, False, []))   # 详情 1 + 第 1 页 3 次
        self.assertIn("还没抓全", err)
        self.assertEqual((len(self.data_json()["reviews"]), self.data_json()["pulled"]["lastPull"]["allStarsDone"]), (12, False))
        j, _ = self.pull("--pages", "1", stub=stub_dir(self.tmp, [], "empty"))                # 空结果不扣单位
        self.assertEqual((j["new"], j["calls"], j["units"], j["allStarsDone"]), (0, 2, 1, True))

    def test_rows_without_star_and_date_forms(self):
        """没有星级（没解析出来给 0）/ 日期的不并入；三种日期写法换成同一个北京时间 0 点；已购标记新旧字段名都认。"""
        items = items_from_example(6)
        items[0]["star"] = 0
        items[1]["date"] = None
        items[2]["date"] = "2026-10-31T16:00:00.000Z"                                         # 北京时间 11-01 0 点写成 UTC
        items[3]["date"] = "2026-11-01"
        items[4]["date"] = str(bj_ms("2026-11-01"))
        items[5] = {**{k: v for k, v in items[5].items() if k != "verified"}, "purchased": True, "date": "2026-11-01T00:00:00+0000"}
        j, _ = self.pull("--pages", "1", stub=stub_dir(self.tmp, items, "mixed"))
        self.assertEqual((j["new"], j["skipped"]), (4, 2))
        d = self.data_json()
        self.assertEqual([r["t"] for r in d["reviews"]], [bj_ms("2026-11-01")] * 4)
        self.assertTrue(all(r["verified"] and 1 <= r["star"] <= 5 for r in d["reviews"]))
        self.assertEqual(d["pulled"]["lastPull"]["skipped"], 2)

    def test_incremental_uses_small_pages_same_cap(self):
        """增量默认一页 20 条（每 20 条扣 1 单位）：整页已有就停；--pages 1 的上限仍是 100 条，所以整页都是新的会接着翻第 2 页。"""
        stub20 = stub_dir(self.tmp, items_from_example(20, min_words=1), "stub20")
        j, _ = self.pull("--pages", "1", "--new-only", stub=stub20)                            # 库是空的：整页 20 条都是新的 → 去翻第 2 页（桩没有）
        self.assertEqual((j["new"], j["errors"]), (20, ["reviews-2.raw.json", "reviews-3.raw.json", "reviews-4.raw.json", "reviews-5.raw.json"]))
        j, _ = self.pull("--pages", "1", "--new-only", stub=stub20)
        self.assertEqual((j["new"], j["pages"], j["errors"]), (0, 1, []))
        self.assertEqual(self.data_json()["pulled"]["lastPull"]["stopped"], "这一页全是已有评论")

    def test_demo_data_untouched(self):
        p = self.data / ASIN / "data.json"
        p.parent.mkdir(parents=True)
        demo = {"demo": True, "product": {"asin": ASIN}, "pulled": {"source": "演示数据"}, "stars": {}, "reviews": [], "events": [], "tagsNeg": [], "tagsPos": [], "problems": [], "praises": []}
        p.write_text(json.dumps(demo, ensure_ascii=False), encoding="utf-8")
        j, err = self.pull("--pages", "1")
        self.assertEqual(j["new"], 0)
        self.assertIn("演示数据", err)
        self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["reviews"], [])

    def test_stub_shape_matches_v2(self):
        """桩的外形 = 卖家精灵 v2 原始返回（顶层键 + billing）；本机有真缓存页时顺手比一下字段（报错页、空页跳过）。"""
        msg = json.loads((self.stub / "reviews-1.raw.json").read_text(encoding="utf-8"))
        inner = json.loads(msg["result"]["content"][0]["text"])
        self.assertEqual(set(inner), {"reviews", "allStarsDone", "totalReviewCount", "totalReviewsAllStars", "translated"})
        self.assertEqual(json.loads(msg["result"]["content"][1]["text"])["billing"]["chargedUnits"], 1)
        for p in sorted(T.SKILL.glob("*/_raw/reviews-1.raw.json")):
            real = json.loads(p.read_text(encoding="utf-8"))
            r = json.loads((((real.get("result") or {}).get("content") or [{}])[0]).get("text") or "{}")
            if not r.get("reviews"):
                continue
            x = r["reviews"][0]
            self.assertTrue({"date", "star", "title", "content", "vine", "skus"} <= set(x))
            self.assertTrue({"verified", "purchased"} & set(x))
            self.assertTrue(re.match(r"\d{4}-\d{2}-\d{2}", str(x["date"])))
            break


class LivePathTest(unittest.TestCase):
    """联网那条路，对本机假服务器（不发会话头，像本机号池）：握手一次、翻页 / 排序参数、404 原样重发不算失败。"""

    def setUp(self):
        self.tmp = T.tmpdir("sspull-live")
        T.make_config(self.tmp)
        self.seen, self.lost = [], [2]                                                         # lost：头两次评论请求回 404
        test = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, code, msg=None):
                self.send_response(code)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                if msg:
                    self.wfile.write(sse(msg).encode())

            def do_POST(self):
                b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                test.seen.append((b["method"], (b.get("params") or {}).get("name"), (b.get("params") or {}).get("arguments")))
                if b["method"] == "initialize":
                    return self.send(200, {"jsonrpc": "2.0", "id": b["id"], "result": {"protocolVersion": "2025-03-26", "capabilities": {}}})
                if b["method"] != "tools/call":
                    return self.send(202)
                if b["params"]["name"] == "asin_review_list" and test.lost[0] > 0:
                    test.lost[0] -= 1
                    return self.send(404)
                data = detail_payload() if b["params"]["name"] == "asin_detail" else reviews_payload(items_from_example(5))
                self.send(200, {**rpc(data), "id": b["id"]})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        T.rm(self.tmp)

    def test_live_path(self):
        env = T.env(self.tmp, self.tmp / "data")
        cfg = self.tmp / "home" / ".hermes/profiles/voc"
        cfg.mkdir(parents=True)
        (cfg / "config.yaml").write_text(f"mcp_servers:\n  sellersprite:\n    url: http://127.0.0.1:{self.srv.server_address[1]}/mcp\n"
                                         "    headers:\n      secret-key: test-key\n", encoding="utf-8")
        r = T.run([T.PY, T.SS_PULL, ASIN, "--merge", "--new-only", "--json"], env=env, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        j = T.last_json(r.stdout)
        self.assertEqual((j["new"], j["calls"], j["units"], j["errors"]), (5, 2, 2, []))
        self.assertNotIn("失败", r.stderr)
        self.assertEqual([m for m, _, _ in self.seen].count("initialize"), 1)                   # 没有会话头也只握手一次
        args = [a for _, n, a in self.seen if n == "asin_review_list"]
        self.assertEqual(args, [{"marketplace": "US", "asin": ASIN, "page": 1, "size": 20, "sortField": "DATE", "sortOrder": "DESC"}] * 3)


if __name__ == "__main__":
    unittest.main()
