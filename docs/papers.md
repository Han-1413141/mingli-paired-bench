# 试卷目录

八字卷和紫微卷适合分开测。想知道同一个模型在这 100 题上用哪种盘答对得多，选百题卷，把同样的题分两次给它。下面的冠军成绩都是相关年份冠军答对的题数之和。不同年份的冠军可以是不同的人。

| 试卷 | 包含哪些题 | 真人成绩 | 本地出卷时使用的名字 |
|---|---|---:|---|
| 八字卷 | 2015、2023、2024、2026 年明确由八字命题人出的题 | 46/80 | `human_native_bazi` |
| 紫微卷 | 同四届明确由紫微命题人出的题 | 25/45 | `human_native_ziwei` |
| 同题百题卷 | 2011、2012、2015、2016 年四届的完整考题 | 54/100 | `human_paired100` |
| 出生资料较全的 85 题 | 从百题卷去掉缺出生地和时区的 2012 年全卷，保留其余三个整届 | 46/85 | `human_paired_strict85` |

可以先看[2015 年原题转写](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/data/hkjfma_2015.json)，再看[当年的得奖记录](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2015_winners_forum_tid32958.txt)。四份试卷的[完整题号清单](../data/protocols/tracks.json)可下载，八字、紫微两卷另附[各届选手在该卷的分数](../data/human/direct_sets.json)。题目或选项中原本就带有术数术语的条目也有[单独标记](../data/indices/README.md)。

## 想把出生时间和答案来源控制得更严

可以先做 **105 题、22 个命盘**的那份卷。每题采用主办方公布的答案，来源记载了明确的出生钟时。我们还排除了题目已经点出命盘结构、年份区间写反、或少了上一题就读不懂的情况。若接受原题给出的近似时刻，同样的筛法可选到 **308 题、68 个命盘**。两种做法各自都能生成八字卷和紫微卷。

这两份卷是我们重新选的题，不能沿用原赛冠军的整卷分数。命令中的 `--subset` 分别使用 `paired_quality_exact_clock` 和 `paired_quality`。[筛选规则和完整题号](../data/indices/README.md)

## 香港大赛以外的题

- [西祠胡同 2002 年八字擂台](other-contests.md)留下五个命例和 14 位答题者的得分。每例要填两项答案，其中五张答卷可以按统一规则逐项核分。
- [术数纵横第一、四期](shusquare-series.md)两套卷共 22 题，其中 15 题可以对应到具体选项。第一期并列最高的两位参赛者均得 8/10。
- [术数纵横 2009 年八字擂台原题](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82921&page=1#pid747500)保留了一整盘的 19 道选择题、1 道简答题，以及选手答卷。原赛有送分和酌情判对，程序会把按标准选项算的得分另列出来。
- [乾网 2015 年八字擂台原帖存档](https://web.archive.org/web/20160422213416/http://www.qian64.com/thread-21721-1-1.html)可对到前三名选手在同一份卷上的作答与批分。
- [紫微斗数学堂第三期](https://www.ziweicn.com/mingpanjiexie/3943.html)有题目、答案和实际参赛成绩。各期有的能比较冠军，有的还公布了逐题正确率。这项活动是网络学堂的擂台赛，与香港协会的大赛分别记录。第一、二期的答案由老师在录像里讲出，[每道题附了对应的播放时间](../data/sources/ziweicn-lectures.json)。
- [海口市乾易国学研究院公布的八字擂台](https://www.qy36588.com/news/id/8102/)有十道开放题，能读到题主反馈和获选者原答。没有公开分值，适合研究答题内容。

[开始出卷](quickstart.md)　·　[回到首页](../README.md)
