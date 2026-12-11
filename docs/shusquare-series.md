# 术数纵横八字联谊赛第一、四期

[主办方的系列目录](https://forum.shusquare.com/forum.php?mod=viewthread&tid=84521)把这两次比赛和第三期列在同一系列。第一期和第四期原卷分别有 10 题和 12 题，共 **22 题、2 个命例**。本地可按固定选项评分的有 **15 题**。其中 10 题由发题人明确标出正确选项，另 5 题由本项目依据发题人公布的叙事对应选项，两个来源等级分别报告。

| 期次 | 原卷 | 本地评分范围 | 同题人类参照 |
| --- | --- | --- | --- |
| 第一期 | 10 道单选 | 10 题，原题号 1 至 10 | 两名并列最高，各获 8/10；第二人的卷面有一处字母和选项文字冲突 |
| 第四期 | 6 道单选、1 道可复选、5 道自由作答 | 5 道单选，原题号 1、2、3、5、7 | 公告点名的优胜者在这 5 题中答对 3 题，全卷官方成绩为答对 7 题 |

## 第一期

[命盘和试题](https://forum.shusquare.com/forum.php?mod=viewthread&tid=81798&extra=&page=1#pid735585)、[以红字标出的答案](https://forum.shusquare.com/forum.php?mod=viewthread&tid=81798&extra=&page=12#pid738385)和[获奖公告](https://forum.shusquare.com/forum.php?mod=viewthread&tid=81798&extra=&page=12#pid738416)来自同一发题人。公告列了两名答对 8 题的选手和七名答对 7 题的选手，9 题及 10 题全中者从缺。

[zhouli8668 的字母答卷](https://forum.shusquare.com/forum.php?mod=viewthread&tid=81798&extra=&page=1#pid735642)与公布答案逐题比对为 8/10。[紛飛雨的答卷](https://forum.shusquare.com/forum.php?mod=viewthread&tid=81798&extra=&page=8#pid737636)第 2 题所写字母与括号中的选项文字不对应。按全卷字母比对为 7/10，按所写选项文字为 8/10，后者与发题人批注和公告一致。导出的两个统计口径属于同一人。比赛允许选手使用不同方法，公告没有登记两名选手各自使用的术数。

## 第四期

[题面](https://forum.shusquare.com/forum.php?mod=viewthread&tid=83438&extra=&page=1#pid753582)有 7 个带选项的题位，其中第 4 题明确允许复选。[赛后答案](https://forum.shusquare.com/forum.php?mod=viewthread&tid=83438&extra=&page=4#pid755293)由发题人叙述命主及家人的经历，没有单列字母键。本项目分别在父母情况、同胞情况、出生家庭、受教育程度与子女情况五处，将叙事对应回原题号 1、2、3、5、7 的选项。用原选项词恢复答案时，脚本从其他回帖读取同一词形，其他参赛者选了哪项不作为事实证据。第 6 题的叙事给了职业名称，但原文没有明确这项工作应归入哪个备选类别，未纳入评分。第 4 题多选和第 8 至 12 题自由题也未纳入。

[优胜公告和逐题批语](https://forum.shusquare.com/forum.php?mod=viewthread&tid=83438&extra=&page=5#pid756256)保留了选手的作答文字。第 3、5、7 题的选项受到主持人明确给分，另两题被判错，与从叙事恢复的五项结果一致。这些批语用于核对优胜者的 3/5。由于原赛全文和判卷出自同一发题人，且五题经过筛选，该数值只适用于这五道题。原赛还评价多选题的部分答案和自由题，主持人公布优胜者整卷答对 7 题。第 47 楼的原始提交已被论坛屏蔽，本项目读取发题人公开引用、批改的版本。

## 本地使用

安装 `beautifulsoup4` 后，在仓库根目录运行下列命令。输出目录须尚未存在。对照表、答案及选手记录均与受试者使用的八字题包分开保存。两期各有完整出生资料，可以用项目现有的排盘工具生成紫微对照盘。

```shell
python scripts/build_shusquare_series.py --round 1 --output local/shusquare-r1
python scripts/build_shusquare_series.py --round 4 --output local/shusquare-r4
```

[机器可读索引](../data/sources/shusquare-series.json)记录每个帖子的页数、帖号、来源及可见正文摘要。支持 `--snapshots 原页目录` 离线重建，文件命名为 `r期次p页数.html`。仓库不分发原始生辰、答卷或题面。

## 其余期次

| 期次 | 查到的原始证据 | 未计入前述 15 题的原因 |
| --- | --- | --- |
| 第二期 | [试题](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82078&extra=&page=1#pid738465)、[叙述答案](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82078&extra=&page=9#pid747218)、[第三次更正的成绩](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82078&extra=&page=14#pid748249) | 12 个不带选项的问题，另有一项自由补充。原赛按开放回答判分。 |
| 第五期 | [赛题](https://forum.shusquare.com/forum.php?mod=viewthread&tid=83948&extra=&page=1#pid759744)、[公布命盘](https://forum.shusquare.com/forum.php?mod=viewthread&tid=83948&extra=&page=5#pid761916)、[分项评分和名次](https://forum.shusquare.com/forum.php?mod=viewthread&tid=83948&extra=&page=6#pid763259) | 给定人生经历，让选手反推出生盘。冠亚季军各得 8、7、6 分，题型与给定命盘作答不同。 |
| 第六期 | [多盘题面](https://forum.shusquare.com/forum.php?mod=viewthread&tid=84343&extra=&page=1#pid764392)、[家庭关系答案](https://forum.shusquare.com/forum.php?mod=viewthread&tid=84343&extra=&page=5#pid766227)、[优胜者公告](https://forum.shusquare.com/forum.php?mod=viewthread&tid=84343&extra=&page=5#pid766229) | 要同时对照多名成年人与儿童的命盘，配出配偶和亲子关系。拆成单盘题会改变原任务。 |
| 第七期 | [发题帖](https://forum.shusquare.com/forum.php?mod=viewthread&tid=100463&extra=&page=1#pid900314)、[结果发布位置](https://forum.shusquare.com/forum.php?mod=viewthread&tid=100463&extra=&page=4#pid901096) | 结果受论坛访问条件限制，未取得可核对的公开答案。 |
