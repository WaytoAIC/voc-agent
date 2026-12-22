# Changelog

## v2.1.2 · 2026-12-22

- **修时间线**：数据目录的 `_eval/` 里放了不止一份评测结果（`eval-<日期>.json`）时，`skill/timeline.py` 会报错退出，`timeline.json` 不再更新，工作台的 `/api/timeline` 拿不到内容，每周运转也不会提示失败。现在按文件名里的日期排好再读，「模型打标」功能卡取最新一份。补了一条放两份评测结果的测试。
- **每周运转不再报「git add 失败」，没提交时说清原因**：默认配置下数据目录 `voc-reports/` 在 `.gitignore` 里，第 7 步自动提交必然失败。现在被忽略的文件一律不提交（以前用 `git add -f` 提交过的也一样），终端写「跳过提交：原因」，最后「完成」那行也带上。周报和时间线照样写在本机。
- **说法改成实话**：默认不进 git、不会自动提交。README、DEPLOY、SKILL、「资产沉淀」功能卡和工作台「运行记录」下面那句话都改了。想用 git 留每周历史，先把项目放进自己的私有仓，再删掉 `.gitignore` 里 `voc-reports/` 那一行；`.gitignore` 补了几行，挡住真实店铺数据、接口原始返回（`*.raw.json`、`offsite/raw.json`）、日志、运行记录和群消息草稿，别一起删。
- **只装了技能时，数据放在当前目录的 `voc-reports/`**，和 SKILL.md 说的一致。原来没建 `voc.config.json` 时，每周运转和时间线会写到技能安装目录旁边（例如 `~/.claude/skills/voc-reports/`）。那里有产品数据、当前目录的 `voc-reports/` 里还没有的，接着用旧位置，并提醒怎么挪。在完整仓库里用，或者设了 `VOC_DATA_DIR` / `VOC_CONFIG` 的，位置不变。
- **导评论、导退货、拉评论默认都写进同一个数据目录**，和别的脚本一样。原来 `skill/import_events.py`、`skill/import_reviews.py` 不加 `--out` 时去仓库根目录找产品数据，照 SKILL.md 的写法导退货一定报「还不存在」；`workbench/ss_pull.py` 写到启动时所在目录的 `voc-reports/`，后面的脚本读不到。`import_events.py` 结尾提示的下一步命令，也改成真实存在的 `tag.py` 路径。以前不加 `--out` 导进来的评论在仓库根目录的 `<ASIN>/` 里（只装了技能的，在技能目录旁边），挪进 `voc-reports/` 就能接着用。
- **每周运转拉起来的脚本和它用同一份口径**。原来只装了技能、自己项目里有 `voc.config.json` 的，或者 `VOC_CONFIG` 写相对路径又从别的目录启动的，新评论会按样例（楼梯踏板）的词表打标，时间线也变成样例的。以前这样跑过的，用 `tag.py <ASIN>/data.json --all` 重打一遍（会调模型）。
- 每周运转找不到 `dashboard.py` 时（只装了技能就没有它）跳过看板并写明，不再算失败，群消息草稿里也不说「看板已更新」。
- `VOC_DATA_DIR` 写相对路径时按当前目录换成绝对路径。原来不在仓库根目录跑每周运转时，它拉起来的脚本会写到另一个地方。
- `skill/actions.py check --draft`：行动卡巡检稿改写进数据目录（原来写在 `skill/` 里，时间线和每周提交都读不到），每周提交的清单也加上它。没有行动卡、又没接飞书时，只提示一句「还没有行动卡」就正常退出。
- `skill/tag.py`：
  - `eval` 的结果改写进数据目录的 `_eval/`（原来写在 `skill/examples/`，时间线读不到）。
  - 带 `--n` 或 `--golden` 的算试跑，另存成 `试跑-<时间>.json`，不盖当天的正式结果，也不进时间线。
  - 没过校验的模型原始回复写到数据目录的 `_eval/bad/`，不再写进程序目录。
  - `golden-build` 从数据目录抽样（原来到 `skill/` 里找，找不到就退出），写到 `skill/_eval/golden.json`，不动自带的样例金标 `skill/examples/golden.json`。
- **以前的评测结果怎么接着显示**：挪进项目的 `voc-reports/_eval/`。在完整仓库里用的，去 `skill/examples/` 找 `eval-*.json`；装成技能的，`install.sh` 升级时会先把它们挪到技能目录的 `_eval/`（原来会连同 `examples/` 一起删掉），并打印放在哪。
- `skill/timeline.py`：数据目录还不存在时自己建，不再报错。
- `agent/distribution.yaml` 的版本号跟上仓库版本（v1.6.0 起一直停在 1.5.0）。
- **站外讨论写飞书不再写重**（`skill/offsite/to_feishu.py`）：飞书命令行 `lark-cli` 1.0.98 换了返回格式，表里已有的行会读成空的，重跑一次就把整批再写一遍。现在按新格式翻页读全，没有原帖链接的按标题认；读不全就停下，一行不写；写入失败时退出码不为 0。要用 1.0.98 或更新的 `lark-cli`。
- 每周自动提交只带它自己管的那几类文件（数据、报告、看板、行动卡、时间线、周报）。以前会把你已经 `git add`、还没提交的别的文件一起提交掉。仓里有合并没做完时跳过提交，并说明原因。
- `weekly.py --help` 只打印说明，参数打错就停。以前不管写什么都会直接开跑，会花额度、写飞书。
- 设了 `VOC_CONFIG` 或 `VOC_DATA_DIR` 再导退货时，`import_events.py` 打印的下一步命令也带上它们，照抄就能跑。
- 站外采集切成几份再打标时，`.gitignore` 也挡住 `offsite/parts/`（里面可能有 Reddit 用户名）。
  Fix: with more than one `eval-<date>.json` in the data directory's `_eval/`, `timeline.py` crashed, so `timeline.json` stopped updating while the weekly run still reported success. Evaluation files are now read in filename (date) order and the tagging card shows the latest one. The weekly run no longer fails at `git add` when the data directory is git-ignored (the default); it skips the commit and prints why, also in the final summary line, and the docs and the workbench now say that nothing is committed by default. To keep weekly history in git, move the project into your own private repository, then delete only the `voc-reports/` line from `.gitignore`; new lines below it keep real store data, raw API responses (`*.raw.json`, `offsite/raw.json`), logs, run records and message drafts out. When only the skill is installed and there is no `voc.config.json`, scripts now use `voc-reports/` in the current directory, as SKILL.md says, instead of a folder next to the skill; if product data sits in the old folder and the current directory's `voc-reports/` has none yet, the old folder keeps being used and the script tells you how to move it. `import_events.py`, `import_reviews.py` and `ss_pull.py` now default to the same data directory as every other script: the two importers used to look in the repository root, so importing returns the way SKILL.md describes always failed, and `ss_pull.py` wrote to `voc-reports/` under whatever directory you started it in. The next-step command printed by `import_events.py` points to the real `tag.py`. Reviews you imported without `--out` before are in `<ASIN>/` at the repository root (or next to the installed skill); move that folder into `voc-reports/` to keep using them. The weekly run now passes its own config file to the scripts it starts. With only the skill installed and your own `voc.config.json` in your project, or with a relative `VOC_CONFIG` and another starting directory, new reviews used to be tagged with the sample (stair tread) vocabulary and the timeline became the sample's; if you ran it that way, re-tag with `tag.py <ASIN>/data.json --all` (this calls the model). Without `dashboard.py` (skill-only install) the weekly run skips the dashboard and says so instead of reporting a failure. A relative `VOC_DATA_DIR` is resolved to an absolute path. `actions.py check --draft` and `tag.py eval` write into the data directory (`actions_check.md`, `_eval/`), where the timeline and the weekly commit look for them; with no action cards and no Feishu, `check` just says so. `eval --n` / `--golden` is a trial run saved under another name, so it never replaces the official result of the day. Rejected model replies go to `_eval/bad/` in the data directory; `golden-build` samples the data directory and writes `skill/_eval/golden.json`, leaving the bundled sample alone. `install.sh` moves earlier `eval-*.json` files out of `examples/` into the skill's `_eval/` before replacing that folder, and prints where they are. `timeline.py` creates the data directory if it is missing. Writing Reddit threads to Feishu (`skill/offsite/to_feishu.py`) no longer duplicates rows with `lark-cli` 1.0.98, which changed its output so existing rows were read as an empty table; it now reads every page, matches threads without a link by title, writes nothing if the table cannot be read completely, and exits non-zero when a write fails. It needs `lark-cli` 1.0.98 or later. The weekly commit now contains only the files this run changed, not other files you had already staged. The next-step command printed by `import_events.py` carries `VOC_CONFIG` / `VOC_DATA_DIR` when they are set. `.gitignore` also covers `offsite/parts/`.

## v2.1.1 · 2026-12-17

- `skill/tag.py`：读 `diy` / `who` / `where` 时，模型偶尔把单个值写成字符串而不是数组，原来会反复重打、最后漏掉，现在照收。
- `skill/analyze.py`：凑合榜里兜底的「其他做法」（词表最后一项）不再建议起草行动，它说不出具体做什么。
  `tag.py` accepts a bare string for the three new fields; the catch-all workaround no longer suggests an action.

## v2.1.0 · 2026-12-17

- **产品页总览多三块**：
  - **好评里的「但是」**（机会分 = 4–5 星评论里提到这个问题的条数 ÷ 全部评论数）。原来的优先级分只看低星，给了好评还在说的问题会被压成零；现在两张榜分开排。
  - **买家自己在补救**（凑合榜）：另加胶带、自己裁剪、打钉子……多少人、代价、为了解决哪个问题。
  - **谁在买、用在哪**：人群 / 场景 × 问题，标出集中在某类人身上的问题。
- `skill/tag.py`：评论多三个字段 `diy` / `who` / `where`，词表在 `voc.config.json` 的 `diy` / `segments`。单独一次模型调用（和打标签混在一起会拉低标签一致率）。新评论自动读，**老数据补一次 `--extra`**，不动已有 `zh` / `tags`。`eval` 多报三个一致率，线在 `acceptance.eval_extra_pct`；金标 50 条补了这三个字段的答案（AI 标，待人工抽查）。
- `skill/analyze.py`：`calc.opportunity` / `calc.diy` / `calc.segments`。投影数据的条数门槛按真实样本量（条数 ÷ k）判断。
- `skill/events_to_feishu.py`：评论行多写「买家自己补救 / 谁在买 / 用在哪」三列。`--add-columns` 给老表建列，`--backfill` 给旧行回填；老表没有这三列时照常写其他列，不报错。一键建库模板同步加了三列。
- **升级**：把 `skill/voc.config.example.json` 里的 `diy`、`segments`、`thresholds.opportunity / diy / segment_hot`、`acceptance.eval_extra_pct` 抄进自己的 `voc.config.json`，词按自己的品类改；不抄也能跑，只是没有后两块。
  The product page gains three panels: complaints inside 4–5★ reviews (opportunity score), workarounds buyers made themselves, and who buys / where it is used crossed with complaints. Reviews get three new fields (`diy`, `who`, `where`) read in a separate model call; run `tag.py --extra` once for existing data. The Feishu events table gets three matching columns (`--add-columns`, `--backfill`). To upgrade, copy the new `diy` / `segments` / threshold blocks from the example config; without them everything else still works.

## v2.0.6 · 2026-12-17

- `workbench/ss_pull.py` 不写 `--pages` 时最多拉 200 条评论（原来默认 10 页，v2.0.3 起一页 100 条，等于 1000 条；卖家精灵按每 20 条 1 单位计费后会扣到 50 单位）。`agent/SOUL.md` 里直连兜底那条命令同步改成 `--pages 2`，写明最多扣多少。已经装好的 Agent 把自己 `SOUL.md` 里的 `--pages 10` 改成 `--pages 2`。
- 测试：缺页那条按实际内容算去重条数，不再假设样例评论的排列。
  `ss_pull.py` now defaults to at most 200 reviews (was up to 1,000, i.e. 50 units under the new per-20-rows billing); the fallback command in `agent/SOUL.md` uses `--pages 2`. If you already installed the agent, change `--pages 10` to `--pages 2` in your own `SOUL.md`.

## v2.0.5 · 2026-12-17

- **评论又拉不到了：卖家精灵 12 月上旬改了 `asin_review_list`**，旧参数（`sort` / `limit` / `offset`）直接报「不支持参数」，周跑从 12-10 起拿不到新评论。`workbench/ss_pull.py` 跟着改：
  - 翻页排序换成 `page` / `size` / `sortField=DATE` / `sortOrder=DESC`（不写排序它默认按点赞数排，增量会漏掉新评论）。
  - 计费变成按返回条数每 20 条 1 单位，所以增量（`--new-only`）默认一页 20 条、整页已有就停，通常每个 ASIN 2 单位；`--pages N` 的上限仍是 N × 100 条。全量仍一页 100 条。
  - 评论改成实时抓取：返回 `allStarsDone=false` 时等 `VOC_SS_WAIT` 秒（默认 30）再查第 1 页，最多 2 次；结果里用 `allStarsDone` 代替原来的 `status`。
  - 日期认三种写法（`yyyy-MM-dd`、带时区的 date-time、毫秒），都换成北京时间 0 点；已购标记 `verified` / `purchased` 都认；星级 0（没解析出来）不并入。
  - 直连时约三成请求回 404「会话找不到」：原样重发，不算失败、不扣费；不发会话头的服务（本机号池）只握手一次。
- `skill/SKILL.md` 拉评论的参数、计费、`allStarsDone` 写法同步；`voc.config.example.json`、DEPLOY 里 `weekly.pages` 的说明同步。
- 测试：桩换成 12-17 真返回的字段；加「没抓全就重查」「三种日期」「增量小页、上限不变」和一条对本机假服务器的联网路径测试，共 37 条。
  SellerSprite changed `asin_review_list` in early December: the old `sort` / `limit` / `offset` arguments are rejected, so weekly runs stopped getting reviews. `ss_pull.py` now pages with `page` / `size` sorted by date, uses 20-row pages for incremental pulls (billing is now 1 unit per 20 rows), re-checks while `allStarsDone` is false, accepts three date formats and both verified-purchase field names, and resends on session-not-found 404s.

## v2.0.4 · 2026-11-30

- **投影改写：长评论不再「三次都不合规」**（`skill/project.py` 的 `paraphrase()`）。一两百词的长评论，模型每次总有几个变体和原话连续 8 词重合被拒；原来每次重试都从头生成，三次都凑不齐 k 个。现在合格的变体跨重试累计，只补差的；重试时追加一句提示，要求不照搬原话。防泄露规则没变（不许含敏感词、不许与原话连续 8 词重合）。
  Projection paraphrasing no longer fails on long reviews: accepted variants now accumulate across retries instead of starting over, and retries add a hint not to copy the original. Leak rules are unchanged.

## v2.0.3 · 2026-11-29

- **卖家精灵换 MCP v2**（v1 `https://mcp.sellersprite.com/mcp` 2026-12-08 下线；v2 `https://mcp.sellersprite.com/v2/mcp`，同一把 key）。v2 的工具名、入参、出参都变了：
  - `workbench/ss_pull.py`：先 `initialize` 拿会话再 `tools/call`，按 SSE 解返回；详情 `asin_detail`（`asins` + `includeFields`），评论 `asin_review_list`（`sort=DATE_DESC`、`offset` 翻页、一页 `--limit` 条，默认 100 = 上限，原来一页 20 条）；评论日期 `yyyy-MM-dd` 换成北京时间 0 点的毫秒（= v1 存的 `t`，去重照旧对得上），`verified` 取 `purchased`，不留 `author`；扣费按返回体 `billing.chargedUnits` 记（`--json` 多了 `units`，data.json 的 `pulled.units` 累加），报错和空结果不扣；带出评论采集状态 `collectionStatus`（还没采 / 正在采会提示）；没有星级或日期的评论不并入（`skipped` 记条数）；参数错误不再重试；配置里还是 v1 地址时自动改连 v2 并提示改配置；读配置的正则认行尾注释（照 `agent/mcp.example.yaml` 原样抄的配置以前读不到 key）。
  - `skill/SKILL.md`：拉数据一步改成 v2 工具名和参数（`asin_detail` / `asin_review_list`，用户要更全的评论才用 `asin_review_list_extended`），写明 Claude Code 和 Hermes 里工具名的前缀、`collectionStatus` 怎么处理、调用后报 `billing.chargedUnits`。
  - `agent/mcp.example.yaml` 换 v2 地址；`DEPLOY.md` 第 5 步的检查改认 `asin_review_list`；`scripts/doctor.sh` 发现还是 v1 地址时报 ⚠️；周跑「一页 20 条」的说明改成「一页 100 条」。
  - `tests/test_ss_pull.py` 换成 v2 返回的桩（SSE 外形、billing、报错、空结果 / 采集状态、缺星级），9 条。
  SellerSprite MCP moves to v2 (v1 shuts down on 2026-12-08; same key). `ss_pull.py` now does the v2 session handshake, parses SSE, calls `asin_detail` / `asin_review_list` (offset paging, 100 per page), turns `yyyy-MM-dd` review dates into the same Beijing-midnight timestamps v1 stored so dedupe still matches, counts cost from `billing.chargedUnits`, reports the review collection status, skips rows without a star or date and no longer retries parameter errors. SKILL.md, the MCP config sample, DEPLOY step 5 and doctor are updated; the ss_pull tests use v2-shaped stubs.

## v2.0.2 · 2026-11-11

- `skill/project.py`：重投时原样带上别名 data.json 里的 `offsite` / `alexa` 块。此前每次投影都会把站外 VOC 的分析结果冲掉，工作台「站外 VOC」页变空。
  Fix: re-projection now keeps the `offsite` / `alexa` blocks of the alias data.json; they used to be dropped on every run, emptying the off-site page.
- `workbench/serve.py`：「我的产品」列表 = `products.json` 展示行（名称、图片）+ 数据目录里算出来的数字；展示行的 ASIN 有 data.json 就用真实数字并去掉 `demo` 标记，没有数据的示例行只在 `workbench.demo=true` 时显示。
  The product list now merges display rows from `products.json` (name, photo) with live numbers from the data directory; rows without data are shown only when `workbench.demo` is true.
- 产品详情「改动与效果」：数据目录里有 `<ASIN>/changes.json`（周数值、改动线、特殊周、结果列表）时画周视图——周曲线、每次改动一条按判断着色的竖线、断货 / 大促灰带；没有就仍按行动卡画月度曲线。`detail.py` 带出 `changes`，`weekly.py` 留痕时一并提交。
  The "changes and effects" tab draws a weekly view (line, one coloured marker per change, grey bands for stock-outs / promotions) when `<ASIN>/changes.json` exists, and falls back to the monthly action-card curve otherwise.

## v2.0.1 · 2026-11-10

- CI 修正：runner 钉 `ubuntu-24.04`（`ubuntu-latest` 已是 26.04，setup-python 上没有 Python 3.9 的包）；测试里的临时 git 仓配好 `user.name` / `user.email`（`weekly.py` 第 7 步自己跑 `git commit`，没身份的机器会报 empty ident）。v2.0.0 的 CI 因此是红的，功能不变。
  CI fix: pin the runner to `ubuntu-24.04` (no Python 3.9 build for 26.04) and give the throwaway git repo in the tests an identity so `weekly.py`'s own commit works on a bare machine. v2.0.0's CI run failed for these two reasons only; nothing else changed.
- `weekly.py` 自动 commit 失败时的提示改成说人话（多半是 git 没配身份，或 commit-msg hook 不认落款）。
  Friendlier error when the auto-commit fails (usually a missing git identity or a commit-msg hook).

## v2.0.0 · 2026-11-10

产品化第 5 步收口：测试、CI、飞书模板、文档。从这版起换一个不是作者的卖家，照 DEPLOY 装上就能用、每周自己转、三个月不靠人救场（`DEPLOY.md` 第 10 步的验收 = doctor 无 ❌ + 测试 OK + 演练退出码 0）。
Step 5 of productisation: tests, CI, a Feishu Base template and a documentation pass. From this version a seller other than the author can install from DEPLOY.md, run weekly on their own and verify it with doctor + tests + a dry run.

- **离线测试** `tests/`（只用标准库 `unittest`，`python3 -m unittest discover -s tests`，几秒；不调卖家精灵、不调模型、不写飞书、不动你的 git 仓）：
  `dashboard.py` 运行日锚定（`--as-of` / `VOC_AS_OF`、12 周、快照、`monthly` / `cumulative` / `fresh`、投影倍数折算、安静周如实为 0）；`timeline.py` 8 类事件 + 11 张功能卡、空目录不报错；`weekly.py` 八步演练 + 第 7 步留痕（周报、时间线、临时 git 仓里只 add 本次改动路径的自动 commit、落款 `VOC_COMMIT_SIGN`、`--no-commit` / `weekly.commit=false` / 非 git 仓跳过、runs.jsonl 和草稿不进提交）；`workbench/ss_pull.py --merge --new-only` 去重（首次并入、短页「拉完」、整页已有评论即停、旧压缩行按实词重合认同一条并换真原话且 tags / id 不动、新评论排最前、`--no-detail`、缺页记 errors、演示数据不并，`VOC_SS_STUB` 离线桩）；`project.py --check`（条数 = 真实 × k、分布一致、确定性、敏感词 / 原话 8 词重合 / 变体雷同被拦、缺缓存 `--dry-run` 不写文件）；飞书模板与 `voc.config.json` 词表一致。
  Offline tests (standard library only) for the run-date-anchored dashboard, the timeline and feature cards, the weekly runner's keep step (auto-commit of touched paths only in a throwaway git repo), the incremental review pull's dedup logic (with a `VOC_SS_STUB` fixture), the projection invariants, and the Feishu template.
- **CI** `.github/workflows/ci.yml`：Python 3.9 / 3.12 跑单元测试、`skill/weekly.py --dry-run --no-commit`、`scripts/check_public.py`（脱敏扫描：真实飞书链接 / ID、本机绝对路径、内网 IP、密钥样子的串；`skill/voccfg.py` 与 `workbench/voccfg.py` 一致；样例口径里飞书 ID 全空、投影关着；不跟踪 `_real/`、`*.raw.json`、`runs.jsonl`；CHANGELOG 顶部版本 = tag；飞书模板与词表一致；tests / CI 文件在）。
  GitHub Actions on Python 3.9 / 3.12: the test suite, a weekly dry run and `scripts/check_public.py` (redaction scan, config example hygiene, changelog-vs-tag, template consistency).
- **飞书多维表格模板** `agent/feishu/VOC工作台.base`：三张表（VOC 事件明细 / 行动项跟踪 / 站外 VOC · Reddit）的全部字段、类型、描述、视图列顺序，选项按 `voc.config.json`（阶段 = 旅程 6 段，问题分类 = 全部一级标签，该谁改 / 归属部门 = owners，状态 / AI判断 = actions，Reddit 的抱怨 / 好评 = 负 / 正标签，人群 / 替代方案 = 站外配置）；不带记录，不带原库的 token / 租户 / 表 ID。一条命令建库：`lark-cli drive +import --file agent/feishu/VOC工作台.base --type bitable --name VOC工作台`，再把返回的 token 和 `base +table-list` 的三个 id 填进 `voc.config.json`。新 `workbench/base_template.py`：`export`（从你的表只导结构）/ `build <快照.base>` / `check` / `print`；`schema.json` 改由它生成（人读版）。
  A `.base` snapshot of the three Feishu tables (fields, types, descriptions, views; select options rewritten from `voc.config.json`; no records, no source identifiers) that `lark-cli drive +import` turns into a ready Base in one command; `workbench/base_template.py` exports, rebuilds, checks and prints it, and now generates `schema.json`.
- **文档收口**：README 给人、DEPLOY 给 AI、SKILL.md 给 Agent，三份和代码对齐——`workbench/voc up` 常驻（DEPLOY 第 7 步）、设置 → 资产库（时间线 + 功能卡）、每周运转第 7 步留痕与自动 commit、看板 `--as-of` / `VOC_AS_OF`、数据目录统一写 `voc-reports/`（DEPLOY 以前混写 `现场分析/`）、第 9 步改成 .base 模板建库、第 10 步验收加测试与演练；SKILL.md 新增 五·七 项目时间线、七 改了脚本之后；`scripts/doctor.sh` 多一项离线测试。
  README (for people), DEPLOY (for the AI assistant) and SKILL.md (for the agent) now match the code: `workbench/voc up`, the Assets tab, the keep step, `--as-of`, a single `voc-reports/` data directory, template-based Feishu setup and a test-backed acceptance step.
- 小修：`timeline.py` 没有自家数据时打标卡不再标 warn；`project.py` 注释里的款式示例改成编的写法。
  Minor: the tagging card is plain (not warn) without own-product data; a comment in `project.py` uses made-up variant names.

## v1.10.0 · 2026-11-10

- **看板按运行日锚定**（`workbench/dashboard.py`）：「最新一周」= 运行日之前最后一个完整周（`--as-of YYYY-MM-DD` / `VOC_AS_OF` 可改），退货等事件按周归入；新增 `monthly`（近 12 个月评论 / 差评占比 / 退货 / 换货 / 买家消息）、`cumulative`（累计）、`fresh`（评论和退货最新到哪天、最近有评论的周）。此前锚在最后一条评论日，评论少的产品看板会停在几周前，像没在运转。首页副标题、看板新增「近 12 个月」「累计」两块、脚注都按它写。
  The dashboard is now anchored on the run date: "latest week" is the last complete week before today (override with `--as-of` / `VOC_AS_OF`), events are bucketed by week, and the output gains `monthly`, `cumulative` and `fresh` (last review / last return dates). Previously it anchored on the newest review, so low-volume products looked stale. The home page, a new 12-month + cumulative row and the footnote use it.
- **项目时间线 + 功能价值卡**（新 `skill/timeline.py` → `voc-reports/timeline.json`，`serve.py` 注入 `timeline`，`/api/timeline`）：把每次运转、每次 commit、每份文档、每个 ASIN 的数据区间、每张行动卡的计划 / 上线 / 验证 / 读回、每条群播报、金标评测、Hermes 定时的下次触发串成一条线；并算 11 张功能卡（拉评论 / 打标 / 投影 / 报告看板 / 退货 / 行动闭环 / 入飞书 / 群播报 / 站外 / 自动运转 / 资产沉淀）：做什么、累计做到多少、最近一次、状态。工作台设置页「经验库」改名「资产库」承载。
  New `skill/timeline.py` builds a project timeline (runs, commits, documents, data coverage, action-card milestones, broadcasts, evals, next scheduled run) plus eleven feature cards (what each feature does, cumulative counts, last activity, status), shown on the renamed Settings → Assets tab.
- **每周运转第 7 步「留痕」**（`skill/weekly.py`）：重算时间线、写 `voc-reports/_history/周报-<日期>.md`、只 `git add` 本次改动的 data.json / 报告 / 看板 / 行动卡 / 时间线 / 周报并自动 commit（`voc.config.json` `weekly.commit` 默认开、`weekly.commit_sign` 落款；`--no-commit` 跳过；不在 git 仓里自动跳过）。群草稿在最新周没声音时改报月度和评论最新日。
  `weekly.py` gained a final "keep" step: rebuild the timeline, write a weekly report under `_history/`, and auto-commit only the files this run touched (`weekly.commit`, `weekly.commit_sign`; `--no-commit` to skip; skipped outside a git repo). The group draft reports monthly numbers when the latest week is empty.
- **`workbench/voc`**：`voc up` 把工作台装成 macOS launchd 常驻（开机自起、挂了自动拉起），`status` 一屏看工作台 / Hermes 网关 / 定时任务，`restart / down / log / weekly / timeline`。launchd 直接起 python 读不了 `~/Desktop`，所以 plist 用 `osascript` 包一层。
  `workbench/voc`: `voc up` installs the workbench as a macOS launchd agent (auto-start, auto-restart), `status` shows workbench / Hermes gateway / cron in one screen, plus `restart / down / log / weekly / timeline`.

## v1.9.2 · 2026-11-07

- 修 `skill/events_to_feishu.py`：读「表里已有」时按 2000 行一页用数字 offset 翻完整张表。此前只读第一页，表超过 2000 行后按事件 ID 去重失效，会把已有行重复写一遍。
  Fix: the Feishu writer now pages through the whole events table; it previously read only the first 2000 rows, so dedup silently broke once the table grew past that and existing rows were written again.

## v1.9.1 · 2026-11-07

- `skill/project.py`：同（类型、日期、备注前 80 字）的事件键带序号，事件 ID = 键 + 序号的哈希，不再撞号；少于 3 个词的备注原样直传；备注改写并行、每 20 条落缓存。`skill/import_events.py` 码表加 `POOR_FIT`。
  `project.py`: events sharing type, date and note prefix get numbered keys so ids never collide; trivial notes pass through; note rewriting runs in parallel with incremental caching. `import_events.py` maps `POOR_FIT`.

## v1.9.0 · 2026-11-07

- 新增 **脱敏投影 `skill/project.py`**（配 `skill/llm.py` 共用模型通道）：把真实自家数据投成可对外演示的数据——原话由模型改写（意思、星级、标签、款式不变）、每条按固定倍数 k 扩成多条变体、日期整体平移、产品换别名；改写结果缓存，每周只改写新评论；`--check` 核对星级 / 标签 / 款式 / 送测分布与真实一致、每周条数 = 真实 × k、无敏感词、变体与真原话无连续 8 词重合。`weekly.py` 多一步「投影」；`voc.config.json` 加 `own.projection`（默认关）；别名 data.json 带 `projection.realByWeek`，看板 `kpi.voices.realNow` 给真实样本量，群草稿真实不足 5 条会提示别下结论。示例自家从此是真实产品的投影，口径「真实产品数据，经脱敏与等比扩增至类目中位规模」。DEPLOY 第 8.6 步、README「数据口径」说明。
  New `skill/project.py` (with the shared model client `skill/llm.py`) projects a seller's real own-product data into a demo-safe dataset: review texts are paraphrased by the model (meaning, star, tags and variant unchanged), every row is expanded into k variants, dates are shifted and the product gets an alias; paraphrases are cached so weekly runs only rewrite new reviews. `--check` verifies that star / tag / variant / Vine distributions match the real data, weekly counts equal real × k, and no banned term or 8-word run from the real text leaks. `weekly.py` gained a projection step, `voc.config.json` an `own.projection` section (off by default), the alias data.json carries `projection.realByWeek`, the dashboard `kpi.voices.realNow`, and the weekly draft warns when the real sample is under 5. The bundled own product is now such a projection of a real listing.
- 投影也覆盖退货 / 换货 / 买家消息：真实 events（`import_events.py … --out voc-reports/_real/<真实ASIN>/data.json` 导入，`tag.py --events` 读过备注）按同一个 k 扩增，原因码 / 真实原因 / 款式继承，备注由模型改写（并行、每 20 条落缓存）；款式归一同时认卖家精灵写法和后台 MSKU 写法（颜色 → 中文、片数、落地垫、夜光）；`--check` 对事件也核对类型 / 原因码 / 真实原因 / 款式分布与条数。`import_events.py` 码表加 `POOR_FIT`。
  Events (returns / exchanges / buyer messages) are projected too with the same k, notes paraphrased in parallel with incremental caching; the variant normalizer understands both SellerSprite and back-office MSKU spellings; `--check` covers event distributions and counts; `import_events.py` maps `POOR_FIT`.
- 产品详情页顶部显示 `product.note`（数据口径）；`detail.py` 把 `note` / `projection` 带给工作台。
  The product page shows `product.note` (data provenance); `detail.py` passes `note` / `projection` to the workbench.

## v1.8.1 · 2026-11-07

- **增量拉评论去重修正**（`workbench/ss_pull.py --merge --new-only`）。首次真跑暴露两处漏洞：① 早期手工整理的 data.json 里原话被压缩 / 截断过，精确文本键对不上，旧评论被当新评论重复并入；② 个别旧行时间戳和卖家精灵原始值差 1 小时跨了天。现在去重键 = 星级 + 原话前 160 字，日期按 26 小时容差比；没有 `title` 字段的旧行再按「同星级 + 日期容差 + 旧文本实词 ≥ 50% 出现在原话里」认作同一条，并顺手把原话换成真原文、补 `title`（zh / tags / id 不动），`pulled.lastPull.upgraded` 记条数。
  Dedup fix for the incremental pull: review texts in hand-built data.json files were condensed or truncated and some timestamps were off by an hour across midnight, so known reviews were re-added as new. The key is now star + first 160 chars with a 26-hour date tolerance, and legacy rows (no `title`) are matched by star, date tolerance and ≥ 50 % content-word overlap, then upgraded to the verbatim text (`pulled.lastPull.upgraded` counts them).
- `skill/events_to_feishu.py` 回填事件 ID 前检查该 ID 是否已被同一 data.json 里别的评论占用，撞号记 `dupInData` 并报出来、不写。
  The Feishu writer no longer back-fills an event id already used by another review in the same data.json; collisions are reported as `dupInData`.

## v1.8.0 · 2026-11-07

- 新增 **每周运转 `skill/weekly.py`**：一条命令串起 增量拉评论（`workbench/ss_pull.py --merge --new-only`：按日期倒序只拉到已有评论为止，直接并进 data.json，新评论排最前、详情顺手刷新）→ `tag.py` 只给新评论打标 → analyze / render / dashboard → `actions.py pull / readback / check` → 入飞书 → 群消息草稿。每一步失败不拦后面，结果一行写进 `voc-reports/runs.jsonl`（工作台设置页「运行记录」），完整日志在 `voc-reports/_runs/`；`--dry-run` 不调任何接口。口径在 `voc.config.json` 新增的 `weekly` 段；DEPLOY 第 9.5 步给出挂 Hermes cron 的做法（纯脚本模式）。
  New weekly runner `skill/weekly.py`: incremental review pull (`workbench/ss_pull.py --merge --new-only` stops at the first page of already-known reviews and merges straight into data.json), tagging of new reviews only, analyze / render / dashboard, action-card pull / readback / check, Feishu sync and a group-message draft. Steps are isolated, every run appends one line to `voc-reports/runs.jsonl` (shown on the workbench settings page), `--dry-run` touches no API; settings live in the new `weekly` section of `voc.config.json`, and DEPLOY step 9.5 shows how to schedule it with Hermes cron.
- 新增 **评论入飞书 `skill/events_to_feishu.py`**：自家 + 竞品已打标的评论和导入过的退货 / 换货 / 买家消息，一条一行写进「VOC 事件明细」；事件 ID `R-<ASIN>-NNN` / `E-<ASIN>-<id>`，按事件 ID 和「子ASIN + 原话」去重并把表里已有行的 ID 回填进 data.json；问题分类 / 阶段 / 该谁改 用到的新选项先补进字段再写（飞书不会自动建选项）。
  New `skill/events_to_feishu.py` writes tagged reviews and imported returns / exchanges / buyer messages into the Feishu events table one row each, deduplicated by event id and by child ASIN + verbatim text (back-filling ids into data.json), and adds missing select options to the fields before writing.
- 工作台设置页新增 **本周群消息草稿**：`weekly.py` 起草，人改好点「发到群」才发（离线版只显示）。`serve.py` 的 `/api/status` 多了 `draft` / `draftAt`。
  The settings page now shows the weekly group-message draft with a send button that only acts on a click; `/api/status` gained `draft` / `draftAt`.
- `data.schema.json`：评论的 `id`（飞书事件 ID）和 `tagger` 字段说明；`pulled.lastPull` 记录每次增量拉了几页、新增几条、为什么停。
  Schema notes for review `id` / `tagger` and `pulled.lastPull`.


## v1.7.0 · 2026-11-07

- 工作台 **产品详情页和设置页不再写死任何数字**：新增 `skill/detail.py` 从 data.json（calc / journey）、竞品、行动卡算出概况、用户在说什么、退货与换货、用户旅程、和竞品比；`serve.py` 注入 `details` / `status`，并提供 `/api/detail?asin=`、`/api/status`。哪一块没数据就显示「还没有 … ：去哪接」，竞品也能进详情页。
  The workbench product and settings pages no longer embed any numbers: new `skill/detail.py` computes overview, voice themes, returns, journey and competitor comparison from data.json (calc / journey), competitors and action cards; `serve.py` injects `details` / `status` and serves `/api/detail?asin=` and `/api/status`. Every block without data shows an empty state that says how to get it; competitor products open the detail page too.
- 新增 **演示数据开关** `workbench.demo`（`voc.config.json`，或 `VOC_DEMO=0/1`）：关掉后 `workbench/products.json` 的演示行不再注入，列表只剩真实分析过的 ASIN。
  New demo switch `workbench.demo` (or `VOC_DEMO=0/1`): off hides the demo rows in `workbench/products.json`, leaving only analyzed ASINs.
- 新增 **退货 / 换货 / 买家消息导入** `skill/import_events.py`（FBA 退货报告、赛狐 / 领星导出、买家消息表；原因码翻中文、按类型 + 日期 + 款式 + 订单号去重、订单号不存）和 `tag.py --events`（把备注读成一个一级标签写进 `real`，买家消息记提问主题）。`dashboard.py` / `detail.py` 的退货块按 `real` 算。
  New `import_events.py` for returns / exchanges / buyer messages from exported spreadsheets (FBA return report, Sellfox / Lingxing exports, message exports; reason codes translated, deduplicated, order ids never stored) and `tag.py --events`, which reads each note into one first-level tag (`real`; buyer messages get the question topic). Dashboard and detail use `real` for the returns blocks.
- 产品列表：真实产品显示本周新评论、近 30 天退货 / 换货件数、按款式展开（评论占比、差评占比、退货、换货、最大问题）。缺失的数据文件接口返回空 JSON，不再在控制台报 404。
  Product lists show weekly new reviews, 30-day returns / exchanges and a per-variant breakdown for real products; missing data files return empty JSON instead of 404.


## v1.6.0 · 2026-11-07

- 新增 **打标脚本 `skill/tag.py`**：分批把评论交给模型（OpenAI / Anthropic 兼容口，或本机 Hermes 网关），只收 `voc.config.json` 词表里的一级词（别名自动换、词表外说法只汇总不写入），逐条校验、坏的重打、覆盖率低于验收线自动补跑，默认只处理还没打过标的评论（增量）。打标不再在对话里手写。
  New tagging script `skill/tag.py`: batched model calls (OpenAI- or Anthropic-compatible endpoints, or the local Hermes gateway), vocabulary-only tags with alias folding, per-item validation and retries, an automatic extra pass when coverage falls below the acceptance line, and incremental runs by default. Tagging is no longer done by hand in chat.
- 新增 **金标评测**：`skill/examples/golden.json`（50 条，按星级分层）+ `tag.py eval`，报 Jaccard、完全一致率、好坏方向一致率，验收线在 `acceptance.eval_jaccard` / `eval_polarity_pct`；`tag.py golden-build` 从自己复核过的数据建金标集。
  Golden-set evaluation: `skill/examples/golden.json` (50 reviews, stratified by star) plus `tag.py eval`, reporting Jaccard, exact-match and polarity agreement against configurable lines; `tag.py golden-build` builds a golden set from your own reviewed data.
- 词表新增兜底标签「总体满意」「总体不满」，只给没说具体内容的泛泛评论；`voccfg.canonicalize` 现在会按词表给用到的标签补阶段。
  Two fallback tags for reviews with no specific content; `voccfg.canonicalize` now fills journey stages for every used tag from the vocabulary.


## v1.5.0 · 2026-11-05

- 新增 **唯一口径文件 `voc.config.json`**（样例 `skill/voc.config.example.json`，加载器 `voccfg.py`）：一级标签词表 + 别名合并表、旅程 6 段（为什么买 → 选购比较 → 收货安装 → 日常使用 → 用了很久 → 再买或拆掉）、该谁改、阈值、自家 / 竞品 ASIN、飞书表和群。`analyze.py`、`dashboard.py`、站外脚本、`serve.py` 全部读它；站内、竞品、站外 Reddit 用同一套标签。
  New single source of truth `voc.config.json` (example in `skill/voc.config.example.json`, loader `voccfg.py`): first-level tags with alias merging, the six journey stages, owners, thresholds, own/competitor ASINs, Feishu table IDs. Every script and the workbench read it; on-site, competitor and Reddit tagging share one vocabulary.
- 站外 VOC 的词表、环节、需求组、飞书 ID 从 `offsite/config.json` 移到 `voc.config.json`；`offsite/config.json` 只留搜什么、去哪搜、人群 / 替代方案和每段的机会建议。情绪分改成和站内同一个公式。
  Off-site taxonomy, stages, needs and Feishu IDs moved from `offsite/config.json` into `voc.config.json`; the per-product file keeps only queries, subreddits, persona/alt words and per-stage opportunities. The emotion score now uses the same formula as on-site.
- 工作台页面不再内嵌任何数据：`serve.py` 启动时注入配置、产品列表（`products.json`）、看板、站外、Alexa；新增 `build_export.py` 生成同源离线版。页面 678KB → 328KB。
  The workbench page embeds no data any more: `serve.py` injects config, products, dashboard, off-site and Alexa at load; `build_export.py` writes an offline copy from the same sources.
- 新增 **优先级分**（`calc.priority` = 提到占比 × 低星占比）和 **按月看**（`calc.monthly`），报告「先改哪几件」多两列、多一块「按月看」。
  New priority score (share of reviews × low-star rate) and a monthly slice of every problem; the report shows both.
- 新增 **零付费入口** `skill/import_reviews.py`（评论 CSV → data.json 骨架）和 `skill/data.schema.json`；`analyze.py` 先校验结构再算。
  New zero-cost entry: `import_reviews.py` turns a review CSV into a data.json skeleton; `analyze.py` validates the structure first.
- 新增 **行动闭环** `skill/actions.py`（接飞书「行动项跟踪」表）：镜像、到期读回（评论占比类指标自动算实际值和判断，只写两个 AI 字段）、巡检四种卡住、动作—结果曲线；工作台「行动」页改读真实卡片。
  New action loop `actions.py` for the Feishu action table: mirror, due-date read-back (computes actual value and verdict for review-share metrics, writes only the two AI fields), stuck-card checks, action-vs-result curve; the workbench actions page now reads real cards.
- 体检新增打标覆盖率（验收线 `acceptance.tag_coverage_pct`）、词表外标签、该谁改校验。
  Data check now reports tag coverage against the acceptance line, out-of-vocabulary tags and unknown owners.

## v1.4.0 · 2026-10-28

- 新增 **一键部署**：`DEPLOY.md` 是给 AI 编程助手照着做的部署指南（先问清、每步验收、密钥只进本机）；`AGENTS.md`（`CLAUDE.md` 指向它）告诉 AI 收到「部署」时按它做；`scripts/doctor.sh` 逐项自检。
  One-step deployment: `DEPLOY.md` is a step-by-step guide for AI coding assistants (ask first, verify every step, keys stay local); `AGENTS.md` (with `CLAUDE.md` pointing to it) routes "deploy" requests there; `scripts/doctor.sh` checks everything.
- 新增 `agent/`：VOC Agent 的 Hermes profile，`hermes profile install ./agent` 一条命令装好；岗位规则 `SOUL.md` 带占位符，附数据源示例和飞书三张表的结构。
  New `agent/`: the VOC Agent as a Hermes profile distribution, installable with `hermes profile install ./agent`; a placeholder `SOUL.md`, a data-source example and the Feishu table schema.
- 工作台接你自己的数据：分析过的 ASIN 自动进产品列表；设 `VOC_OWN_ASIN` 并跑 `dashboard.py` 后首页换成自家产品的看板；评论少的产品也不会报错。
  The workbench now loads your own data: analyzed ASINs join the product list automatically, and with `VOC_OWN_ASIN` plus `dashboard.py` the home dashboard switches to your product; sparse products no longer break it.

## v1.3.0 · 2026-10-28

- 开源 **VOC 工作台**（`workbench/`）：首页数据看板（按周切换的时间轴、分析结论、瀑布图、哑铃图等）、我的产品、产品详情、站外 VOC（Reddit 情绪曲线、需求四象限）、Agent 岗位卡，自带楼梯踏板案例数据。
  Open-sourced the **VOC Workbench** (`workbench/`): a home dashboard with a weekly time axis, findings, waterfall and dumbbell charts; products; product detail; off-site VOC (Reddit emotion curve, need quadrant); and the agent's role card, with a stair-tread case built in.
- `serve.py` 把工作台接到本机 Hermes：问 Agent 流式回答；「+ 添加产品」交给 VOC Agent 现场跑完分析，出报告后列表自动填回真实数字；发飞书群必须人点按钮。
  `serve.py` connects the workbench to a local Hermes: streamed answers, "+ Add product" runs a real analysis and fills the list back in when the report is ready, and group posts need a human click.
- `ss_pull.py`：卖家精灵 MCP 没加载上或报错时的直连兜底，自带重试。
  `ss_pull.py`: a direct Seller Sprite fallback with retries for when the MCP is missing or failing.

## v1.2.0 · 2026-10-28

- 新增「站外 VOC · Reddit」一步（`offsite/`）：`collect_reddit.py` 用 reddit-readonly 采集（设了 `SORFTIME_KEY` 全站搜索先走 Sorftime），`TAGGING.md` 规定 AI 怎么打标，`analyze_offsite.py` 算全部数字，`to_feishu.py` 可选写飞书。品类相关的词表、环节、需求清单都放在每个产品的 `config.json`，附楼梯踏板样例。
  Added an off-site VOC step for Reddit (`offsite/`): collect via reddit-readonly (Sorftime leads all-Reddit search when `SORFTIME_KEY` is set), tag per `TAGGING.md`, compute everything in `analyze_offsite.py`, optionally write to Feishu. Category-specific vocabulary, stages and needs live in a per-product `config.json`; a stair-tread example is included.
- 站外分析补上 **⑥ 用户旅程地图（情绪曲线）** 和 **⑦ 需求四象限（需求地图）**，都和站内评论同口径对照；另有站内外同一问题的占比对照、「只有站外在说」的问题。
  The off-site analysis adds the journey emotion curve and the need quadrant, both compared with on-site reviews on the same formula, plus an on/off-site share comparison and problems raised only off-site.
- 报告新增「站外 VOC · Reddit」一块；追问可以问「站外在说什么」。
  New report section "Off-site VOC · Reddit"; follow-ups can ask what is being said off-site.

## v1.1.1 · 2026-10-27

- 用户旅程图补上旅程线：把每一段的满意度连成一条线，体验在哪一段掉下去一眼能看出来。
  The journey chart now draws the journey line, connecting each stage's satisfaction score so drops stand out.

## v1.1.0 · 2026-10-27

- 新增「Alexa 问答」一步：用 apinsight 向亚马逊 Alexa（原 Rufus）提 24 道核心题，`alexa_import.py` 读进 data.json，AI 写中文意思、标签和与评论的对照。
  Added an optional Alexa Q&A step: ask Amazon's Alexa (formerly Rufus) 24 core questions via apinsight, import with `alexa_import.py`, and have the AI summarize, tag, and compare each answer against the reviews.
- `analyze.py` 新增 Alexa 对照：评论里的问题 Alexa 提没提、它多说了什么；不计入任何条数。
  `analyze.py` adds an Alexa cross-check: which review problems Alexa mentions and what it adds. It never enters any count.
- 报告新增「Alexa 怎么跟买家说」一块；样例 B0FMJCMKY1 附 24 条真实问答。
  New report section "What Alexa tells shoppers"; the B0FMJCMKY1 example now includes 24 real answers.
- 报告模板补上 UTF-8 声明，本地直接打开不再乱码。
  The report template now declares UTF-8, so it opens correctly from disk.

## v1.0.0 · 2026-10-20

- 首次发布：给一个 ASIN，拉评论、打标签、出一页 VOC 报告，并支持追问。
  First release: pull reviews for an ASIN, tag them, produce a one-page VOC report, and answer follow-up questions.
- `analyze.py` 负责全部算数：体检、帕累托（二八）、款式下钻、用户旅程满意度、竞品对比。
  `analyze.py` computes everything: data check, Pareto, variant drill-down, journey satisfaction, competitor comparison.
- 报告模板支持深浅色；附完整样例 B0FMJCMKY1。
  Report template with light and dark themes; full example B0FMJCMKY1 included.
