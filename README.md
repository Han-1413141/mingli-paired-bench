# 全种类 AI 命理基准集

同一个人、同一道题，给 AI 看八字、紫微斗数、七政四余或西洋星盘，它的答案会变吗？哪一次更接近真实经历？

我们把命理比赛的原题、历届选手的成绩和可查证的人物档案整理成试卷。模型要交出明确的选择、年龄或名次。换命盘时，人物、题目、选项和评分规则保持一致。

**[100 道赛事题与冠军对照](docs/papers.md) · [18 组命盘与算法对照](docs/step-hk30-six-case-results.md) · [1,000 道赛事与档案题](docs/thousand-archive-v1.1.md)**

## 想测哪一种命理？

| 方向 | 可以怎么测 |
| --- | --- |
| [八字与紫微斗数](docs/papers.md) | 同一套 100 道比赛题，分别用两种盘作答。也可单独选八字命题人出的 80 题或紫微命题人出的 45 题。 |
| [七政四余](docs/qizheng.md)、[人类图](docs/human-design.md)、[西洋占星](docs/systems-and-tests.md) | 给同一个模型看不同的盘，比较香港 6 个命例、30 道原题上的答案。 |
| [印度占星](docs/atlas-india.md) | 使用印度 AstroSage 的 19 期赛事题，比较原刊盘和重新排出的盘，还能检查选项顺序对成绩的影响。 |
| [韩国唐四柱、日本九星气学与宿曜](docs/step-hk30-six-case-results.md) | 看模型对同一个人答对几题、弃答几题，再与八字或紫微的结果逐题比较。 |
| [爪哇、巴厘、缅甸的历法](docs/southeast-calendars.md)及[玛雅历日](docs/maya-calendar.md) | 按各地的日期和换日规则推算出生信息，再做同一批赛事题。 |
| [生命灵数](docs/atlas.md)和[出生时辰](https://github.com/Han-1413141/life-event-age-bench) | 用真实人物档案比较补充一项出生信息前后的误差。 |

[完整目录](docs/coverage-index.md)有 159 个条目，涵盖体系、具体方法、地方分支和文献。要查哪些已经排出命盘、做成试卷或取得模型成绩，可看[跨体系测评表](docs/systems-and-tests.md)。[排盘计算](docs/ai-chart-comparison.md)和[命理知识](docs/atlas-knowledge.md)单独计分。

## AI 和当年的冠军差几题？

香港四届比赛的 20 个命例共 100 题。GPT-6.2 Astra 在 max 档只使用紫微斗数工具，**答对 50 题**。各届冠军在对应题目上合计**答对 54 题**。2015 年模型多答对 6 题，2016 年则是当届冠军多答对 7 题。

| 比赛年份 | 2011 | 2012 | 2015 | 2016 | 合计 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 题数 | 15 | 15 | 35 | 35 | 100 |
| GPT-6.2 Astra | 7 | 6 | 21 | 16 | 50 |
| 当届冠军 | 8 | 8 | 15 | 23 | 54 |

[逐届成绩和答卷](docs/ziwei-100.md) · [各模型及自研命理 CLI 对照](docs/results-100.md) · [自研 CLI 与 6 款工具的同题成绩](docs/six-native-products.md)

比较不同命盘时，我们另取时间和地点记录较全的 6 个命例。Step-5 在同一批 30 题上，读韩国唐四柱答对 10 题，八字和紫微各 9 题，七政四余 6 题，人类图 5 题。人类图还有 15 题弃答。这份卷适合逐题看答案怎么变，样本只有 6 人。

[查看 18 组答卷及补测记录](docs/step-hk30-six-case-results.md) · [下载逐题结果](data/sources/step-hk30-six-case-items.csv)

## 自己试一份卷

> 一位男性生于 1915 年。他在法国第五共和国首次当选参议员的那一天，满了多少岁？

这是[职业事件卷](data/atlas/open/career.jsonl)的第一题。模型只交一个整数。你可以只给出生年和性别，或再给一个从生日算出的生命路径数，比较两次回答离实际年龄差几岁。

在仓库根目录用 Python 3.11 或更高版本运行。下列命令会生成 58 道题，并运行一组本地对照程序，不会调用模型。

```sh
python -m pip install -e .
python -m mingli_paired.atlas_open prepare --paper career --out work/career
python -m mingli_paired.atlas_open baseline --bundle work/career --out work/career-control
```

只把 `work/career/participant` 中的一题交给模型。每题单独开新会话，保留原始输入、输出和工具记录。答案与评分文件留在评测端。

[给模型出题和判分](docs/atlas.md) · [生成香港赛事卷](docs/quickstart.md) · [判断选项位置的影响](docs/answer-positions.md)

## 题目从哪里来？

香港赛题沿用 [BaziQA](https://github.com/ChenJiangxi/BaziQA) 的转写，并对照协会场刊、获奖表和参赛者答卷。加上其他赛事，原题共 716 道，来自 7 个来源。千题卷取其中可自动评分的 695 题，再加入 305 道人物档案题。同一道题换几种命盘，题量仍只计一次。

[原题与答卷](data/README.md) · [比赛来源](docs/source-catalog.md) · [详细实验与评分说明](docs/benchmark-guide.md) · [数据卡](DATA_CARD.md) · [引用和许可](docs/provenance-and-rights.md) · [五术 AI 基准集总目录](https://github.com/Han-1413141/five-arts-bench)
