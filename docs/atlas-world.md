# 海外命理的知识卷

本卷第 2 版有 **183 道短答题，8 个方向，21 类规则**。它与[首套 405 题](atlas-knowledge.md)分开编号。两套知识卷共 588 题。要判断模型能否猜中档案或赛事记录的结果，请使用[实测卷](atlas.md)。

例如，按印尼政府年历查某日的五日名和周名，答案取自当天的历表。又如，两个版本的历法换年时间不同，题干会说明按哪一版来算。答题者只提交最终值，程序按所指定的版本判分。

## 题目和依据

| 方向 | 题数 | 查什么 | 核对依据 |
|---|---:|---|---|
| 韩国唐四柱 | 22 | 年支配星，四段起星，按月星倒推月份 | [韩国学中央研究院《韩国民族文化大百科事典》](https://encykorea.aks.ac.kr/Article/E0013895) |
| 日本九星 | 38 | 年支分组与节月月星，换年界限，原书例题 | 日本国立国会图书馆藏[《九星学と人生》第 86–87 页](https://dl.ndl.go.jp/pid/953835/1/55)和[《改正方位明鉴》第 8 页](https://dl.ndl.go.jp/pid/1102174/1/10) |
| 宿曜 | 23 | 月首宿，月日查法，命、荣等九种关系 | [日本国立天文台](https://eco.mtk.nao.ac.jp/koyomi/wiki/C6F3BDBDC8ACBDC9.html)与[《宿曜经》卷上景风注](https://dlbs.liberal.ntu.edu.tw/FULLTEXT/sutra/T/T21n1299.pdf#page=12) |
| 爪哇历 | 24 | 七日名和五日名的别名，常规八年周期 | [日惹王宫](https://www.kratonjogja.id/en/ragam/21-kalender-jawa-sultan-agungan/) |
| Pawukon 历序 | 30 | 查表确定 Pasaran 和 Wuku | 印度尼西亚气象、气候与地球物理局 [Almanak 2024](https://content.bmkg.go.id/wp-content/uploads/Almanak_2024_web.pdf#page=10) |
| 缅甸 Mahabote | 14 | 余数起宫，按七曜顺序逆推余数 | [Dirah 七曜排法](https://www.dirah.org/mahabote.htm)与 [Sage Asita 的逐宫加三法](https://www.sageasita.com/mahabote-part-one.html)，水星用日间版本 |
| 波斯法达与行星年数 | 26 | 昼夜两表、主限边界、分限和不同年数栏 | [比鲁尼原作，Wright 英译，摘本印页 48](https://www.skyscript.co.uk/pdf/pubs/texts/albiruni/docs/albiruni.pdf#page=49) |
| 生日牌 | 6 | 两位、三位总数的化简，原例与特殊取法 | [The Tarot School](https://tarotschool.com/BirthCards2.html) 所用规则 |

第 2 版将二月初五值宿和同一原例的命宿合为一次计分，保留值宿题。原命宿题的题面、答案和出处见[退役题记录](../data/atlas/world/retired-items.json)。

每题附文献编号、表格或章节定位、解答类型、标准答法和允许的异体字。[题源登记](../data/atlas/world/manifest.json)记录了选用的原件和 SHA-256。机构历表用于核对日序，学校和流派的材料用于核对各自的规则。

Pawukon 的 30 个日期从 2024 年 1 月 7 日起，每周取一天，逐周改变所取的星期。30 个周名各出现一次。程序分别读取年历中的每日五日名、各周起点和周名表，再用两组周期核对。[逐日定位](../data/atlas/world/bmkg-days.json)保留 PDF 页码。这里按年历印出的民用日给分，无须假定任何个人的出生地点或时刻。

## 独立评分

爪哇历与生日牌共 30 题作开发，其余 153 题作测试。两个分区不共用同一个来源条目、题目方向或规则编号。文化传统和概念可能相通，例如爪哇历和印尼历表都涉及五日周期。开发和测试的题型分布也不同。

[相近题复制程序](../data/atlas/world/nearest-control.json)在 153 道题上全答、全错。它只能返回开发卷已有的答案，而测试卷只有一道题的可接受答案在开发卷中出现。这个程序只能检查复制旧答案能拿多少分，不能据此判断题目对 AI 有多难。

```bash
python -m mingli_paired.atlas_world prepare --split test --out work/world
python -m mingli_paired.atlas_world score --split test --bundle work/world --responses work/world-replies.jsonl --out work/world-score
```

模型每次读取 `participant/prompts.jsonl` 中一个 `input`，其余字段由组织者在收卷时绑定。输出格式沿用[首套知识卷](atlas-knowledge.md)。分数按题、按规则、按方向分别计算。不把连续读同一张表所得的几十个答案当作几十种独立能力。
