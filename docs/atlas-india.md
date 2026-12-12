# 印度 AstroSage 比赛的 27 期原题

[AstroSage 原目录](https://www.astrosage.com/quiz/)收录 2013 至 2015 年的 27 期比赛。大部分题给出一张匿名出生盘，要求判断职业、教育、婚姻或某天发生的事情。本卷选出 **19 期用于同题实测**。另有 1 道地点记录冲突的选择题、1 道开放题、6 道涉及疾病的历史试题。

[逐期出处与参考答案](../data/atlas/india/rounds.jsonl) · [整理报告](../data/atlas/india/summary.json) · [选项顺序检验](../data/atlas/india/position-control.json)

## 先看一道选项偏差

在 19 道主测题里，答案在 A、B、C、D 的次数依次为 **8、4、3、4**。一个每题都选 A 的程序，按原顺序能答对 8 题，达到 42.1%。随机洗牌一次仍可能碰巧偏向某个字母。本次固定种子的第一次排列中，选 A 答对 7 题。

为此，我们把每道题的四个选项依次移到四个位置。同一程序在四轮合计答对 19 个位置，占 76 个位置的 25%，没有一道题能连续四次答对。这个检验只运行了离线程序。实际评测报告同时给出首轮成绩、逐题平均正确率、每个位置都答对的题数，以及始终选同一内容或同一字母的题数。四轮沿用原来的 19 个命例。

这套设计用来考察[选项顺序造成的差异](https://aclanthology.org/2024.findings-naacl.130/)。轮转覆盖每个答案所在的位置，但没有穷举 24 种排列。若模型能记住原题，换序后仍有机会复述正确内容。需要低猜测概率的测试，可选[档案开放题](atlas.md)。

## 人类成绩能对照到哪一步

[主办方历届名录](https://www.astrosage.com/quiz/astrosage-astrology-quiz-hall-of-fame.asp)共列出 **697 人次**，其中 19 期主测共 470 人次。主办方要求说明理由，部分页面只列出理由合格者或最佳答卷。比如[第 7 期](https://www.astrosage.com/quiz/astrologyquiz7.asp)有 17 人参加，正文另外提到有多人答对、其中两人给出符合要求的解释。因此不能用 2/17 代替选择题正确率，也没有把各期获奖人拼成一个虚构的冠军。

[第 4 期](https://www.astrosage.com/quiz/astrologyquiz4.asp)保留了实际获奖者的答文。题目问第一个孩子出生的日期和性别。获奖者报的出生日期比揭晓日晚 26 天，答对年份，未答对月份、具体日期或性别。原赛认可了这份答卷的接近程度。我们的开放题记录每个字段和相差天数，日期、性别都正确才算全对。这一例可以直接核对获奖者答文。

## 盘面怎样核对

- 原始材料包括目录、参赛名录、27 份英文页面、15 份印地语页面和 54 张盘图，共 98 份。第 14 至 27 期两种文字列出的答案字母一致。第 13 期印地语页面没有找到同类揭晓字段，采用英文揭晓。第 18 期英文结果在页面下一个区块，已与[印地语结果](https://www.astrosage.com/quiz/astrologyquiz18-hindi.asp)核对。
- 对 21 份非医疗命例，从原图人工读出上升点以及日、月、火、水、木、金、土、罗睺的位置。用题面地点和当时的[印度民用时](https://data.iana.org/time-zones/tzdb/asia)独立排 Lahiri 恒星黄道盘。189 处 D1 星座归属与 21 个 D9 上升星座均一致。最大角度差为 342.2 角秒。只有 D1 上述位置及 D9 上升点做了这项逐一比对。其他 D9 星位按 D1 原图角秒换算。
- [第 22 期](https://www.astrosage.com/quiz/astrologyquiz22.asp)写博帕尔，纬度为北纬 25°16′。[印度人口普查局《博帕尔地区手册》](https://censusindia.gov.in/nada/index.php/catalog/686/download/2392/DH_2011_2327_PART_A_DCHB_BHOPAL.pdf#page=25)给出的全区范围为北纬 23°04′ 至 23°53′。原纬度排出的上升点与图差 22.32 角秒，试改为北纬 23°16′ 后差 2,588.55 角秒。原题和原图在这处相互吻合，真实出生地仍有疑问。这一题只进 20 题的原录对照。
- [第 23 期](https://www.astrosage.com/quiz/astrologyquiz23.asp)原图上升点写作 21°15′60″。保留原文，计算时进位到 21°16′00″。第 27 期首图文件名带 north，实物采用南式布局，按图上的位置读取。
- 第 12、14、16、17、19、20 期只保留主办方历史记录索引，不用出生信息推断疾病，不进入实测。原网页、准确出生时间、原盘和参赛者姓名留在本地。原材料权利归原发布者。

## 本地重建

在仓库根目录运行。`PRIVATE` 换成仓库外的新目录，`BIRTH_SUPPORT` 指向[固定版本的配套排盘算法](https://github.com/Han-1413141/divination-arena-bench/tree/8ab9a54b5cc1a7b4b509074e20408f5ac40c196c)。第一次取回材料需要联网，随后出题和评分在本地完成。不启用模型检索。

```bash
python -m pip install -e ".[charts,migration,sources]"
npm ci --ignore-scripts
python scripts/fetch_india_contest.py --out PRIVATE/source
python scripts/build_india_contest.py --snapshot PRIVATE/source --companion BIRTH_SUPPORT --node-dir . --out PRIVATE/india
python -m mingli_paired.atlas_eval prepare --matrix PRIVATE/india/matrix --panel india_clean19 --tracks no_chart jyotish bazi ziwei western --design cyclic --out PRIVATE/paper
python -m mingli_paired.atlas_eval score --bundle PRIVATE/paper --responses PRIVATE/replies.jsonl --out PRIVATE/result
```

`--offline` 可以检查已有原件。页面模板可能变化，程序会比对提取后的题目关键字段和证据摘要。英文选项取自各期原页，公开程序将问题概括为中文，保留已知条件，用原题的选项内容判分，不考参赛者的理由。

默认可从时间和地点重建 14 种输入，含无盘条件。只有持有已校读转录的人可在构建时另给 `--readings`。每行以空格分隔，依次为期号、上升星座编号、九分盘上升星座编号、上升点及上述八个星位的座内角度（DD-MM-SS）、八个星位的 D1 星座编号。白羊为 1，双鱼为 12。这会增加 `jyotish_printed` 条件。主卷里只有河洛理数缺一例，第 6 期按当前版本还需要补充资料。若同时比较该条件，其余条件一同收窄到 18 例。

八字、紫微斗数按出生地当时的钟表时间排盘，使用固定版本的历法程序。只接受东八区民用时间的算法没有平移套用。这个版本未用当地真太阳时。`india_original20` 和 `india_clean19` 只差第 22 期。两份卷共享 19 题。

[交卷格式](atlas.md)中的 `output` 在选择题上是字符串形式的 JSON，例如 `{"1":"B"}`。第 4 期的开放题在 `PRIVATE/india/open-event`，字段为 `date` 和 `sex`，提示中写明了格式。独立评分用下列命令。

```bash
python -m mingli_paired.atlas_india --bundle PRIVATE/india/open-event --responses PRIVATE/event-answers.jsonl --out PRIVATE/event-score.json
```
