# 命盘同题测评

[中国命理赛事主卷](china-time.md)提供国内原赛题及命盘的使用说明。这里记录同一批香港赛题如何换盘、换选项顺序和比较原赛成绩。[印度 AstroSage 比赛卷](atlas-india.md)有 19 期可做换序，另有一道能核对获奖者答文的开放题。[命理知识卷](atlas-knowledge.md)单独出卷。

## 香港赛事同题对照

[旧实验目录](../data/atlas/registry/summary.json)记录筛选前的 308 道题、68 个命例和 67 个独立组。下列数字用于复现跨体系实验。当前评测按[逐题清单](contest-review.md)选卷，这里的旧题不会计入额外题量。

| 选择范围 | 命例 | 题数 | 可对照的冠军成绩 |
|---|---:|---:|---:|
| `champion_groups`，冠军逐组得分齐全 | 24 | 120 | 73/120 |
| `champion_any`，再计入一届完整的年度成绩 | 27 | 135 | 81/135 |
| `fate_whole`，跨题库文字与生辰对齐且每盘题目完整 | 17 | 81 | 31/50 |
| `clock105`，有详细时刻 | 22 | 105 | 31/45 |
| `hk30`，同六例跨体系对照 | 6 | 30 | 12/20 |

完整的原始分只用于原来的总分单元。比如某届只公布全年成绩，取其中两盘就无法还原这两盘的冠军答对数。程序在筛选命盘和分区后重新检查整组是否齐全。保留两种标准答案的题按实际可接受选项给分。已获奖并不说明赛手使用了命题者标注的那种术数。

这套目录记录 110 个与出生有关的条目，其中 30 个已经能提供试题输入。已有 32 种不同的输入表现形式，外加无盘对照。某些输入共享算法或只提供一部分信息，详见[各项名称和作用](../data/atlas/registry/views.json)。每次只取各条件都支持的命例。比如《一掌经》所用版本没有闰月处理依据，与该组比较时，其他各组也只能取同五例 25 题。

持有受许可的原始命例、归档命盘和[配套算法](../data/atlas/sources.lock.json)时，可以离线出卷。

```bash
python -m mingli_paired.atlas_build --root LOCAL --companion BIRTH_SUPPORT_ROOT --legacy-hk --out MATRIX
python -m mingli_paired.atlas_eval prepare --matrix MATRIX --panel fate_whole --tracks no_chart bazi ziwei --out ALIGNED
python -m mingli_paired.atlas_eval prepare --matrix MATRIX --panel hk30 --tracks no_chart bazi ziwei qizheng_moira human_design --design cyclic --out ORDER
```

`original` 保留原选项位置。`cyclic` 对可换序的题先做固定随机排列，再让每个内容各占一次不同的位置。明确引用选项编号的题锁定顺序，不参与位置一致性统计。程序按选项内容还原答案，分别记录始终选择同一内容、始终选择同一字母、每个位置均正确及全程有效的题数。每道原题只在首个版本进入主分母，所有换序答卷保留在位置检验里。

## 交卷与复核

只把生成目录 `participant` 中的一份题面发给模型。每个命例和每种盘面分别开新会话。保存完整输入、输出、工具记录和失败回执，提交时为每份答卷附上 `unit` 与计划中的 `payload_sha256`。

```bash
python -m mingli_paired.atlas_eval score --bundle ALIGNED --responses REPLIES.jsonl --out SCORES
```

`summary.json` 给出各条件的题量、覆盖率、准确率和原赛成绩对照，`items.jsonl` 记录逐题结果。[STEP 首答、补答和复查步骤](atlas-step.md)。
