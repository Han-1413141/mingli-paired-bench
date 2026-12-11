# 玛雅 260 日历法的日期对照

这份材料以出生地记录的公历日期为输入，输出一个 1–13 的日数和同一天的两个名称。尤卡坦玛雅语称这套历法为 Tzolk’in，基切语称为 Chol Q’ij。两种写法属于同一日期，只算一次。本项目已用 6 个有出处的日期核对算法，并为香港原赛 6 例 30 题生成同题材料。完整生日、题文、盘面和答案保存在公开仓库之外。

## 怎样换算

史密森尼美国印第安人国家博物馆将 2012 年 12 月 21 日对应为 **4 Ajaw**。博物馆的[历法说明](https://maya.nmai.si.edu/calendar/calendar-system)和[双语日名表 2](https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf#page=5)给出 13 个数与 20 个日名各自逐日循环的规则。从该日期向前或向后移动若干公历日，让数字和日名各自移动相同的步数，260 天后回到同一配对。例如 2000 年 1 月 1 日为 11 Ik’，基切语名为 Iq’。

采用 Goodman–Martínez–Thompson 年代对应法的 584283 版本。这个数把长纪历的日数换成儒略日编号，对应的长纪历起点是推算格里高利历的公元前 3114 年 8 月 11 日。[Kennett 等对蒂卡尔木楣的研究](https://www.nature.com/articles/srep01597)给出了这个历元的定义及放射性碳年代证据。程序直接以 2012 年的已知日期计算天数差，只接受 Python 可表示的公元 1–9999 年格里高利历日期，不解析儒略历史料或公元前年份。

## 日落与民用日期

日名在什么时刻变更需要注明地区与记录方式。危地马拉文化和体育部出版的[历法研究，第 46–47 页](https://www.sicultura.gob.gt/wp-content/uploads/2021/06/Armonizacion-de-los-Calendarios-Mayas-1.pdf#page=46)讨论了 Ixil 和 Jakaltek/Popti’ 地区日落后启用新日名的记录。例如 1939 年 11 月 26 日白天为 4 B’atz’，当晚的记录为下一日 5 E。对于部分高地地区，历史上的实际交界也有不同观察，见 [Thompson 对多处田野记录的比较](https://www.mesoweb.com/publications/Thompson/Thompson1950-text.pdf#page=194)。

研究输入统一采用出生地的民用年月日，整张公历日期使用同一日名。香港的晚间个案保持香港原题所印日期。程序不把出生时刻换算到危地马拉，也不据此指认某个社群会如何给该人定日；要研究特定社群的仪式日，须另有该地规则和出生时段。本次比较没有引入 Haab’、长纪历刻写、星盘或自行编写的日名断语。

| 公历日期 | 资料所记 | 核对依据 |
| --- | --- | --- |
| 1939-11-26 | 4 B’atz’（白天） | [危地马拉历法研究](https://www.sicultura.gob.gt/wp-content/uploads/2021/06/Armonizacion-de-los-Calendarios-Mayas-1.pdf#page=46)，并记当晚的下一日 |
| 1940-11-25 | 5 Ajmaq（白天） | [同书，第 46–47 页](https://www.sicultura.gob.gt/wp-content/uploads/2021/06/Armonizacion-de-los-Calendarios-Mayas-1.pdf#page=46)，并记当晚为 6 No’j |
| 1977-03-02 | 4 Iq’ | [同书关于历轮的例子](https://www.sicultura.gob.gt/wp-content/uploads/2021/06/Armonizacion-de-los-Calendarios-Mayas-1.pdf) |
| 2000-01-01 | 11 Ik’ | [史密森尼历法说明](https://maya.nmai.si.edu/calendar/calendar-system) |
| 2012-12-21 | 4 Ajaw | [史密森尼历法说明](https://maya.nmai.si.edu/calendar/calendar-system)，也是本算法锚点 |
| 2025-01-18 | 8 B’atz’ | [危地马拉通讯社当届仪式报道](https://admin.nuevo.agn.gt/pueblos-originarios-celebran-el-waqxaqib-batz-el-ano-nuevo-maya/)，包括守历人 Ángel Zapeta 的说明 |

以上是 6 个日期，来自 3 个来源，其中 5 个位于锚点之外。仪式有确切日期，是对当代使用的交叉核对。Zunil 的 [Komon Tohil 守历人团体](https://maya.nmai.si.edu/sites/default/files/resources/Significado%20de%20los%20dias%20del%20calendario%20sagrado%20maya.pdf)另有各日意义的第一手说明。在宗教实践中，守历人主持仪式并解释日名。这些资料没有给出香港赛事的实际答卷或参赛成绩，也没有给出由一个日名推算特定人某项经历的经验准确率。此处只交付记录日期的可复现方法及配对材料，没有运行模型或真人测试。

## 本地运行

```shell
python -m mingli_paired.maya_calendar convert 2000-01-01
python -m mingli_paired.maya_calendar validate
python -m mingli_paired.maya_calendar prepare-hkg --root ../mingli-local/natal-migration-v1 --out ../mingli-local/migration/maya/hkg
```

[登记文件](../data/protocols/maya-calendar.json)列出对照日期、原题号及输入文件摘要。1.1 版核对每个命例所用的无盘题包和当地公历日期，两项合并为全组摘要。香港原冻结包与公开手册重建包的该摘要相同；手册中其他术数的说明变动不影响本轨。香港版以迁移实验已冻结的无盘材料为底稿，只替换 `chart`，因此保留原题、选项顺序、参考年、性别和两轨共有的背景。盘面只给 `coefficient`、`day_name_yucatec`、`day_name_kiche` 和版本。每个命例为一份题包。同一天的出生者会得同一日名和日数，跨 260 天也会重复。

另外，[四个有档案来源的真实案例](../data/sources/documented-cases.json)也分别生成了同一规格的历法字段。该组沿用原有四道匿名奖项事实题，受试者只见命例号、题目和玛雅日期字段，不提供姓名、性别、出生年或获奖记录。这是独立的四例演示，不并入香港 30 题成绩。两组均未派发。可用下列命令从本地来源重建。

```shell
python -m mingli_paired.maya_calendar prepare-documented --root ../mingli-local/migration/documented --out ../mingli-local/migration/maya/documented
```
