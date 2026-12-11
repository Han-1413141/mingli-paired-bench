# 千题组合卷：赛事原题与法国档案题（OGD 2 – Birth Certificate、5 – To check）

组合卷从原赛事目录的 716 道题中取出有完整题面和题键的 695 道，再选 305 位已故档案人物，每人问一个有独立记录的事件。正式卷共有 1,000 个可交卷、可评分的不同题号。档案题首次编制，没有同卷真人成绩。人类选手与冠军的成绩按原赛事、原届次和该届计分规则引用。另行开展的正式百题有自己的受试记录、视图和分母。[原题目录](source-catalog.md) · [赛事真人成绩](../data/human/editions.csv)

| v1 档案问题 | 正式题 | 独立校准者 | OGD 2 – Birth Certificate | OGD 5 – To check | 无盘基线恰中 | 无盘平均绝对误差 |
|---|---:|---:|---:|---:|---:|---:|
| 首次民选众议员任期开始时的周岁 | 44 | 22 | 1 | 43 | 4/44 | 7.43 年 |
| 已活到 40 岁者去世时的周岁 | 261 | 96 | 0 | 261 | 12/261 | 8.75 年 |

305 例中 222 条出生时间记为整点，55 条记为半点，28 条记在其他分钟。21 例用独立核过的市镇中心坐标。职业组 44 人均为男性，寿命组有 253 名男性、8 名女性。该卷的数值预测来自固定规则的人口学基线，正式模型作答数为零。组合评分器实测全对照答案为 695 道赛事题、305 道档案题全部命中，空答为零；两次均为程序检查。[本版题数、出生等级、基线结果与指纹](../data/protocols/thousand-exam-v1.json)

## 哪些材料交给受试者

原赛部分包含 650 道文字单选、40 道附原盘原图的单选和 5 道双字段题。香港来源按转写的原题、出生资料及该例已知提示出卷，保留推断出生时辰所需的定盘资料。其他来源沿用已重建的原盘或注明来源的盘面。台湾卷按题图上的实际位置 1–4 作答。五道煮茶题分开填写亲属与干支年。引用原题的统计须保留题键来源，包括香港卷的官方键和二手键。[各来源与准入条件](source-catalog.md) · [台湾题图规则](iszn.md) · [煮茶题规则](other-contests.md)

在档案卷中，受试者看到匿名题号、出生年、性别和问题。寿命题另给定已活到 40 周岁。西洋版附热带黄道整宫盘，印度版附 Lahiri 恒星黄道 D1 整宫盘，无盘版保留相同共同条件。三种版本共享题号、题序和答案。受试者只能领取指定版本及空答题表，在闭卷条件下作答。命盘中的行星位置可被反推为出生日期，这些历史人物也可能已被模型记住。测评对象是给定材料下的答题表现。[盘面算法](../src/mingli_paired/natal_migration.py)

八字版和紫微斗数版也已为同一批 305 人逐人生成。

| 档案版本 | 完整题位 | 与无盘版的对应关系 |
|---|---:|---|
| 八字 | 305 | 共同题号、题意、出生年与性别完全相同，另附八字盘 |
| 紫微斗数 | 305 | 与八字和无盘版逐题对应，另附紫微盘 |

法国出生地点依核定 UT 换算地方平太阳时，两版均保留时辰边界的敏感性记录。[八字和紫微盘重建与核对](archive-chinese.md) · [两版冻结协议](../data/protocols/archive-chinese.json)

原题目录中另有 18 道开放题、1 道暂缺自动规则的多选题、2 道排除题，未占千题名额。档案卷的校准人物和未入选的备用人物同样不占题位。合卷的选择题和双栏题按赛事及届次计分，档案题按事件和出生资料等级给分。不存在跨赛事的冠军总分。

## 出生时刻、身份与事实

Open Gauquelin Database（OGD）提供出生钟时、城市、经纬度、原始采集者编号和来源等级。**2 – Birth Certificate** 表示数据库已关联出生证，证书记载的是当事人申报的时间，历史记录常见整点。**5 – To check** 表示历史转录仍待与正式证明对应。Gauquelin 的 GQID 和 Müller 的 MUID 用于查原表。INSEE 和议会能复核身份、生卒日期或职业事件，均不为出生钟点提供新的证明。排盘分别采用历史时制核查后的 UT 和坐标。遇到独立地理或战时时制证据有缺口的记录予以排除。[OGD 等级定义](https://opengauquelin.org/) · [OGD 原表字段](https://opengauquelin.org/downloads) · [法国历史钟时复核](french-birth-clocks.md)

**议员任期。** 题目问首次经选举取得法国众议员任期的起日，当天已满多少周岁。法国国民议会名册和个人档案给出最早的下院任期，官方生平年表还须与起年相符。先核职业事实，再核出生钟时的历史口径。258 人的任职事实成立，最终有 66 人通过地理和时制核查，其中 1 人为 OGD 2 级，65 人为 5 级。[法国众议员来源及复核](french-deputies.md)

**死亡登记。** 题目问从生日到登记死亡日一共活了多少个完整周年。INSEE 依据市镇上报编制死亡登记，data.gouv.fr 提供汇总文件。本版覆盖截至 2026 年 11 月的登记，共 29,519,963 条。筛选 OGD 有钟时记录的 24,539 行，第一步保留法国本土、年代适合、当地钟时与数据库 UT 相符、姓名与位置齐全的 4,528 行。以完整生日、规范化姓和第一名字、独立性别、出生市镇及行政区匹配。有巴黎等大城市的区号时校对到区。独立核对死亡日、死亡市镇代码和死亡文书编号，对照集中反对再发布清单。4,097 人没有取得符合全部条件的独立登记，其余 431 人各对应唯一登记，同一登记仅对应一人；历史时制与地理复核留下 420 人。这是历史职业人群、已登记死亡且活到 40 岁者的条件样本，不能外推为法国人口寿命估计。[INSEE 官方说明](https://www.insee.fr/fr/information/4190491) · [data.gouv.fr 汇总数据与许可](https://www.data.gouv.fr/datasets/agregation-des-fichiers-des-personnes-decedees)

**去重与校准。** 每人仅凭一个 OGD 人号占一个档案题位。职业和寿命同时满足时保留职业题。剔除同项目先前公布的 4 个具证人物及 2 个已点名示例，并与原赛能还原的 120 个不同公历生日作保守排重。同日即剔除，即使姓名未知。只有原图或身份未披露的旧例无法按姓名作穷尽比对。程序先按人号的固定 SHA-256 分配约五分之一到校准集，再从剩余人员中优先选职业事实，按 OGD 等级及固定哈希顺序补足寿命题。校准者不会在另一事件里进入正式卷。[排重摘要](../data/sources/archive-prior-exclusions.json) · [抽题和人口学基线程序](../scripts/build_archive_exam.py)

## 整数题的评分

答题表每行填写一个 JSON 整数，单位是已满周岁，允许范围 0–130。空缺、弃答和越界分别记录，准确率与误差不超过 1 年、5 年的比例均以全部题数作分母。平均绝对误差、中位绝对误差按有效整数计算，同时给出覆盖率。每种事件、每个 OGD 等级分别报告。独立无钟时基线只用校准者的事件年龄、性别和出生年代，寿命以 40 岁为共同已知年龄预测余寿，再加回 40 岁。依次使用同年代同性别、同年代、同性别、总体的中位数，前三步要求至少 5 名校准者，半岁进一。未来模型、其他预测方法和该基线使用同一道题、一份题键。[分层评分器](../scripts/score_archive_exam.py)

## 本地重建

原赛题文、图像、逐人正式档案、试卷和答案均保存在仓库外。只向受试者开放组合卷目录中的 `participant/`。该目录包含可交卷题面、题图、作答说明及空答题表。研究者持有独立的 `judge/`、题位索引和文件指纹。原问题、图像和传记继承各来源使用条款。OGD 的数据库数据采用 CC BY-SA 4.0，INSEE 汇总文件采用 Licence Ouverte 2.0。重新公布与死亡登记相关的材料时应按 INSEE 当期反对清单排除对应登记。[OGD 许可](https://opengauquelin.org/about) · [法国议会网站条款](https://www.assemblee-nationale.fr/dyn/info-site) · [INSEE 再发布规则](https://www.insee.fr/fr/information/4190491)

1. 按[原题目录](source-catalog.md)准备十个来源批次和仓库外的 `joined-index.json`。按[数据快照](../data/sources/archive-integer-sources.json)下载 OGD 两份压缩包、INSEE 汇总 Parquet 和反对清单。规定文件名见快照。汇总 Parquet 的下载地址会随更新返回新内容。逐人证据保留所属的原始登记文件版本，可据[67 份 INSEE 定年文件索引](../data/sources/insee-register-files-202612.json)追溯；换用新版快照需另定版本。
2. 在带有 `pyarrow==24.0.0`、`tzdata==2025.3` 的环境运行 `python scripts/match_french_deaths.py SOURCES DEATHS/candidates-private.jsonl`。程序按批读取 Parquet，只保存严格匹配的少量记录。按[议会资料重建说明](french-deputies.md)生成 `CAREER/elected.private.jsonl`、个人档案指纹与民事资料性别旁表。按[法国历史钟时规约](french-birth-clocks.md)为两组生成 `CLOCKS/`。
3. 在安装项目及 `migration` 可选依赖的环境下从仓库根目录执行下列命令；将大写路径换成自己的仓库外目录。生成器写入新目录，现有冻结卷永久保留。参与者也可以只领取档案卷相应体系的题面。

```sh
python scripts/build_archive_exam.py --deaths DEATHS/candidates-private.jsonl --careers CAREER/elected.private.jsonl --career-sex CAREER/elected-sex.private.jsonl --local-root LOCAL --catalog-spec data/sources/catalog-spec.json --clock-dir CLOCKS --exclusions data/sources/archive-prior-exclusions.json --count 305 --out ARCHIVE
python scripts/build_thousand_exam.py build --root LOCAL --spec data/sources/catalog-spec.json --index LOCAL/catalog/joined-index.json --archive ARCHIVE --track western --out EXAM
python scripts/build_thousand_exam.py score --bundle EXAM --answers ANSWERS.jsonl --out RESULT.json
python scripts/score_archive_exam.py --key ARCHIVE/judge/key.jsonl --answers ARCHIVE/baseline/no-clock-answers.jsonl
```
