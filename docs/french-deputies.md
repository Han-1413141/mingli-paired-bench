# 法国众议员首次任职年龄的历史档案

法国国民议会的 Sycomore 历史档案与 Open Gauquelin Database（OGD）的出生资料可对应出 **258 位已故议员**。他们首次经选举出任法国第三共和国众议员的年份介于 1876 至 1936 年。历史年龄题的参考答案取第一次任期正式开始当天已满的周岁。出生日期取自出生资料，任期起日取自议会个人档案。1875 年宪法规定众议院由选民选出，当时席位出现空缺按选举规则补选。[议会历史数据库](https://www2.assemblee-nationale.fr/sycomore/recherche) · [1875 年宪法说明](https://www.assemblee-nationale.fr/dyn/histoire-et-patrimoine/troisieme-republique/trois-lois-constitutionnelles-instituent-la-troisieme-republique) · [议会汇编的历次选举法原文](https://www.assemblee-nationale.fr/histoire/suffrage_universel/tab_synoptique.pdf) · [1919 年选举法第 16 条](https://fr.wikisource.org/wiki/Loi_du_12_juillet_1919)

旧法国档案年龄题已从正式题库撤出。以下保留身份、事件来源与历史基线。[现行命理主卷](china-time.md)

## 如何确认首次任期

程序查阅 1846 至 2012 年间的 42 届名册，以姓、第一名字和完整出生日期在两库中唯一对应，核对个人页所载的出生市镇和生卒日期。先查早期名册，再取个人档案中最早的下院任期，并要求同页议员生平词典的职务年表给出相同的起始年。年龄按本人实际任期起日计算；补选胜出者可能在一届中途进入议会。跨史料的独立性来自出生资料与议会档案。任期表与生平词典同由议会提供。[最早纳入的名册](https://www2.assemblee-nationale.fr/sycomore/liste/19) · [第三共和国最后一届众议院名册](https://www2.assemblee-nationale.fr/sycomore/liste/42) · [议会档案检索说明](https://www.assemblee-nationale.fr/histoire/documents_consultables.asp)

冻结快照中，两库有 871 人通过身份匹配。332 人缺当时要求的排盘字段，233 人的首个任期属于当时的选举制度范围以外，34 人成年时早于名册覆盖期，13 人的出生市镇写法无法确认一致，1 人的传记时间线未能核合。余下 258 人各有一条可核对的职业事件。

## 出生时刻与历史筛选

258 人均有 Gauquelin 或 Müller 历史档号。OGD 将其中 257 人列为 5 级（*To check*，出生时刻尚待核对出生证），将 1 人列为 2 级（关联出生证）。257 条历史转录里有 247 条记在整点或半点。民时与世界时相符可以核验换算，原记录的精度仍取决于登记方式。法国在 1891 年以前各地采用的地方时，以及边境地区管辖变化，都会影响出生盘。按本项目另行核实的法国地方时和行政市镇口径，258 人中有 **66 人**的时制与坐标足以用于排盘，其中 1 人为 OGD 2 级、65 人为 5 级。66 人中有 54 条出生记录为整点、8 条为半点，另有 4 条记录到其他分钟。此前的试卷也按题目去重等条件选人。[OGD 对资料等级的定义](https://opengauquelin.org/) · [OGD 字段与历史档号](https://opengauquelin.org/downloads) · [1891 年法国统一时间法原刊](https://gallica.bnf.fr/ark:/12148/bpt6k64415343/f1) · [1911 年法国时间法](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000868660)

## 历史档案复核与基线

安装可选依赖 `pip install -e ".[sources]"`。从 OGD 下载 timed data 的 ISO 压缩包 `ogdb-time.csv.zip` 及 `ogdb-pg-dump.zip`，放进仓库外的 `../private`。下列命令从议会读取名册和入选候选人的个人页，把身份、来源、任期和题键保存在本机。已有完整缓存时可在第一条命令末尾加上 `--offline`。[OGD 官方下载页](https://opengauquelin.org/downloads)

```console
python scripts/build_french_deputies.py build --timed ../private/ogdb-time.csv.zip --postgres ../private/ogdb-pg-dump.zip --cache ../private/sycomore --output ../private/elected.jsonl --lock ../private/elected-sources.json
python scripts/build_french_deputies.py baseline --pool ../private/elected.jsonl
python scripts/build_french_deputies.py sex --pool ../private/elected.jsonl --cache ../private/sycomore --output ../private/elected-sex.jsonl
```

排盘需要性别字段时，第三条命令校验个人页指纹，从民事栏分别读取出生词尾（Né / Née）和死亡词尾（Décédé / Décédée），并核对两项日期。两处一致才登记，缺失或冲突则留空。冻结版 258 人的两处均使用阳性形式。

冻结版的 ISO 压缩包 SHA-256 是 `c7cb47823a942a057f953416d2faa24afe6703762d6179221c4a3f2fd78402c3`，数据库压缩包是 `b9a90c6bfc5856a05305360e8faa7d67ca71f001a9ae5ab4efd79df81dc0d01c`。程序将每条个人档案的 URL、首次任期起始年和周岁组成三元组，排序后以紧凑 JSON 编码计算整卷 SHA-256。该值为 `35b8c4e5c1d1fb96be76d8f5adea236a09d4fa7e32696bd63d967c41962f1774`。本地来源清单另存快照中各文件的指纹，适用于核对后来更新的档案。

无盘基线只知道出生年代。按人物编号的 SHA-256 确定五折，在其余四折中取同一出生十年人群的首任年龄中位数；人数不足 5 时用训练折总体中位数，偶数样本取两个中位数中较小者。258 人均有足够的同年代训练样本。平均绝对误差 **6.22 年**，准确到周岁 **12/258**，误差不超过五年 **137/258**。这是已当选者群体内的年龄预测。[合卷评分程序](../scripts/score_archive_exam.py)

旧评测曾向受试者提供匿名题号、预排出生盘及询问首任年龄的统一题面。含人名和完整生日的 OGD 编号、履历、来源网址、档案年份和答案保存在本地。

## 来源和使用条件

历史出生资料归功于 Michel 与 Françoise Gauquelin、Arno Müller 等采集者，Thierry Graff 维护 OGD。OGD 首页说明数据采用 Creative Commons 许可，许可页列有 CC BY-SA 4.0。法国国民议会提供 Sycomore 名册和历史档案，其网站对文档复制的免费传播、完整性、署名和原始链接有明确条件，并限制商业或广告用途。公开仓库提供重建程序与统计，完整传记、网页、出生资料与逐人题键由读者在本地重建。议会开放数据网站另行授权的数据集有自己的年代范围。[OGD 归属与说明](https://opengauquelin.org/) · [OGD 许可页](https://opengauquelin.org/about) · [法国国民议会使用条件](https://www.assemblee-nationale.fr/dyn/info-site) · [法国国民议会开放数据目录](https://data.assemblee-nationale.fr/acteurs/historique-des-deputes)
