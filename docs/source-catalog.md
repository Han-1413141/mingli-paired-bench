# 多来源原题目录

从 **7 个来源、10 批资料** 中登记了 149 个命例记录和 716 道原题。可自动评分的有 690 道单选题、5 道双字段题。其余 21 题中，18 题为开放题，1 道多选题缺少评分规则，2 道单选题的选项或答案有歧义。

按[逐题审查表](../data/protocols/contest-review.csv)筛选后，现行试卷使用 **289 道题**。其中 206 题取自香港赛事，可分别生成八字卷与紫微卷。另 83 题沿用其他赛事的原始盘面。同一题更换盘面或选项顺序仍计一道原题。

[逐题取舍](contest-review.md) · [公开答卷与来源](../data/README.md) · [本地重建](#本地复算) · [生成原盘卷](china-time.md#其他赛事原盘卷)

| 来源与答案依据 | 案例 | 原题 | 可评分单选 | 可评分双字段题 | 开放题 | 无自动指标 | 排除 | 计分口径 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 香港全球算命师大赛（BaziQA 转写） | 117 | 555 | 555 | 0 | 0 | 0 | 0 | 原始答对数每题 1 分。各届另有去最高、最低等规则，逐年保留原赛分母 |
| 紫微斗数学堂案例擂台（书面答案） | 7 | 41 | 40 | 0 | 0 | 0 | 1 | 七期原卷各 100 分，每题 10 或 20 分。2025 年第一期可评分题的满分为 90，其余六期各 100 |
| 紫微斗数学堂 2022 年第一、二期（主办方讲解录像） | 2 | 12 | 12 | 0 | 0 | 0 | 0 | 每期按 6 道题统计答对数。第二期原赛满分 85 分，两人获满分，未公布逐题权重或这两人的逐题答卷 |
| 術數縱橫 2009 年第一期 | 1 | 10 | 10 | 0 | 0 | 0 | 0 | 主办方公布两人并列 8/10。其中一份答卷第 2 题字母与选项文字冲突，逐题复算分别为 7/10、8/10 |
| 術數縱橫 2009 年第三期八字擂台 | 1 | 20 | 19 | 0 | 1 | 0 | 0 | 单选按严格字母一致，分母为 19。主持人批改全卷时以 20 题计数 |
| 術數縱橫 2009 年第四期 | 1 | 12 | 5 | 0 | 5 | 1 | 1 | 主持人叙述可与 5 道原题的选项对应。优胜者在这 5 题答对 3 题，主持人对整卷记 7/12 |
| 乾网 2015 年第一期八字命理联赛 | 1 | 11 | 9 | 0 | 2 | 0 | 0 | 9 道单选各 8 分，两道分析题各 14 分。单选满分 72，原卷满分 100 |
| 乾易 2005 年八字擂台 | 1 | 10 | 0 | 0 | 10 | 0 | 0 | 公布选手答卷和赛后反馈，未公布逐题分值，供定性阅读 |
| 煮茶论命 2002 年第一期八字擂台 | 5 | 5 | 0 | 5 | 0 | 0 | 0 | 每题填亲属和干支年，严格评分分别为 5 分和 15 分。14 人的原赛成绩另列，最高 45/100 |
| 台湾国际紫微学会 2023 年第二届（赛后公布题解） | 13 | 40 | 40 | 0 | 0 | 0 | 0 | 四选项按原图位置判分。159 条表内成绩最高 67.5 分，赛事未公布满分和逐题分值 |
| **合计** | **149** | **716** | **690** | **5** | **18** | **1** | **2** | 各赛分别报告分数 |

716 道原题中，665 道有本地规范化文字，40 道以题图保存，另有 11 道只登记题号、归属和评分信息。香港 555 道选择题中，365 道采用赛事官方答案，190 道采用二手来源答案。旧版按出生资料筛选的严格双盘子集有 511 题。比较历届参赛者成绩时，按[原赛试卷](../data/protocols/tracks.json)或[外部赛事说明](additional-sources.md)选取对应分母。

[机器可读计数](../data/sources/catalog-counts.json)按来源和届次列出原题数、各类准入数、选择题权重和原赛满分。香港 2013 年原赛分母未知，字段保留为 `null`。来源证据可查[香港逐届记录](../data/human/editions.csv)、[紫微学堂七期索引](../data/sources/ziweicn-lock.json)、[紫微学堂两期录像的逐题时间](../data/sources/ziweicn-lectures.json)、[術數縱橫第一、四期原帖](../data/sources/shusquare-series.json)、[煮茶论命原帖与原分](../data/sources/other-contests.json)、[台湾国际紫微学会赛后原图索引](../data/sources/iszn-evidence.json)和[独立赛事原帖索引](../data/sources/external-audit.json)。

紫微学堂的书面答案和录像口述答案分为两批。录像中第一期对应原题第 2 至 7 题，第二期对应第 1 至 6 题。公开计数在每批的 `batch_version`、`answer_evidence`、`evidence` 字段记录批次版本、答案依据及证据文件。录像卷的原赛逐题分值未知，`keyed_possible_points` 为空，每期 6 道可评分题另记在 `keyed_choice`。第二期公布的成绩分布按原赛分数单列。

台湾国际紫微学会采用赛后公布的题图和盘面。40 道图像题只按作答位置与题键是否一致计算命中数。主办方公布的 67.5 分保留在原赛成绩中；这份榜单没有个人答对题数。

## 本地复算

只查题号、参考答案和成绩，可以直接读[香港 555 道题的参考选项](../data/raw/baziqa/reference_options.jsonl)、[两场论坛赛的逐题选择和答案](../data/raw/domestic-contests/forum-responses.csv)及[模型答卷](../data/raw/model-runs/README.md)。这些材料用于核对成绩，请与受试模型隔离。

只做香港双盘卷时，按[安装与取题](quickstart.md#安装与取题)执行即可。以下步骤用于重建完整目录或生成另外 83 道原盘题。

先用 `mingli_paired.build` 在 `../mingli-local/work` 生成香港赛事的 `items.jsonl`、`cases.jsonl` 和 `keys.jsonl`。在仓库根目录运行 `python -m pip install -e ".[sources]"` 安装其他题源所需的依赖。各来源的说明页分别演示单独重建方法。合并目录时，请把其中的输出路径换成下表所列的[配置路径](../data/sources/catalog-spec.json)，所有相对位置均以 `../mingli-local/work` 为起点。

| 来源与重建说明 | 资料所在目录 | 要准备的内容 |
| --- | --- | --- |
| [紫微斗数学堂书面卷与乾易](additional-sources.md) | `external/built` | 使用 `tools/build_ziweicn.py`，将 `--cache` 指向 `../mingli-local/work/external`。无需用 `--core` 做跨库比对 |
| [学堂两期录像](additional-sources.md#两份使用官方讲解录像的试卷) | `external/lecture-built` | 同一缓存目录下，先按时间戳核对录像并填写转录表，再生成本地题键 |
| [術數縱橫第一、四期](shusquare-series.md) | `external/shusquare-2009-round1`、`external/shusquare-2009-round4` | 两期分目录重建，保留原题号和同盘依赖 |
| [術數縱橫第三期与乾网](external-evidence.md#在本地重建) | `external/shusquare-2009-round3`、`external/qian64-2015-round1` | 各自保留 `bazi-packet.json` 和题目、答案文件 |
| [煮茶论命](other-contests.md#本地重建与计分) | `external/rebuilt-zhucha-2002` | 保留双字段题与分项评分依据 |
| [台湾国际紫微学会](iszn.md#在本地重建与计分) | `external/iszn/bundle` | 用主办方题解图生成 `candidate/` 和 `judge/`，核对图片、选项位置和答案摘要 |

准备好各来源后，生成全库统计和逐题索引。

```shell
python -m mingli_paired.catalog --root ../mingli-local/work --spec data/sources/catalog-spec.json --summary ../mingli-local/source-counts.json --local-index ../mingli-local/joined-index.json
```

`source-counts.json` 列出题量、原赛计分方式和疑似重复的组数，可与[公开统计](../data/sources/catalog-counts.json)逐项对照。`joined-index.json` 保存命例与题号的对应关系，[原盘卷导出命令](china-time.md#其他赛事原盘卷)直接读取它。完整题面、命盘和逐行索引保留在本地，按[来源和使用条件](provenance-and-rights.md)管理。

若需核对各项计数，将环境变量 `MINGLI_CATALOG_ROOT` 指向 `../mingli-local/work`，运行 `python -m unittest discover -s tests -p test_catalog.py`。

## 添加来源与识别同题

对于已规范化的来源，可重复使用 `--source 名称=目录`。例如，下面的命令登记两个新来源，各自都可以从 `Q1` 编号。

```shell
python -m mingli_paired.catalog --source contest-a=../local/a --source contest-b=../local/b --summary ../local/counts.json
```

每个来源需要 `cases.jsonl` 和 `items.jsonl`。前者以 `case_id` 为键，后者的每一行提供 `item_id`、`case_id`。选择题用 `question` 保存题文，用 `options` 保存字母与选项内容的对应关系。可选的 `keys.jsonl` 通过 `item_id` 对应 `answer` 或 `accepted_answers`。没有可用题键的选择题进入 `no_metric`，开放题须标注 `response_format: written` 等开放题类型。已知有歧义、决定排除的题标注 `catalog_status: excluded`。有多字段评分规则的题目使用 `response_fields` 列出作答字段，题键按同名字段保存标准值，来源配置的 `structured_field_weights` 保存逐字段分值。这类题计入 `keyed_structured`，一个案例问两个字段仍算一道题。原题分值记在 `weight` 字段。来源未提供的权重保持未知。

- **不同来源独立编号。** 例如 `contest-a/item/Q1` 和 `contest-b/item/Q1` 表示不同来源的题目。案例另用 `case`。本地编号内的斜杠、百分号会转义。重复命名空间、重复行号、题目找不到案例、答案找不到题号或选项时，程序会报错。
- **同一道题可以有多种作答形式。** 直接使用原题包即可，无需导入排盘和作答包。如果来源已经逐视图展开，每个视图须有唯一的 `item_id`，另用同一个 `original_item_id` 指向原题。编目时核对案例、题文、选项内容和分值。两种视图若都附题键，选项换位后的正确选项内容须相同。
- **跨来源别名需要依据。** 经来源复核确认的同一原题，可以在两处写入相同、全局唯一的 `origin_ref`，或在配置的 `confirmed_aliases` 中列出完整题号。目录只在不同原题的总计中合并该组，保留每个来源的原分母。如果不同来源给予同一题不同准入类别，总计将它列入 `mixed`。
- **疑似重复交给人工核对。** 程序比较规范化题文和不分顺序的选项内容，并在有结构化出生年月日的案例间检查同日记录。跨来源命中只列候选，不自动合并。图像题单独比对题图文件摘要，不参与文字比对。本次逐项比对中，跨批题文及选项一致、题图文件相同、可读结构化生日相同各为 0 组。改写过的题目、只见图像而没有可比较日期的案例，还需查原页和盘面。紫微学堂在不同案例中三次使用过相同措辞，这三道题保留各自的案例归属。

来源配置的 `event_field` 可选用届次、年份或案例。每个 `events` 条目分别声明该届原题数、赛事满分、单位和计分规则。对于未收录全文的原题，可引用独立的 `sidecars` 行文件，或按原卷证据在 `supplement` 中补入题号和准入类别。程序检查各届登记题数与声明是否一致。新增来源后保留自己的分数、题权和原赛分母，不计算跨赛总排行。

容量测试在临时目录生成 4 个合成来源，每个来源 250 道原题，每题两种视图。2000 行输入得到 1000 个不同原题号。合成数据随测试结束清除，未计入上表。
