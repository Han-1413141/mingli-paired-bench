# 人类图与赛事冠军同做的 85 题

这份人类图卷保留香港比赛 2011、2015、2016 年全部 **17 个命例、85 道原题**。各届冠军在这些题上合计答对 **46/85（54.12%）**。这是各届冠军看原赛资料的成绩。现有记录没有人类图从业者用这批盘答同题的成绩。[原赛卷目录](papers.md) · [逐盘时间精度、稳定字段与摘要](../data/protocols/champion-human-design.json)

| 年份 | 命例 | 原题 | 原赛冠军答对 | 出生钟时记录 |
|---|---:|---:|---:|---|
| 2011 | 3 | 15 | [8/15](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2011_winners_hkjfma.txt) | 3 例只记时辰 |
| 2015 | 7 | 35 | [15/35](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2015_winners_forum_tid32958.txt) | 6 例只记时辰，1 例写作“8am” |
| 2016 | 7 | 35 | [23/35](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2016_winners_hkjfma.txt) | 6 例只记时辰，1 例写作“18:00酉时” |

这里逐题计一次答对。2015、2016 年比赛去掉最高和最低命例后的名次积分另计。百题卷另外收有 2012 年 3 例 15 题，三例都缺出生地点和时区，未编入本卷。2012 年其中一题提到在香港生活，这一线索不足以确定出生地。[2012 年三个命例的原题转写](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/data/hkjfma_2012.json)

## 时辰怎样变成人类图

原件只写“巳时”，就考察 09:00 至 11:00 的整个时段。其他地支依同表换算，两端均纳入边界检查。两个写到整点的命例，分别以原文钟点前后各半小时作为敏感性窗口。这个窗口表示本卷对整点报时的处理，原件没有记录钟表误差。按出生地法定钟时换算 UTC，不作未经原题说明的经度或真太阳时校正。[香港天文台时辰表](https://www.hko.gov.hk/tc/gts/time/stemsandbranches.htm) · [IANA 亚洲历史时区资料](https://data.iana.org/time-zones/tzdb/asia)

四个香港命例只写时辰，日期又处于夏令时。出题者是否已经扣了一小时没有注明，计算同时覆盖按夏令钟面读和按标准时读的两段时间。1975 年那例明确写了“18:00”，按当天法定夏令钟时换算。另一例只写“马来西亚，亥时（9–11pm）”。1959 年半岛与沙巴、砂拉越的时差分别为 UTC+07:30 和 UTC+08:00，因此这例覆盖 13:00 至 15:30 UTC。[香港天文台夏令时间表](https://www.hko.gov.hk/en/gts/time/Summertime.htm) · [IANA 对马来西亚半岛和东部的记录](https://data.iana.org/time-zones/tzdb/asia)

人类图的人格侧取出生时点，设计侧取太阳黄经倒退 88° 的时点。沿用[原有香港卷的两套星历与原盘核对规则](human-design.md)。将每个 UTC 候选区间分为不超过四分钟的小段，Astronomy Engine 和 Swiss Ephemeris 在每段中央分别解设计时点。每个天体的黄经向两侧扩展至少“半段时长 × 该天体的角速度上限”，另加 0.001° 的数值余量。设计侧把速度余量再乘 1.20，覆盖两个太阳时点角速度之比。速度限值逐体取宽，例如月亮取 32°/日，太阳取 2°/日，真交点取 2°/日。[参照的地心黄经速度范围](https://github.com/ajkoren/SwissEph/blob/5ce5a685b4cbc1ad3f0eda930439b06c7a536f79/swisseph/SwephData.java) · [计算程序](../scripts/build_champion_bodygraph.py)

程序保留每段黄经范围碰到的全部闸门与爻位，并从同段、同一星历的闸门组合推导通道、中心、类型和人生角色。两套星历、所有小段只剩一个值时才填单值。多值以候选列示，结构字段同时留空。例如 C032 的类型有“显示者、投射者”两种候选。候选范围可以较宽，同一段内枚举的边界组合不一定在某一真实时刻同时出现。

## 能确定多少盘面内容

17 盘各有 26 个行星或交点位置，共 442 项。其中 **394 项闸门和爻位都固定**，另有 39 项只固定闸门，9 项有不同闸门候选。每盘至少能固定 21 项的闸门和爻位，没有一盘能把 26 项全部定到同一爻。17 盘全部可按本卷的候选范围作答。

| 全区间可确定的盘面内容 | 命例数 |
|---|---:|
| 类型 | 16/17 |
| 人生角色 | 15/17 |
| 全部通道 | 13/17 |
| 全部已定义中心 | 15/17 |
| 上述四项都确定 | 11/17 |

只选上述四项都确定的命例，可得 55 题。2011 年 15 题仍是整届，冠军答对 8 题。2015 年入选的 20 题可按[冠军逐题记录](../data/human/item_scores_2015.json)核得 7 题。两部分合计 **15/35**。2016 年入选 20 题缺冠军逐题明细，因此 55 题整体不列冠军分数。首盘 C004 的五题也没有单盘冠军分数。

## 出卷和评分

本卷与原八字、紫微严格 85 题卷，以及同题百题卷里的对应题目，逐项核对题干、选项文字和选项顺序。每盘单独交给答题者，以 1 至 5 标示原序。题包给出赛事参考年、出生年、性别、原题公开的共同事实和出生钟时的记法。原题全球编号、答案、盘源和冠军得分保存在出题端。正式比较按 85 道原题计分，每题选中接受答案计 1 分；若试测只收回部分答卷，同时报告计划分母、实收覆盖和有效作答数。

先按[原卷构建方法](quickstart.md)生成原始题目、命例与评分资料，在本地的 `release-v0.1.0` 下保留原序的 `human_paired_strict85-bazi`、`human_paired_strict85-ziwei` 和 `human_paired100-bazi` 三个题包。安装本项目和两套星历后执行下列命令。脚本核对来源指纹，已有的逐盘数值可复用；输入或输出不一致会报错。

~~~sh
python -m pip install -e ".[migration]" pyswisseph==2.10.3.2
python scripts/build_champion_bodygraph.py --local-root LOCAL --out LOCAL/champion-human-design-v1
python scripts/summarize_champion_bodygraph.py --folder LOCAL/champion-human-design-v1 --out LOCAL/champion-human-design-public.json
~~~

成卷在 `participant/packets/`。逐盘的 UTC 范围、采用的时区和候选盘在 `private/charts/`，判分对应表在 `private/scoring.json`。冠军卷另立清单，与[先前的香港六盘 30 题](human-design.md)分开。


与七政卷配对时，[联合核对程序](../scripts/verify_champion_chart_pair.py)逐盘检查题目、各选项的顺序、共同背景、出生精度字段和两卷的评分映射，并生成仅供出题端使用的交接单。两份首盘均对应 C004 的同五题，所有 17 盘的共同字段摘要见[本卷规约](../data/protocols/champion-human-design.json)。

~~~sh
python scripts/verify_champion_chart_pair.py --local-root LOCAL --out LOCAL/champion-chart-pair-v1/step-handoff.json
~~~


## 已收模型首答

[Step-5 冠军卷的逐题首答和最新阶段成绩](../data/step-champion/README.md)按各卷登记的公开题号给出模型选项、弃答和判定结果，区分完整年度和共同实收题。
