# Mingli Paired Bench · 八字与紫微斗数同题基准

本基准提供两种考试。要考原本以某一术数命题的赛事题，可以分别用八字 80 题和紫微 45 题。要比较同一个模型在两种排盘条件下的表现，可以让它对同一批 100 题独立作答两次，一次只看八字盘，一次只看紫微盘。两次作答使用相同的题文、选项和事实答案。

[可下载题号与人类成绩](data/protocols/tracks.json) · [人类成绩证据](docs/human-baselines.md) · [数据卡](DATA_CARD.md) · [复现与计分](docs/evaluation.md) · [其他赛事题源](docs/additional-sources.md)

| 试卷 | 命盘数 | 题数 | 对应题目的人类参照 | 建议用途 |
|---|---:|---:|---:|---|
| 八字原命题卷 `human_native_bazi` | 16 | 80 | 46/80 | 考八字原命题，只提供八字盘 |
| 紫微原命题卷 `human_native_ziwei` | 9 | 45 | 25/45 | 考紫微原命题，只提供紫微盘 |
| 同题双盘百题 `human_paired100` | 20 | 100 | 54/100 | 同一模型分别看两种净盘，按题、按盘比较 |
| 出生资料较完整的同题卷 `human_paired_strict85` | 17 | 85 | 46/85 | 沿用百题的三个完整年份，排除缺出生地及时区的 2012 届 |

前两份卷来自 2015、2023、2024、2026 四届。每届先按统一规则固定冠军，再按该冠军实际公布的逐盘成绩取对应题目，逐年与并列冠军的其他成绩均可核验。后两份卷用完整赛事的冠军原始答对数。参赛者实际用哪一种术数，赛事通常没有记载。人类一栏因此表示同题参照。模型用哪一种盘，由每个作答进程实际收到的输入决定。

百题的 54 分是四届的原始答对数相加，按当年赛事去高低的规则另得 45/80。全卷均匀猜选项的期望是 24.5/100，始终选原序 A 得 17/100。[机会基线与计算口径](data/champion100_opportunity.json)

## 本地生成试卷

使用 Python 3.11 或 3.13、Node.js 和 npm。在仓库根目录运行以下命令。下载器从 [BaziQA](https://github.com/ChenJiangxi/BaziQA) 的固定提交读取 17 个年度的转写文件，逐一验证 Git 对象指纹。已取得相同版本资料时，也可以直接将其传给 `build`。

```shell
python -m pip install -e ".[charts]"
npm ci --ignore-scripts
python scripts/fetch_upstream.py --output ../mingli-local/source
python -m mingli_paired.build --source ../mingli-local/source --output ../mingli-local/work
python -m mingli_paired.charts --cases ../mingli-local/work/cases.jsonl --output ../mingli-local/work/charts --node-dir .
python -m mingli_paired.tracks --install ../mingli-local/work
```

生成纯八字和纯紫微原命题卷。将 `--subset` 都改为 `human_paired100`，即可得到平行百题。一个命盘生成一个作答包，正确答案与题目文件分开保存。

```shell
python -m mingli_paired.views prepare --root ../mingli-local/work --out ../mingli-local/bazi80 --subset human_native_bazi --track bazi --form original
python -m mingli_paired.views prepare --root ../mingli-local/work --out ../mingli-local/ziwei45 --subset human_native_ziwei --track ziwei --form original
python -m mingli_paired.scoring baseline --root ../mingli-local/work --subset human_paired100
```

公开排盘引擎与自研命理 CLI 分别登记。替换引擎时须在报告中写明版本，见[排盘协议和实测差异](docs/chart-protocol.md)。原序卷用于与赛事成绩对照，选项换位卷用于检验位置偏差。两套结果分别报告。对局部上下文、多认可答案、技术缺项和按命盘划分的处理见[评测协议](docs/evaluation.md)。

## 来源与新增工作

香港青年術數家協會及历届命题者提供赛事原题。[BaziQA](https://github.com/ChenJiangxi/BaziQA) 的作者整理了赛题、模型成绩和人类参照，并已提供八字与紫微盘。本项目基于这项转写，另做题目清洗、单一术数出卷、可核验的分盘人类对照、同盘配对评分与选项顺序实验。新发现的其他赛事有[独立来源与各自的计分口径](docs/additional-sources.md)。

跨来源目录登记 **637 道原题**。其中 623 道选择题可自动计分，13 道开放题保留原作答或反馈，另有 1 道选择题因标签冲突被排除。公开赛题的转写、双盘与选项换位都不会增加这里的原题数。[分源计数和本地重建](docs/source-catalog.md)。

| 来源 | 原题数 | 可自动评分 | 人类对照 |
|---|---:|---:|---|
| 香港青年術數家協會历届赛事 | 555 | 555 | 13 届有冠军原始分，覆盖 429 题；另有仅给去高低成绩的届次。原命题子卷按公布盘分匹配。 |
| 紫微斗数学堂擂台 | 41 | 40 | 部分场次公布冠军满分或逐题参赛者正确率，同场两种统计不重复计题。 |
| 术数纵横 2009 年第三期 | 20 | 19 | 两份同卷答题记录，19 道公布字母题与原赛含简答的 20 题成绩分列。 |
| 乾网 2015 年第一期 | 11 | 9 | 前三名同卷作答与主持人批分分别可核。9 道单选外另有 2 道分析题。 |
| 海口市乾易国学研究院 2005 年擂台 | 10 | 0 | 有原题、事件反馈和获选答卷，未公布统一计分。 |

基准的地区、主办方式和参赛群体不同。另三家学堂或论坛的结果按原站身份标注，不作为香港协会比赛成绩。[来源证据与争议条目](docs/external-evidence.md)。

母库共 555 题，原命题明确注明八字的有 290 题，注明紫微斗数的有 130 题。80 题与 45 题是其中具有对应分盘冠军成绩的正式子集。出生资料可严格配对的另有 511 题，含 167 道标注有明确出生时刻的题。相同题目换一张盘仍计为一道题。[清洗统计](data/indices/summary.json) · [来源、上游论文和权利说明](docs/provenance-and-rights.md)

公开仓库发布事实索引、编译器、评测代码及合成样例。赛事题文、原图、参考答案与出生资料在本地由来源重建。引用结果时请同时注明本仓库版本、使用的试卷和引擎，以及 BaziQA 或相应的独立赛事来源。资料、许可和引用的分工见[第三方材料声明](THIRD_PARTY_NOTICES.md)。成绩衡量模型在这些公开赛事题上的表现。它不宜用于医疗、择业或其他个人决策。

**English.** This benchmark separates questions explicitly authored for BaZi or Zi Wei Dou Shu from a paired experiment in which the same questions are presented with only one chart at a time. Human reference scores are matched to published contest totals or specific scored cases. The public repository ships factual indices, reproducible builders and evaluators. Source text and charts are materialized locally.
