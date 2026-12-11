# 四届冠军百题的公历生日对照

四组都使用 2011、2012、2015、2016 年香港全球算命师大赛的完整原卷。20 人、100 题全部保留，各组看到同一人的公历生日、比赛年份、原有共同背景，以及相同顺序的题目和选项。无盘组不提供计算结果，另外三组分别增加生命路径数、普通扑克牌出生牌或 Ladini 命运矩阵的五个基本点。

这组比较衡量**在已知生日的条件下，附上某一种预先计算的结果对同题得分的影响**。 无盘组和其他组都可以自行从生日计算，所以分差不等于纯粹的读盘能力。此前香港六例30题采用另一种材料设计，两卷没有重复人物和题目，分数分别报告。

## 出生日期如何核定

| 届次 | 题面来源 | 明写公历的命例 | 题数 | 原赛事冠军答对 |
|---|---|---:|---:|---:|
| 2011 | [香港青年术数家协会原页](https://hkjfma.org/?p=124) | 3 | 15 | 8 |
| 2012 | [香港青年术数家协会原页](https://hkjfma.org/?p=131) | 3 | 15 | 8 |
| 2015 | [赛事题面转载](http://www.feiyuntiegui.com/?id=2488) | 7 | 35 | 15 |
| 2016 | [协会论坛原题存档](https://web.archive.org/web/20190923160006/http://www.forum.hkjfma.org/discuz/forum.php?mod=viewthread&tid=33126) | 7 | 35 | 23 |

逐盘核对了题面中“西元”“西历”“公历”或“阳历”的原标记和本地冻结记录。5 盘同时写有农历，均与[香港天文台公历农历年度表](https://www.hko.gov.hk/en/gts/time/conversion1_text.htm)相符。其中一个数字日期若按不同顺序读会得到两个有效公历日，只有一个与原题农历月份和日数同时一致。20 盘中没有仅给农历、需要反推生日或有未解决子时跨日的命例。日期取题面记录的当地民用日，以午夜为界。18 盘原资料只有时支或约时，3 盘没有出生地，均不影响本次所需日期。

原题、原选项及稳定题号来自[冻结版 BaziQA](https://github.com/ChenJiangxi/BaziQA/tree/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174)。四组均逐盘对照已冻结的 `human_paired100` 八字卷和紫微卷。两份母卷去掉原盘与方法名后完全一致。新增日期对四组相同，去掉各组的计算结果后，四份材料也逐题相同。

## 三种计算与对照

| 组别 | 生日以外增加的内容 |
|---|---|
| 无盘 `date_no_chart` | 无，盘面字段为 `null`。 |
| 生命路径数 `modern_life_path` | [Decoz 分项约减法](https://www.worldnumerology.com/numerology-course-classes/classes/numerology-workshop-part-1.pdf#page=14)先分别处理公历月、日、年，再将三项相加并约减。中间和末步均保留主数11、22、33，只给最终生命路径数。 |
| 出生牌 `modern_cardology` | 按 [Robert Camp 的生日表](https://groups.google.com/g/alt.tarot/c/Va2wA_A76WA)，以公历月日确定一张普通扑克牌，12月31日为 Joker。 |
| 命运矩阵 `modern_ladini` | 按[保留1至22、超出则逐位相加的版本](https://matrixdestiny.io/en/methodology)，只给日点、月点、年点、底点和中心。 |

[算法核验记录](modern-birth-methods.md)给出生命路径数的四个原始算例、Cardology 全366日比较及 Ladini 三个公开算例。所有组都不使用姓名、夏令时换算、假定的出生地或人生结局来生成盘面。

## 计分与交接

原赛事冠军的可比成绩为 **54/100**。2012 年两位并列冠军同分，只计一次。若沿用各届赛事去盘规则，四届合计为 **45/80**。[赛事分数来源及口径](human-baselines.md)与[逐届原始分](../data/human/editions.csv)可分别核对。这是同一批题目的历史参照；没有资料显示冠军使用了这三种现代算法或看到了本次对照材料。

四组沿用原题键。每组完整卷的分母都是100。技术失败、弃答或无效输出保留各自状态，另报有效作答数。不得用缺答后的较小分母替换完整卷成绩。此目录登记题包和算法；模型答卷与分数以实际运行记录为准。

[公开规约](../data/protocols/champion-date-methods.json)列有题源、题序及冻结输入的 SHA-256。个人生日、所引原文、参与者题包和个案日期核验表仅保存在本地。具备这些冻结材料时，可从仓库根目录重建至一个新目录。

```powershell
python -B scripts/build-champion-date-methods.py --local ../mingli-paired-bench-local --sources ../mingli-paired-bench-local/chart-work/champion-date-methods/source-files --out ../mingli-paired-bench-local/champion-date-methods-rebuild
```

本地 `forms/<track>/packets/` 是实际受试材料。每盘保留原来的5个题号，仅供调度的 `handoff.json` 列出20个稳定盘号、各盘题号和80份文件的逐份摘要。`organizer/date-evidence.json` 含逐盘原文标记和核对位置，留给资料核验者。
## 首盘结果

阶跃 Step-5（max）在“只给公历生日和共同资料”的 C004 对照卷上交回五个明确弃答。五道题均有终答记录，有效选项为零。2011 年冠军只公布了全届 15 题的成绩，不能给 C004 的五题填写冠军分。[首盘收件与判分](../data/sources/step-champion-pilots-c004.json)


## 已收模型首答

[Step-5 冠军卷的逐题首答和最新阶段成绩](../data/step-champion/README.md)按各卷登记的公开题号给出模型选项、弃答和判定结果，区分完整年度和共同实收题。
