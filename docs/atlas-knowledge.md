# 知识卷考什么

这里介绍首套 405 题。另有[海外命理知识卷 183 题](atlas-world.md)，两套共 588 题。它们采用不同的开发与测试划分，各自报告成绩。

这套题检查模型能否按指定文献读表、理解名称和执行排盘规则。比如，给出农历月份和时支，要求按指定版本写出命宫与身宫所在的地支。答对这道题只给知识分。要看模型能否判断某个人后来发生了什么，请用[实测卷](atlas.md)。

首套卷第 2 版共有 **405 道短答题**，按 16 类规则划分。开发卷 87 题，测试卷 318 题。两卷不共用同一条规则。部分题目共享文献或基础概念，这属于规则留出。来源完全独立的外部检验要另做。

| 方向 | 题数 | 主要内容与出处 |
|---|---:|---|
| 四柱 | 140 | [香港天文台的干支对照表](https://www.hko.gov.hk/sc/gts/time/stemsandbranches.htm)，[《渊海子平》甲乙日例](https://zh.wikisource.org/w/index.php?oldid=2593607)，[《三命通会》卷五](https://zh.wikisource.org/w/index.php?oldid=2082207) |
| 紫微斗数 | 188 | [《紫微斗数全书》卷二](https://zh.wikisource.org/w/index.php?oldid=1963110)的命身宫、辅弼、昌曲、四化和禄存等规则 |
| 七政四余 | 11 | [《星学大成》卷一](https://zh.wikisource.org/w/index.php?oldid=626726)中宫支、星宿和分野的对应。转录有疑字的一行未出题 |
| 印度占星 | 34 | [Iyer 英译《Brihat Jataka》影印本](https://www.wilbourhall.org/pdfs/the_brihat_jataka_of_varaha_mihira.pdf)，第 5 至 9 页的分段主星与两套 Drekkana 排法 |
| 西洋占星 | 19 | [托勒密《四书》第一卷第 17、19 节](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Ptolemy/Tetrabiblos/1B%2A.html)的七曜守护与擢升 |
| 人类图 | 6 | [Jovian Archive 词典](https://jovianarchive.com/pages/human-design-dictionary)中的基本类型、闸门与通道 |
| 玛雅历 | 7 | [史密森尼国家美洲印第安人博物馆历法资料](https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf)中的历法循环与长纪历换算 |

天文台的两张表各有 5 行和 12 个位置，每个位置只出一次。紫微命身宫覆盖 12 个月与 12 个时支。144 种组合是同一条规则的覆盖范围，不视作 144 条独立知识。程序同时报告逐题准确率、每类规则准确率的平均值和各方向准确率的平均值。

《紫微斗数全书》采用题面所指转录版。壬干四化按该版本原句判定。遇到不同排法，题干会指定版本或章节。古籍转录本、机构历表、影印本和流派定义的证据类别分别登记在[题库清单](../data/atlas/knowledge/manifest.json)。知识题由文献事实和可复核的计算规则编写，没有把规则演算包装成真实命例。

## 怎样运行

在仓库根目录安装项目后，执行下列命令。开发和测试各用一个新目录，测试时只把 `participant` 下每行的 `input` 发给受试模型。

```bash
python -m pip install -e .
python -m mingli_paired.atlas_knowledge prepare --split dev --out work/knowledge-dev
python -m mingli_paired.atlas_knowledge prepare --split test --out work/knowledge-test
python -m mingli_paired.atlas_knowledge score --split test --bundle work/knowledge-test --responses replies.jsonl --out work/knowledge-result
```

答卷每行一个 JSON 对象，`unit` 与 `payload_sha256` 从题面清单原样带回，`output` 保留模型实际输出。模型只需回答 `{"answer":"答案"}`。多项按题意依次填写，用逗号或顿号隔开。未知时填 `X`。程序保留词序，处理全角字符及登记的简繁或异名。甲见壬和乙见癸两道偏印题也接受《渊海子平》原文所列的“倒食”。空字段、附带无关字段、无法解析的内容、漏答与技术失败分别记录。

[基线程序](../scripts/run_atlas_controls.py)只在 87 道开发题中找字面最接近的题，把那道题的答案交给测试卷。实际命中 **55/318，17.30%**，按规则平均为 **9.42%**，按方向平均为 **10.01%**。它没有调用大模型，也没有读取测试答案来挑邻居。开发题按规则隔离后，简单模仿能答对多少，可以从这三项数值看出区别。

[重建脚本](../scripts/build_atlas_knowledge.py)读取本地快照，核验原始文件摘要，解析干支表并与独立循环结果核对。其余题目的依据、版本、定位和可接受答案见[出题程序](../src/mingli_paired/atlas_knowledge.py)。题库内容已公开，测试成绩须披露训练污染和题库记忆的可能性。
