# 千题组合卷 v1.1：三类职业事件、寿命与赛事原题

v1.1 有 1,000 道可直接交卷并给分的题。695 道赛事原题照旧，305 道档案题中有 100 道问职业事件，205 道问已活到 40 岁者去世时的周岁。每人只占一个档案题位。档案卷没有同卷真人成绩。公开快照记录模型作答为零。[题位、来源指纹与评分记录](../data/protocols/thousand-exam-v1.1.json) · [原赛事计分与参赛者成绩](source-catalog.md)

| 档案事件 | 正式题 | 独立校准者 | OGD 2 – Birth Certificate | OGD 5 – To check | 无钟时基线恰中 | 基线平均绝对误差 |
|---|---:|---:|---:|---:|---:|---:|
| 首次民选众议员任期开始 | 44 | 22 | 1 | 43 | 4/44 | 7.43 年 |
| 当选法兰西学术院院士 | 27 | 9 | 0 | 27 | 0/27 | 10.26 年 |
| 首次代表法国在夏奥会田径项目实际出赛 | 29 | 5 | 0 | 29 | 5/29 | 2.86 年 |
| 已活到 40 岁者的登记死亡年龄 | 205 | 92 | 0 | 205 | 8/205 | 8.74 年 |

档案题全部填已满周岁的整数。校准者共 128 位，均与正式题人物分开。两版共用同一按人物分组的原则，v1 已进入试卷的人同样不会进入修订版校准集。职业人群各自的入选年龄分布不同，尤其体育组年龄较集中。表中无钟时预测只使用性别、出生年代与同事件校准样本的中位数。5 位运动员构成的校准集是这一组的实际样本量。[基线算法](../scripts/build_archive_exam.py) · [评分程序](../scripts/score_archive_exam.py)

两版之间有 944 道题的题号、题面和题键完全相同，包括原有全部 695 道赛事题。跨版本同题配对的分母是 **944**。其余 56 道使用新的 `ARCH11-` 题号，12 人保留同一人、改问有记录的职业事件，44 道换为具有职业记录的其他人物。以任一版为分母时均为 1,000 题。[首次冻结版](thousand-archive.md)

逐行对照表以“版本和题号”标记两侧的题目，并分别保存规范化题面、题键的 SHA-256。每对记录注明“未变”“同人换事件”或“更换人物”，仅“未变”进入同题配对。千行记录存于研究者目录，整表 SHA-256 为 `8dd2d1209a71ac97c73cf9115327d9fd3eacb392fa334a8f66d94664aa1a469c`。[对照表生成器](../scripts/build_archive_revision_map.py) · [机器可读汇总及指纹](../data/protocols/thousand-exam-v1.1.json)

## 新职业事实来自哪里

**法国院士。** 法兰西学术院按 40 席列任职者，席位表与官方个人传记可查选举日期。取选举日与公历生日计算周岁。两份资料匹配的 88 人中，地理与钟时核查通过 39 人，其余 49 人因早期钟时或市镇证据不足退出。已在议会组或其校准集出现的同人以议会事件为先。新题按同人全局分组后取 27 题。[法兰西学术院席位名录](https://www.academie-francaise.fr/les-immortels/les-quarante-aujourdhui) · [历史时制与地理核查](../data/protocols/french-event-birth-clocks.json)

**奥运田径。** 法国田径协会成绩汇编按届次列出运动员与项目结果。再与 Olympedia 的人物参赛履历和该届田径赛期交叉核查，取首次实际出场的一届。个人赛日不精确时，须在田径赛程首日和末日都算出同一周岁，才可出题。34 人均通过出生地点和时制核查，其中 5 人在校准集。Olympedia 由奥运史研究者维护，与法国田径协会的官方成绩汇编分别注明。[法国田径协会历届成绩原件](https://www.athle.fr/pdf/JO_historique.pdf) · [Olympedia 一届田径赛期示例](https://www.olympedia.org/editions/14/sports/ATH)

新增职业事件的名册、传记、逐届成绩原件定位与重建命令见[职业事件来源说明](archive-career-events.md)和[来源锁](../data/sources/archive-career-events.json)。

## 出生时刻与本地重建

两类新职业事件的入选人均为 OGD 5 级，出生钟时来自仍待出生证核对的历史转录。305 位档案人物中有 1 位 OGD 2 级，304 位 OGD 5 级，220 个整点、57 个半点、28 个其他分钟。304 人出生于法国，1 人出生于比利时。历史钟时、地理和事实各有来源，事件日期精确与否不改变出生等级。[OGD 定义](https://opengauquelin.org/) · [各时制、坐标与档案 SHA-256](../data/protocols/french-event-birth-clocks.json)

本版已生成西洋、印度、八字、紫微和无盘五份对应的 305 题档案卷。八字与紫微去掉盘面后逐题等同本版无盘卷；两者在未改变的 249 道档案题上也分别与 v1 相同。八字卷 SHA-256 为 `fe92ba1a662231db4bf614a3c6b90193646b37496a746adb93c1b8680dc11532`，紫微卷为 `5ba354d373a0564be4848d9f084aaee7302e391610327fe8641c0b527cfa7a54`。[八字和紫微生成方法](archive-chinese.md)

先按 v1 说明生成 `ARCHIVE_V1`。下列命令使用仓库外的冻结文件。学术院和奥运的两份事件文件、性别旁表及其指纹需与数据卡一致。历史钟时核查输出目录分别设为 `ACADEMY_CLOCK`、`ATHLETICS_CLOCK`。生成修订版时保留 v1 原件，参与者从新卷 `EXAM_11/participant/` 领取题面与空答题表。[抽题与替换规则](../scripts/revise_archive_events.py) · [增量钟时程序](../scripts/check_french_event_clocks.py)

```sh
python scripts/revise_archive_events.py --parent ARCHIVE_V1 --local-root LOCAL --catalog-spec data/sources/catalog-spec.json --exclusions data/sources/archive-prior-exclusions.json --academie EVENTS/academie-elections.private.jsonl --academie-sex EVENTS/academie-sex.private.jsonl --academie-clock ACADEMY_CLOCK --athletics EVENTS/athletics-first-games.private.jsonl --athletics-sex EVENTS/athletics-sex.private.jsonl --athletics-clock ATHLETICS_CLOCK --out ARCHIVE_11
python scripts/build_thousand_exam.py build --root LOCAL --spec data/sources/catalog-spec.json --index LOCAL/catalog/joined-index.json --archive ARCHIVE_11 --track western --out EXAM_11
python scripts/build_thousand_exam.py score --bundle EXAM_11 --answers ANSWERS.jsonl --out RESULT.json
python scripts/build_archive_revision_map.py --old-exam EXAM_V1 --new-exam EXAM_11 --old-archive ARCHIVE_V1 --new-archive ARCHIVE_11 --out CONCORDANCE
```
## 已经查到出生登记原页的案例

冻结试卷后，我们从原库 304 位待核出生证明的人物中选取了 5 位能在巴黎市档案馆定位到民事登记原页的人物。5 份原件所记的出生日期和小时均与转录相符。原件都只写到小时，另记的申报日期晚于生日 1 至 3 天。其他 299 位尚未经过这项原页核对。[查阅范围和原件记录](birth-certificate-pilot.md)
