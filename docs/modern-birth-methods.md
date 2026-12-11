# 生命路径数、扑克牌出生牌与命运矩阵

三组使用相同的香港六人30题及法国档案卷305人305题。每人各有三种盘面。香港题保留原题选项，档案题仍填整数。程序写出并读回题卷，去掉新增盘面后，各组逐题等于原无盘卷。法国档案卷沿用原有人物范围，其中304人出生在法国，1人在比利时。

| 视图 | 受试者看到的盘面 | 算例核验 |
|---|---|---|
| 生命路径数 | 一个生命路径数，标明采用 Decoz 规则及保留的三种主数 | [作者教材](https://www.worldnumerology.com/numerology-course-classes/classes/numerology-workshop-part-1.pdf#page=14)和[作者计算示例](https://newdesignim.worldnumerology.com/do-your-own-reading/)共四个公开生日均相符。 |
| Cardology 普通扑克牌生日法 | 一张牌的花色和点数，或 Joker | [Robert Camp 于1995年公布的修订表](https://groups.google.com/g/alt.tarot/c/Va2wA_A76WA)含366个月日。程序逐日相符，包括2月29日的梅花9、12月30日的红桃A、12月31日的 Joker 及1月1日的黑桃K。 |
| Ladini 命运矩阵 | A 日点、B 月点、C 年点、D 底点、E 中心的整数 | [1987年11月28日](https://matrixdestiny.io/en/methodology)、[1992年6月23日](https://destiny22.com/methodology/)和[1990年5月15日](https://api.astroway.info/en/docs/api/operations/destiny-matrix_ladini/)是三个公开来源的算例，五个点分别都相符。 |

生命路径数先分别约减公历月、日、年，再相加并约减。中间和最后出现11、22或33时保留。若改为所有结果都约至1至9，香港有2/6人、档案卷有31/305人的最终盘面不同。题卷只显示选定版本的结果，没有计算姓名。

扑克牌生日法只用月日。以55减去两倍的月数，再减日数，所得1至52依次对应红桃、梅花、方块、黑桃各13张牌，0对应 Joker。[美国国会图书馆藏 Richmond 原著](https://www.loc.gov/item/11014327/)用于追溯方法，逐日校验采用 Camp 的修订表。

Ladini 五点法把大于22的数逐位相加，保留22。以1987年11月28日为例，五点依次为10、11、7、10、11；若按另一种超过22就减22的规则，中心会是18。试题固定用前一种，省去缺乏共同标准的解释文字。月点保留月份，日点在部分日期也直接显示日数，配合原题所给出生年可缩小人物范围。个人题包保留在本地。

## 公历日界

各组采用出生地登记的民用年月日，午夜换日，夏令时已反映在登记钟面内。将日期假设为前一天或后一天，香港6人及档案305人的三种盘面均会改变。将登记时刻只前后移动15分钟，香港无人跨日；档案卷一人向后15分钟跨日，向前移动无人跨日。这是对日期误差的敏感性检查，正式卷仍使用原日期。

[公开规约与核验数值](../data/protocols/modern-birth-methods.json)记录输入摘要、算法版本和公开算例。本组只核对了盘面字段与原题一致性；没有新增读盘者成绩或模型答卷。

## 本地重建

使用本项目的香港六盘输入目录及 v1.1 档案无盘卷，在公库外指定新的输出目录。

```powershell
python scripts/build-modern-birth-methods.py --hong-kong ../mingli-paired-bench-local/natal-migration-v1 --archive ../mingli-paired-bench-local/archive-integers-v1.1 --out ../mingli-paired-bench-local/modern-birth-methods-rebuild
```

每种视图的香港六个题包位于 `hong-kong/forms/<track>/packets/`，档案题位于 `archive/participant/<track>/questions.jsonl`。三个视图名依次为 `modern_life_path`、`modern_cardology`、`modern_ladini`。`first-case-handoff.json` 列有首盘 C011 的路径及摘要，`summary.json` 记录各组题包摘要及日期边界检查。
