# 索引与本地重建

`items.jsonl` 的 555 行分别对应 [BaziQA 固定版本](https://github.com/ChenJiangxi/BaziQA/tree/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/data) 的一条比赛题目。公开行用 `source_coordinate`（年份和届内题号）查回原题。部分上游 `question_id` 包含出生日期，所以只在本地重建时写入 `source_item_id`。`source_lock.json` 列出 17 个年度 JSON 文件及其 Git blob。固定提交与 `v2.3.0` 标签所指的提交不同，应按固定提交取文件。

在本项目源码目录安装后运行以下命令。`LOCAL` 和 `UPSTREAM` 均使用仓库外的独立目录。已有 BaziQA 工作树或含 17 个固定文件的归档时可直接运行第二行。

~~~sh
python scripts/fetch_upstream.py --output UPSTREAM
python -m mingli_paired.build --source UPSTREAM --output LOCAL
~~~

本地 `items.jsonl` 含题干和保留原顺序的选项字典，`cases.jsonl` 保留出生资料原文、时间精度、命例上下文及来源注释。`keys.jsonl` 仅供裁判使用，按 `item_id` 查找认可答案集合。17 届的题文沿用该固定版本转写，清洗统一换行和 Unicode NFC，去掉首尾空白，为选项分离字母与正文。官方答案覆盖 365 题，其余 190 题沿用上游标注的转载答案。每题仍只选一项。29 题有 E 选项，1 题有两个认可答案。

## 子集

`subsets.json` 给出各组的完整有序题号。命题人术数和提供给受试者的盘种是两个字段维度。

| 子集 | 题数 | 入选条件 |
| --- | ---: | --- |
| `all555` | 555 | 2010–2026 年完整赛事题卷 |
| `native_bazi`、`native_ziwei` | 290、130 | 命题人术数明确标有八字（含子平、四柱、盲派）或紫微斗数（含标注的流派） |
| `native_qimen`、`native_unspecified` | 11、124 | 命题人标明奇门或未注明术数 |
| `paired_strict` | 511 | 单一命主，有出生日期、时间、性别、地点、时区和 UTC 偏移，同一组出生资料可供两种排盘使用 |
| `paired_strict_exact_clock` | 167 | 在严格双排组中，上游出生记录同时标记 `approximate=false` |
| `native_bazi_paired_strict`、`native_ziwei_paired_strict` | 285、125 | 原命题术数与严格双排范围的交集 |
| `champion100` | 100 | 2011、2012、2015、2016 四届完整卷，保持原先的比较口径 |
| `raw_champion389`、`raw_champion429` | 389、429 | 前者保留原来的 12 届原始分范围。后者加入新核对的 2025 年 40 题 |
| `original_without_known_text_error`、`paired_strict_without_known_text_error` | 553、509 | 全卷及严格双排组分别去掉两道运期年份倒置题，用于敏感性分析 |

严格双排组包含 107 份出生资料、511 题。344 题的出生记录采用上游标注的近似时刻，保留其原文及取值方式。39 题缺时区或 UTC 偏移，其中 33 题同时缺地点、1 题是反推时辰题。另有 5 题询问两位不同出生地的人，上游仅有一份合并资料。排除原因可以重叠，合计排除 44 个不同题号。四届百题中 85 题属于严格双排组，整卷的人类冠军原始分须在完整百题上比较。

## 去重与原卷语境

117 个 `case_id` 对应 113 个 `official_group`。2017、2018、2020、2021 年各有一组细分为 a、b 两份出生资料。赛事计分以原组号分组，不能将分开的出生资料当作额外计分组。跨折评测可按 `split_cluster` 分组，它将同一赛事组或同一年月日出生的资料留在同一折。

555 个上游题号互不重复。按题干和选项内容忽略大小写、空白及标点匹配出一对相同题面（Q191 和 Q194）。两题分别对应不同出生时段，保留原有两个题号；两题原文的运期结束年份早于开始年份，只在敏感性子集里排除。原题、原答案均保留。没有删除或补造其他题目。

`option_order_locked` 标出选项有位置引用的 Q080、Q274、Q428、Q551。Q023、Q110 和 Q522 接续同命例的前一题，本地和公开索引都在 `depends_on_item_ids` 标出相应题号。按命例提供原题序可保留这些前文信息，先前题目的答案不应随题面提供。

## 题干和选项里的术数提示

`source-text-v1` 逐题查看原转写的题干与全部选项。它独立记录试题本身给出的盘面信息，与命题人的术数标签、实验所给的盘面、答案均分开。`explicit_method_cues` 列出明确的运段、命盘结构或直接点名的术数；`general_fortune_language` 单列财运、运势、流年等一般用语。只给出干支纪年的民用日期不计入明确提示。`method_cues_v1.json` 保存具体类别及题号，用于按同一版本重建分析；未命中这些类别不表示原题不含任何命理背景。

全卷有 41 题含明确提示，另有 18 题只含所列一般用语。四届百题里，Q103 指定紫微斗数，Q126、Q127、Q129、Q133、Q134 给出大限。Q035、Q039、Q109、Q112、Q114、Q115、Q143、Q144、Q145、Q150、Q160 给出带干支的运段。Q150、Q160 的题干和选项合起来才显示大运与干支的对应关系。带干支的运段也出现在部分紫微组原题中，不能单凭这个词来推断命题方法。

| 题集 | 原题数 | 排除上述明确提示后 |
| --- | ---: | ---: |
| 全卷 | 555 | 514 |
| 命题人标注八字 | 290 | 270 |
| 命题人标注紫微 | 130 | 114 |
| 严格双排 | 511 | 473 |
| 严格双排且命题人标注八字 | 285 | 265 |
| 严格双排且命题人标注紫微 | 125 | 109 |
| 四届百题 | 100 | 83 |

这些筛选集在 `subsets.json` 中以 `_without_explicit_method_cues` 结尾，原题、可选答案和原有计分分母保持不变。已有同题冠军小计的八字 80 题和紫微 45 题分别有 75 题、44 题通过此项筛选。缺少这两个筛后范围的冠军逐题对错记录，因此不能把 46/80、25/45 或整卷 54/100 改写为筛后成绩。

## 两档质量验证卷

两档验证卷均从严格双排题中选择，只收比赛主办方公布答案、题干及选项未命中本版明确术数提示、没有已知题文错误的题目。“官方”指比赛答案的来源。第二档还要求上游生辰资料明确记载钟点（`approximate=false`）。这表示来源标注的时间精度，未另外查验出生证明。

| 传给 `views prepare --subset` 的名称 | 条件初筛 | 可出卷题数 | 命例数 |
| --- | ---: | ---: | ---: |
| `paired_quality` | 309 | 308 | 68 |
| `paired_quality_exact_clock` | 105 | 105 | 22 |

第一档初筛包含 Q110，但其前题 Q109 给出了干支运段，未通过筛选。为让该验证卷在保留题目原义的同时不带入这条提示，第一档去掉 Q110。Q023 与 Q022、Q522 与 Q521 均保留同盘原序。第二档只有 Q522 依赖前题，Q521 已在卷内。原卷保留全部题目。两档筛后的题集合均没有完整的冠军分，不沿用原卷冠军成绩。

下面的命令分别把两轨试卷写入独立目录。

~~~sh
python -m mingli_paired.views prepare --root LOCAL --subset paired_quality --track bazi --form original --out LOCAL/forms/quality-bazi
python -m mingli_paired.views prepare --root LOCAL --subset paired_quality --track ziwei --form original --out LOCAL/forms/quality-ziwei
~~~

把 `--subset` 改为 `paired_quality_exact_clock` 并选用新目录，即可生成第二档。两轨沿用同一批题干、选项与顺序。
