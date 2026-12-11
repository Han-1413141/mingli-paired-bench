# 藏式生年元素与印度 Vimśottarī 运限同题卷

两种视图各有六份匿名卷，每份五题，沿用香港赛事原题、选项顺序和主办方答案。藏式视图检验仅给生年元素、年属和九宫数时模型能答多少经历题；印度视图在既有 D1 盘上加上运限，可以与同一人的 D1 成绩配对。两组共用 30 道题。现已完成排盘及独立算例核对，模型还未参加这两组测试。[原六例和题目来源](natal-migration.md) · [冻结规约](../data/protocols/tibetan-vimshottari.json)

| 视图 | 卷面给出的新资料 | 比较范围 |
| --- | --- | --- |
| 藏式元素占算，普巴历（Phugpa）生年 | 年属、年元素、年阴阳、出生年九宫数（mewa）及其颜色。年阴阳是年循环属性。 | 可与六人无盘和其他年历视图比较。覆盖元素占算的生年部分。完整藏式本命占算还会使用日、时、八卦等资料。 |
| 印度 Vimśottarī 大运、出生分运 | 保留同一份 Lahiri 恒星黄道 D1、月宿及宿足，再加入出生大运主和分运主、两者余年，以及出生至 120 岁的各大运区间。 | 可与原六人 D1 配对，检验给出由同一月黄经导出的运限是否改变答题表现。 |

## 藏式生年怎样确定

先按普巴历的洛萨节确定藏历年份，再取六十年循环中的元素与年属，以及每年递减一位的年九宫数。两例生在公历一月，使用上一藏历年。六例距离最近的洛萨为 16 至 119 天，前后各平移一日，年属、元素和九宫数均一致。这项检查使在香港使用藏历年表时的日界选择对本批结果没有影响。其他个案若靠近洛萨，须先明确当地日界和采用的历法传统。[藏医历算院对本传统的介绍](https://mentseekhang.org/introduction-to-tibetan-astrology/) · [Janson 的普巴历计算及年表](https://www2.math.uu.se/~svantejs/papers/calendars/tibet.pdf#page=2)

计算器以十个已发表的洛萨日期核验，其中八个来自 Janson 表 1，另外两个来自 2024 年的新年公告和《The Mirror》列明为普巴历的 2026 年历例。年元素、年属和九宫数另对照三组年例，例如 1950 年为铁虎、黄五。程序采用 `caltib 0.3.9` 普巴历引擎。该版载入传统历法常数时会提示部分参数与它内部推导的相位有差异，实际按显式常数计算；本卷所用十个新年日期均与公开记录吻合。[2024 年洛萨公告](https://www.dalailama.com/videos/losar-message-2024) · [《The Mirror》第 171 期](https://melong.online/wp-content/uploads/2026/03/20260325-THE-MIRROR-n.171-interactive-lr.pdf#page=24) · [Cornu 的年九宫数例](https://www.tibetanbuddhistencyclopedia.com/en/images/4/41/Tibetan_Astrology_%28_PDFDrive_%29.pdf#page=118) · [Erlewine 年表](https://www.startypes.com/pdf/e-books/Tibetan-Astrology.pdf#page=289)

## 印度运限怎样起算

按原 D1 的地心月黄经，把全圆等分为二十七宿，每宿 13°20′。出生时所在宿决定首任大运主，尚未走过的宿内弧长比例乘以该大运全长，得到出生大运余年。每段分运的年数等于大运主年数乘以分运主年数再除以 120。按出生时已走过的大运长度定位当时所在分运，避免把出生时刻一律当成分运起点。卷面以从出生起算的运年表示交接年龄，换算日数时采用 365.25 日一年。另一种做法依月球进出该宿的实际用时分配运限；本卷冻结月黄经法。[Maitreya 两种起算法及已算实例](https://saravali.github.io/astrology/dasa_balance.html) · [Bansal 教材第 13.8 节](https://storage.yandexcloud.net/j108/library/zjhjjzy2/Y.K._Bansal_-_Mathematical_Astrology.pdf#page=98)

三份外部算例分别核对金星大运余 9.075 年、月亮大运余 2.4125 年，以及土星大运中的太阳分运尚余约 73 天。名义出生分钟前后各 30 秒的原规则下，六例的出生大运主和分运主都稳定，首次大运交接年龄的两端相距 1.61 至 4.86 天。两份原钟时写作半点的记录又各用前后 15 分钟核验，运主仍稳定，交接日窗口分别扩大至 51.55 天和 49.24 天。因此靠近交接日的经历题应保留这个日期范围。[分运算例](https://jathakam-chart.com/guides/vimshottari-dasa-balance/)

香港赛事提供经历题和给分依据。以上历例只核对计算。藏地或印度本地参赛者在这些香港题上的既有成绩尚无逐题资料，两个视图的跨地区答题结果应单独报告。

## 本地复现

按母包说明重建 `OUTPUT`。从本项目根目录运行下列命令，`NEW_OUTPUT` 为公共仓库外尚未创建的目录。程序验证原无盘卷、原 D1、出生字段、历史时区及来源摘要，再写出 12 份独立题包、换算边界记录和交接清单。历史母包与公开重建母包生成的 14 个文件逐字节一致，交接清单 SHA-256 为 `aa19a29b732655771962fe0deef4b2f33ae18d5153b922332603b9717963000f`。题目、生日和逐题答案留在使用者本地。计算库按 MIT 许可发布。引用的书籍和年表仅列出处及核验所需的事实。[公开母包](natal-migration.md) · [程序](../src/mingli_paired/tibetan_vimshottari.py) · [计算库](https://pypi.org/project/caltib/0.3.9/)

```shell
python -m pip install -e ".[migration]" caltib==0.3.9
python -m mingli_paired.tibetan_vimshottari validate
python -m mingli_paired.tibetan_vimshottari prepare-hkg --root OUTPUT --out NEW_OUTPUT
```
