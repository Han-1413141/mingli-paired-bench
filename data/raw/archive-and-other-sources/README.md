# 千题卷 v1.1 的档案观测与其他赛事原始资料

本目录提供 305 道档案题的整数答案和 97 道赛事题的计分数据。题号和题位取自同一份千题冻结卷。文件含答案，适合复算成绩；盲测时只向受试者提供单独的答题卷。

| 文件 | 内容 |
| --- | --- |
| [档案观测](archive-observations.jsonl) | 每题一行，含正式题号、题面、事件、实际周岁、出生资料等级，以及对应原始出生记录和研究证据的指纹 |
| [档案原始评分文件](originals/archive-research-key-v1.1.jsonl) | 本项目冻结时使用的全部 305 行评分键，原始字节未改。字段为 `item_id`、`stratum`、`ogd_birth_grade`、`answer` |
| [赛事事实与评分键](contest-observations.jsonl) | 紫微斗数学堂 52 题、台湾国际紫微学会 40 题、煮茶论命 5 题。每条含原题号和计分字段；11 道学堂题另附原题转录及选项 |
| [未进入千题卷的 11 题](contest-outside-v1.1.jsonl) | 乾易 2005 年原卷 10 道开放题、紫微斗数学堂 2025 年 1 道重复选项字母的歧义题 |
| [来源文件](source-files.json) | 74 份冻结输入的本地相对路径、字节数和 SHA-256。有公开原件的条目附原始网址 |
| [原件与截取位置](originals-manifest.json) | 区分上游原始文件、原始字节节选和本项目生成的评分文件，列出指纹、署名、原始文件位置 |

## 305 道档案题

每位已故档案人物对应一道题。答案是事件发生时已满的周岁。举例说，`ARCH-0001` 的研究原始评分键是 90，来源为 1993 年 INSEE 死亡登记；出生时刻在 OGD 标为 5 级。死亡登记的证据和出生时刻的等级分别记录。

| 要预测的事件 | 题数 | 事件证据和取回入口 |
| --- | ---: | --- |
| 已活到 40 岁者的登记死亡年龄 | 205 | 法国民政登记，由 Insee 发布。[data.gouv.fr 汇总数据](https://www.data.gouv.fr/datasets/agregation-des-fichiers-des-personnes-decedees)采用 2026 年 12 月 9 日快照。按每行 `register_file` 到[原始登记文件表](../../sources/insee-register-files-202612.json)找对应下载地址和发布方校验值。 |
| 首个民选众议员任期开始时的年龄 | 44 | 法国国民议会 [Sycomore](https://www2.assemblee-nationale.fr/sycomore/recherche) 的历届名册和个人档案。用首个符合条件的任期起日计算。[本地取回与核验方法](../../../docs/french-deputies.md) |
| 当选法兰西学术院院士时的年龄 | 27 | [学术院历任席位](https://www.academie-francaise.fr/les-immortels/les-quarante-aujourdhui)的选举日与个人传记交叉核对。[输入文件和批次指纹](../../sources/archive-career-events.json) |
| 首次代表法国在夏奥会田径正式比赛实际出赛时的年龄 | 29 | [法国田径协会历届成绩](https://www.athle.fr/pdf/JO_historique.pdf)和 [Olympedia](https://www.olympedia.org/) 出场记录。个人赛日未明确时，仅当该届田径赛程首末两天对应同一周岁才入题。[取回与年龄计算方法](../../../docs/archive-career-events.md) |

四组共用 [Open Gauquelin Database 的出生档案](https://opengauquelin.org/downloads)，按 [OGD 导出文件、INSEE 及议会资料版本](../../sources/archive-integer-sources.json)定位。305 条中，1 条的 `ogd_birth_grade` 为 2（Birth Certificate，已关联出生证），304 条为 5（To check，历史钟时有待核对出生证）。研究证据中分别核对历史钟时换算与地理位置，不据此提高 OGD 原有证据等级。档案的独立校准样本未收入这 305 行。

`form_position` 是 v1.1 中从 1 开始的题位。遇到 `ARCH11-` 新编号，`supersedes` 显示旧版被替换的题号。同人换事件也会取得新题号。`observed_age_completed_years` 与原始评分文件的 `answer` 一致。`ogd_csv_row_sha256` 取自压缩包内 CSV 的原始行字节，包含行尾。两列 `research_*_row_sha256` 同样包含行尾，分别对应研究者目录中的 `archive-integers-v1.1/judge/evidence.jsonl` 和 `judge/key.jsonl`。原始行指纹可以被已有档案者匹配，请勿将这些数据当作不可重识别的匿名数据。

死亡组的 `register_checksum` 是发布方对整个年度或月度登记文件给出的算法和值；其余三组的 `event_source_hashes` 保存冻结证据中已有的个人档案、名册、赛程或传记行指纹。议会、学术院和体育组的详细履历留在本地。`event_source_hashes` 保留的字段名与相应冻结证据相同。

## 97 道赛事题与 11 道卷外题

| 赛事和材料 | 入卷 | 本分册提供的逐题资料 | 原件与使用条件 |
| --- | ---: | --- | --- |
| 紫微斗数学堂书面公布答案的七期 | 40 | 原题号、选项数、原赛题权、可接受字母、题页与答案页。2025 第一期第 4 题的两个选项都印作 A，另列卷外，不指定唯一键 | [官网题页与书面答案索引](../../sources/ziweicn-lock.json)。学堂原创文章允许转载时注明出处并保留本页链接，本目录转载的文字逐行附学堂名称和原页网址。不附第三方排盘截图、证书或参赛者名单 |
| 紫微斗数学堂 2022 年第一、二期录像卷 | 12 | 按原问卷编号，第一期第 2 至 7 题、第二期第 1 至 6 题。附字母键及讲解起止秒数，原赛题权为空 | [主办方原视频与分段表](../../sources/ziweicn-lectures.json)。题文来源为学堂网页，答案为本项目对主办方录像的转录；原视频在主办方网站取回 |
| 台湾国际紫微学会第二届（2023） | 40 | 每题给出正确选项的位置 1–4、题图页号对应文件、题面框与答案行框。第 39 题原图选项重复印为 B，照原位置评分 | [学会发布的图像卷、原图链接和指纹](../../sources/iszn-evidence.json)。题图和榜单未见整卷再分发授权，保留在学会或读者本地。[按原图离线重建](../../../docs/iszn.md) |
| 西祠胡同煮茶论命第一期（2002） | 5 | 每题分别公开亲属和干支年两个事实字段，严格计分为 5 分和 15 分。原赛存在酌加分析分，原赛人分另列 | [主持人与选手原帖存档](https://zhucha.org/content/176.html)及[当届原分和使用说明](../../sources/other-contests.json)。原站要求转载先联系并注明出处，本分册只公开事实字段，原帖正文及私人答卷未附 |
| 海口市乾易国学研究院 2005 年书信赛 | 0 | 另列 10 道原题编号，各题均有反馈及一份入选作答，数值分与评分规则未公布 | [主办方重刊](https://www.qy36588.com/news/id/8102/)保留权利，本分册不附原题和入选答卷。原文、文件指纹、取回方法见[独立赛事说明](../../../docs/additional-sources.md) |

`question_file`、`answer_file` 在 [source-files.json](source-files.json) 中直接对应原网址与快照指纹。台湾卷的坐标沿用原件像素，顺序为左、上、右、下，框的右端与下端不计入。台湾的 `accepted` 是选项位置，学堂的 `accepted` 是字母。煮茶的 `fields` 是标准答案，`field_weights` 是每个字段的分值。`weight: null` 表示原赛未给逐题权重。学堂转录选取教育、工作等 11 道题并保留原文字词和选项顺序，其余题提供计分事实。各来源数据按各自的原赛计分方法使用，不跨赛事加总真人成绩。

## 原始字节与许可

- [OGD 数据库统计原文](originals/ogd-db-stats.sql)是 OGD PostgreSQL 导出中完整的 `COPY public.stats` 段，含总体人数、出生钟时记录数和分布。它来自整个出生数据库，未筛为本卷人数。OGD 由 Thierry Graff 维护，历史资料采集者包括 Michel Gauquelin、Françoise Gauquelin 与 Arno Müller。统计段未改写；公开事实表对出生等级、校时和人物关联作了选择与脱敏。OGD 部分继续遵守 [OGD 许可说明](https://opengauquelin.org/about)和 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。
- [法国死亡汇总资料的官方字段表](originals/insee-description-des-champs.csv)是 data.gouv.fr 随 Insee 汇总数据发布的 861 字节完整文件，沿用上游编码和行尾。原版 [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) 适用于该份数据。字段表不含个人记录。
- [紫微斗数学堂原题 HTML 节选](originals/ziweicn-2022-09-q02.htmlfrag)逐字节摘自[2022 年第九期原题第 2 题](https://www.ziweicn.com/mingpanjiexie/3970.html)，保留原标记、三个选项及原行尾，没有图像和出生资料。原文署名、出处和条款以该页为准。研究事实表内的同题文字经过转录。
- [305 题原始评分键](originals/archive-research-key-v1.1.jsonl)出自项目评分侧，文件 SHA-256 为 `82f07a00df1adfefddd04d2ee6aff5942c6d461409967e3f2020d72ad8f78e37`。其余研究事实表是从冻结卷选取字段形成的 JSONL。出生档原行、民事档案个案、议会和学术院传记、田协成绩册全文均未装入分册。议会文档复制遵守[法国国民议会使用条款](https://www.assemblee-nationale.fr/dyn/info-site)。学术院、法国田协及 Olympedia 的材料在此只发布事件年龄等事实，并按各自网站的条件查阅原件。

## 在本地重建

使用 Python 3.11 或更新版本。在仓库根目录运行下列命令，将 `--local-root` 指向按[千题卷 v1.1 的说明](../../../docs/thousand-archive-v1.1.md)整理的仓外冻结目录。输出目录可以另选。此次导出核对正式评分键和档案事件年龄、OGD 原始 CSV 行、两份冻结题号集合、各卷题数，以及有公开指纹的输入文件。

```shell
python data/raw/archive-and-other-sources/rebuild.py --local-root ../mingli-paired-bench-local --out ../verify-archive-and-other-sources
```

如只需评分，可直接读取仓内 JSONL，不需要下载人物档案或安装第三方包。JSONL 采用 UTF-8，每行是一条记录。
