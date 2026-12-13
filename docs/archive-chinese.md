# 法国出生档案的八字与紫微斗数复算

法国档案年龄题的两个版本均已退役。其八字与紫微算法、钟点敏感性记录和冻结盘面指纹留作历史复核。现行正式基准使用出生时辰明确、题面和答案可回到原始出处核对的赛事题。见[中国时辰赛事卷](china-time.md)。

## 同一出生瞬间如何换算

程序以档案核定的历史世界时（UT）为起点，检查原始民用日期与钟点、采用的法定或地方时差和核定 UT 能否互相还原。统一时制以前按市镇史料处理，巴黎平时的时差为 9 分 21 秒。实行夏令时的日期由档案时制表处理一次。排盘使用该档案经法国行政市镇坐标核对后的经纬度。每条排盘记录保留采用的时制、坐标来源及原钟面的整点、半点或其他分钟标记。[法国历史出生钟点的核验方法](french-birth-clocks.md)

v1.1 有一人出生于比利时布鲁塞尔，当时当地法定时间为格林尼治平时。该例用比利时时制核定 UT，用 IANA 的布鲁塞尔城市参考点（东经 4°20′、北纬 50°50′）取地方平太阳时，地点精度为城市级。[比利时时制和坐标核验](french-birth-clocks.md)

历史复算以**出生地地方平太阳时**定日、时。每度东经在 UT 上加 4 分钟，每度西经减 4 分钟。另用 Astronomy Engine 计算当地太阳时角，将太阳过当地子午线定为真太阳时正午，逐人记录改用真太阳时是否换时辰、是否跨晚子时的换日界线。另将记录钟点分别前后移动 15 分钟，统计两端是否落在不同时辰或排盘日期。这是统一的钟点敏感性检查，档案未给出的出生分钟误差仍属未知。[美国海军天文台的均时差说明](https://aa.usno.navy.mil/faq/eqtime) · [Astronomy Engine 的太阳时角算法](https://pypi.org/project/astronomy-engine/2.1.19/)

**八字。** 立春交节换年，十二节交节换月。出生瞬间先换算为节气表使用的固定东八区时刻，比较交节先后。日柱和时柱使用出生地平太阳时，23 时起算次日。阳男阴女顺排，阴男阳女逆排，按出生瞬间至顺行下一节或逆行上一节的分钟差折算起运（4,320 分钟折一年）。从出生地平太阳日期加起运时长，取首次交运的公历年，起岁以该年减出生地平太阳历年加一。盘面给出八步大运的起岁和起年。2024 年 2 月 4 日立春的香港天文台年历值为香港时间 16 时 27 分；巴黎的合成算例在 UT 08:26 和 08:28 跨立春，年柱、月柱随之改变，两例仍同属辰时。[香港天文台年历](https://www.hko.gov.hk/tc/gts/astron2024/files/HKO_almanac_2024.pdf#page=7) · [lunar-python](https://github.com/6tail/lunar-python)

**紫微斗数。** 取出生地平太阳时的公历日期与时辰，依 iztro 的中国农历规则换算。年界用农历正月初一，23 时后按次日子时排盘，闰月采用引擎的半月分法。以 sxtwl 对相应公历日另算农历年、月、日和闰月标记，四项一致后才写入盘面记录。两套程序的核对覆盖历日换算，星曜、宫位和大限由 iztro 排出。海外日期、用时和晚子时是档案复算的执行口径。[iztro 文档](https://docs.iztro.com/) · [sxtwl 2.0.7](https://pypi.org/project/sxtwl/2.0.7/)

## 本地复算

复算使用 Astronomy Engine 2.1.19、lunar-python 1.4.8、sxtwl 2.0.7，以及 npm 锁定的 iztro 2.6.5。从仓库根目录读取已经留存的档案 v1 或 v1.1，指定一个新的仓外目录。结果写入 `private/charts/`，每行仅含历史记录编号与盘面。`private/time-audit.jsonl` 保存出生钟点换算和敏感性检查，`private/unavailable.json` 记录无法排盘的原因。

```powershell
python scripts/build_archive_chinese.py --archive ../mingli-paired-bench-local/archive-integers-v1.1 --out ../mingli-paired-bench-local/archive-chinese-audit
```

[首版盘面和时间敏感性历史记录](../data/protocols/archive-chinese.json) · [v1.1 历史盘面指纹](../data/protocols/archive-chinese-v1.1.json)
