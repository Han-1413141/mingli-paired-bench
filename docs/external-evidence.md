# 两场八字赛事的原始答卷与计分依据

术数纵横 2009 年第三期和乾网 2015 年第一期由不同论坛举办，各有一张完整八字盘。两场共 28 道单选题，都保留了发起人公布的答案和参赛者的原卷。每个论坛只有一个命例，这些题用于同卷比较。文章、图片、证书和原卷正文不随仓库发布。[机器可读索引](../data/sources/external-audit.json)登记帖号、原始链接和重建摘要。

| 原赛 | 单选题 | 合并计分的其他题目 | 可与统一字母判分直接比较的人类成绩 |
| --- | ---: | --- | --- |
| 术数纵横 2009 年第三期 | 19 | 1 道简答，另有选项通融和送分 | 公告点名的 pgup 为 15/19，另一份有批注的答卷为 16/19 |
| 乾网 2015 年第一期 | 9 | 2 道分析题，每题 14 分 | 冠、亚军各 5/9，季军 4/9 |

## 术数纵横

[发起帖](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82921&extra=&page=1#pid747500)于 2009 年 8 月 3 日刊出公历出生日期、18 时的钟点和男命四柱。前十九题每题二至五个选项，只能选一个。第二十题要求解释理由。第十一题考格局术语，第十九题询问晚运，因此不宜把十九题全部称为可核查的过往生活事件。论坛把二十题全中列为领取罗盘的条件。

| 答卷 | 按公布答案逐项比对 | 原赛记录 |
| --- | ---: | --- |
| [pgup](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82921&extra=&page=6#pid748689) | 15/19 | 主持人在答卷中把第三题另一选项判对，第十一题送分，第二十题简答判对，合计 18/20。[优胜公告](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82921&extra=&page=14#pid751214)点名 pgup。 |
| [永鴻](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82921&extra=&page=4#pid747807) | 16/19 | 答卷批注第十一题送分，第二十题简答判对，卷上合计 18/20。该公告未列其名。 |

[主持人公布的字母和简答解析](https://forum.shusquare.com/forum.php?mod=viewthread&tid=82921&extra=&page=8#pid750571)供读者复核。判分用的两份答卷是含赛后批注的存留版本。第十九题的晚运及第二十题的解释均未见后续独立结局证明。赛事页面自称论坛，未公布全部参赛人数或具名协会认证。

## 乾网

[2015 年 3 月 10 日发起的原帖存档](https://web.archive.org/web/20160422213416/http://www.qian64.com/thread-21721-1-1.html#pid184512)保留男命出生年月日、时分、出生县、四柱、九题客观答案和前十名成绩。原站旧地址现返回 404。[同年 4 月 11 日转载](https://blog.sina.com.cn/s/blog_5e0779770102vwyp.html)所列分数相同。这里以原帖和主持人批卷为准。

| 名次 | 当期原卷 | 客观题 | 分析题 | 总分与批卷 |
| --- | --- | ---: | ---: | --- |
| 冠军 | [刘晓雅](https://web.archive.org/web/20160422100129/http://www.qian64.com/thread-21721-2-1.html#pid184625) | 5/9，40/72 分 | 7/28 | [47/100](https://web.archive.org/web/20160422200713/http://www.qian64.com/thread-21721-5-1.html#pid192738) |
| 亚军 | [猫爷](https://web.archive.org/web/20160422100347/http://www.qian64.com/thread-21721-3-1.html#pid185473) | 5/9，40/72 分 | 4/28 | [44/100](https://web.archive.org/web/20160422201051/http://www.qian64.com/thread-21721-4-1.html#pid192736) |
| 季军 | [雪圣宝藏](https://web.archive.org/web/20160422201051/http://www.qian64.com/thread-21721-4-1.html#pid191624) | 4/9，32/72 分 | 7/28 | [39/100](https://web.archive.org/web/20160422201051/http://www.qian64.com/thread-21721-4-1.html#pid192732) |

每道单选答对得 8 分，另外两题同时要求作答和分析。[主持人说明](https://web.archive.org/web/20160422102337/http://www.qian64.com/thread-21721-6-1.html#pid192981)指向主帖中用大字号标出的答案。生成盲卷时保留各选项内容，去掉赛后增补的括号反馈和公布答案的颜色、字号。完整比赛冠军得分率是 47%，他在单选部分答对五题，其得分率是 55.6%。

## 在本地重建

在仓库根目录运行。输出目录须尚未存在。术数纵横使用 Python 标准库，乾网解析旧 Discuz 页面需要 beautifulsoup4。

```shell
python scripts/build_shusquare.py --output local/shusquare-2009
python -m pip install beautifulsoup4
python scripts/build_qian64.py --output local/qian64-2015
```

每条命令都会生成独立的八字题包 `bazi-packet.json`，以及 `items.jsonl`、`cases.jsonl`、`subsets.json`、`keys.jsonl` 和 `human-scripts.json`。只有题包发给受试者。两个适配器也可用 `--snapshots` 读取本地原页，文件名见索引。需要在同题上更换术数时，使用项目的建盘命令从 `cases.jsonl` 生成两种盘，保留原题记载的当地出生时间。派生紫微盘的得分单独报告，两场的人类成绩均来自八字赛事。

## 对另外两项来源的复核

**紫微斗数学堂。** [第三期题面](https://www.ziweicn.com/mingpanjiexie/3942.html)及[成绩](https://www.ziweicn.com/mingpanjiexie/3943.html)、[第四期题面](https://www.ziweicn.com/mingpanjiexie/3944.html)及[成绩](https://www.ziweicn.com/mingpanjiexie/3945.html)是课程教学网站发布的活动记录，页面也指向公众号。两期各一例六道单选，前两题各 10 分，后四题各 20 分。组合描述仍属于一个选项。第三期成绩图列有效答卷 162 份，其中 100、90、80 分分别有 1、2、17 人。第四期成绩图三档分别有 3、2、17 人，正文将 80 分写作 14 人，未见该期总人数。两期正文都把 90 分档也写成冠军。[原始成绩图的定位和摘要](../data/sources/ziweicn-lock.json)与两种统计口径分别保留。满分表示六题全中，网页未逐项刊出这四人的答卷。

两张本命盘中均可读到时柱，日柱则被遮去。两期均只显示年柱、月柱和时柱。后续大限和流年图也未补全出生栏。原文无完整公历出生日期和地点，仅凭这些字段无法唯一还原四柱。站方在文章注明转载须标出处并保留链接，页脚也区分了原创与网络资料。第四期盘图清楚标有文墨天机，奖状及部分图片由微信图片服务器提供。本项目不分发原图，也不将文章的转载说明解释为软件截图或证书的开放许可证。

**海口市乾易国学研究院。** [研究院 2022 年刊登的男命](https://www.qy36588.com/news/id/8102/)来自其自述在 2005 年主办的报刊征答，此前收入当年文集。网站自称研究院，活动当时使用东方河洛研究中心名称。文章为事后选刊，列十道开放题、逐题事实反馈及一份获选者的十段作答。页中未列逐题权重、分数、满分人数或全部参加者。按其公布的公历日期和 6 时可以排出四柱，原文未给出生地。答卷可逐项阅读，但没有原评分规则可复算冠军得分；例如宽泛的学历推断与反馈给出的确切学历粒度不同。网站页脚保留所有权利，图文均未附开放许可证。此例保留为定性材料。

**其他查到的八字比赛。** [龙行天下 2014 年春季擂台](https://www.ok2009ok.com/read.php?fid=7&tid=70521&u=)可从检索记录查到版主发题和个人回帖，复查时原站返回 502，未核实主持人宣告的成绩。[独步中原自刊的比赛例题](https://dubuzhongyuan.wordpress.com/2025/12/01/独步中原网上八字比赛例题选（一）/)有三例十二题及答案，未列选手成绩。两项均未计入本页的人类分数。
