# 人类图同题试卷

香港卷用六个有钟时的原命例出 30 道选择题。法国卷用千题 v1.1 的 305 份档案问同一项年龄，题型和共同已知事实沿用原卷。人类图组只增加一张结构化的盘，含两组星体的闸门与爻位、已定义通道与中心、类型和人生角色。[香港原卷和题源](./natal-migration.md) · [计算核对数据](../data/sources/human-design.json)

## 两个计算时点

人格侧取出生时刻。设计侧在出生前查找一个时刻，使太阳的地心视黄经比出生时少 88°。香港六例的实际间隔为 86.87 至 90.68 天，法国 305 例为 86.60 至 92.01 天。两个时点各计算太阳、地球、月亮、南北月交点及水星至冥王星。人类图的“地球”取太阳的对面，南交点取北交点的对面。[Ra Uru Hu 的原文](https://jovianarchive.com/blogs/human-design-basics/introduction-to-the-human-design-system) · [Jovian Archive 原版计算器](https://jovianarchive.com/pages/get-your-human-design-chart)

以热带黄道 302° 作第 41 闸门起点，按人类图轮盘的顺序将一周分成 64 个等宽闸门。每门宽 5.625°，再平分为六爻。一条通道的两端闸门均被激活时，该通道以及两端中心获得定义。定义的荐骨、动力中心与喉中心的连通关系决定类型，显示生产者作为生产者的子类标出。人生角色取人格太阳爻位和设计太阳爻位。地理位置通过出生地法定钟时换算 UTC 参与计算。[Jovian Archive 对轮盘起点的记录](https://jovianarchive.com/blogs/transits-global-cycles/the-rave-new-year-stage-1-and-2) · [myBodyGraph 对通道的说明](https://www.mybodygraph.com/blog/what-are-channels-in-human-design) · [Jovian Archive 术语表](https://jovianarchive.com/pages/human-design-dictionary) · [36 条通道和中心对应表](https://oco.bg/en/human-design/reference?t=profiles)

## 原盘和星历核对

Zen Human Design 公开的 Ra Uru Hu 个人盘印有出生 UTC、设计 UTC 和两侧的 26 个闸门与爻位。按该原件所列 1948 年 4 月 9 日 05:14 UTC 复算，26 项一致，程序得到的设计时点比原盘晚约 18 秒。五条通道、五个已定义中心、显示者类型和 5/1 人生角色均与盘面相符。另取 Obama 与 Biden 合盘原件中各自的行星列核对，两人的 52 个闸门与爻位均一致。这三人的数值来自同一出版方，合盘中央的着色只用于合盘本身。[Ra Uru Hu 原盘](https://www.humandesignsystem.com/archive/charts/HuRaUru.pdf) · [Obama 与 Biden 原件](https://mail.humandesignsystem.com/archive/charts/compositeCharts/ObamaBidenComposite.pdf)

RoxyAPI 的公开核对集以 NASA JPL Horizons 太阳地心视黄经为数值来源，随后按相同的闸门映射规则求出两侧日地的闸门、爻位和人生角色。本实现核对其中 10 例，每例 9 个离散量，90 项一致。10 个设计时点的差异为 4.7 至 38.3 秒，均在该测试预设的 60 秒容差内。五例为实名人物，五例为时区、闸门或爻位边界等测试例。Obama 也在前述原盘中。Horizons 在这里检验天体位置，赛事答题能力另由原题评分。[RoxyAPI 固定版本与参照生成方法](https://github.com/RoxyAPI/astrology-api-benchmark/blob/c2d9c442b9e2057dc34867fb2fe0ae5b7a01ea43/domains/human-design/references.json)

程序使用 Astronomy Engine 2.1.19 计算真黄道与春分点下的地心视黄经，并由地心月球位置和速度求瞬时升交点。第二套计算使用单独安装的 Swiss Ephemeris 2.10.03、Moshier 模式、真交点和独立的太阳黄经求根。香港六盘 156 个闸门与爻位全部一致。法国 305 盘共有 7,930 个待核值，两个星历对其中 7,918 个同时给出相同闸门和爻位。余下 12 项分属 9 盘，其中 11 项只写双方一致的闸门，爻位以问号表示；1 项跨闸门边界，保留空值。两套计算给出的所有名义时刻通道、中心、类型和角色均一致。[计算实现](../src/mingli_paired/bodygraph.py) · [独立星历复核](../scripts/bodygraph_reference.py)

## 出生钟时敏感性

每例先把出生时间前后各移 15 分钟，每 5 分钟重算一次，两套星历均重新求设计时点。香港六例有四例至少一个闸门或爻位改变，六例的类型、人生角色、通道和中心均保持一致。法国 305 例中，176 例至少一项激活位置改变，3 例类型改变，6 例人生角色改变，16 例通道改变，10 例已定义中心改变。

法国档案中有 220 例原件只记整点，另用与记录形式对应的窗口每分钟重算一次。下表中的分钟数用于检验报时误差对盘面的影响。原件中的整点、半点或其他分钟数本身不能给出真实误差区间。

| 档案记载 | 例数 | 敏感性窗口 | 至少一处激活变化 | 类型变化 | 角色变化 | 通道变化 | 中心变化 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 整点 | 220 | ±30 分钟 | 197 | 6 | 14 | 23 | 15 |
| 半点 | 57 | ±15 分钟 | 33 | 0 | 3 | 0 | 0 |
| 其他分钟 | 28 | ±5 分钟 | 4 | 0 | 0 | 0 | 0 |

上述结果按采样的分钟时刻及两星历一致字段汇总。香港组的时区、法国历史法定钟时与千题修订版各自的已验证记录一致。

## 本地重建与试测

项目的香港六盘构建器和法国档案 v1.1 构建器提供源材料，完整题包与逐例诊断写入仓库外的目录。程序逐一校验已登记的输入摘要。用 Python 3.11 在本地环境安装 `astronomy-engine==2.1.19` 与 `pyswisseph==2.10.3.2` ，运行下列命令。

~~~sh
python scripts/build_bodygraph.py --local-root LOCAL --out LOCAL/human-design-v1 --scope all
~~~

香港题包在 `hong-kong/packets/`，法国卷在 `archive/participant/questions.jsonl`。逐例分歧和钟时敏感性记录在 `private/`。单独核对太阳参照时，从上述固定版本将 `data/charts.csv` 和 `domains/human-design/references.json` 保存到同一个本地目录，用下列命令比对。Swiss Ephemeris 的使用及分发须遵循其许可条款。[Swiss Ephemeris 许可](https://www.astro.com/swisseph/swephinfo_e.htm) · [香港及法国题卷构建器](../scripts/build_bodygraph.py)

~~~sh
python scripts/check_bodygraph_horizons.py --references LOCAL/roxy-human-design
~~~

香港 C011 首盘五题已交唯一调度入口试测。交卷时这两组均无已核实的人类图同题真人成绩；模型得分以之后封存的受试原件和判卷结果为准。
## 香港首盘的模型成绩

2026 年 12 月 11 日，阶跃的 `step-5` 在 `max` 档位下完成 C011。模型只收到预排的人类图、各组共有的事实和原赛的五道题，五题均给出有效选项，答对 **1/5**。官方流返回了模型名称、终止标记和完整答卷。独立的六盘计划在首个请求发送前已登记，这五题是其中的第一盘。

同一个 Step 模型在 C011 看紫微盘答对 3/5，看缅甸 Mahabote 答对 3/5，看子平八字和韩国唐四柱均为 0/5。只给共同资料、玛雅历日或爪哇 Weton 时，它分别放弃全部五题。这里反复使用同一个人的五道题，每一组都按五题解释。[八个条件的逐组得分与回执指纹](../data/sources/step-c011-comparison.json) · [跨体系同题设计](systems-and-tests.md)

七政四余的技术补测随后也答对 1/5，两组答对的是不同的题。七政组首次传输中断，人类图组首答完整。[同盘两种答卷的配对成绩](qizheng.md#模型在香港首盘答对几题)
