# Clearer Thinking 西洋占星匹配挑战

Clearer Thinking 的 2024 年研究让占星师根据匿名志愿者的自述，从五张候选本命盘中选出与本人匹配的一张。共 12 位志愿者，每人一题。研究方发布的匿名答卷可用于离线复核真人成绩。主分析的 **152 人在 1,824 次判断中答对 379 次，正确率 20.78%**。研究链接见[研究报告](https://www.clearerthinking.org/post/can-astrologers-use-astrological-charts-to-understand-people-s-character-and-lives-our-new-study-pu)和[原始挑战入口](https://www.clearerthinking.org/tools/the-astrology-challenge)。

## 题目与候选盘

Spencer Greenberg 和 André Ferretti 在报告中说明，每名志愿者回答了 43 个问题，占星师可以参照 Placidus 或整宫制星盘。每题四张干扰盘与真实盘取同一出生年份，研究方随机生成干扰盘的日期、时刻和地点，并控制日期间距及日月星座的差异。此处的随机过程描述的是干扰盘的生成。

导出数据保留每道题选择的 A–E 字母与正误。对全部 328 人、3,936 条判断核对后，每题均出现五个字母，其中一个字母始终计对，另外四个始终计错。研究报告也按十二道共同试题统计受试者的选择分布。因此，复算可以使用数据表共同的题号和字母编码。浏览器是否打乱过显示顺序、是否在导出前还原编码，表内没有相应字段。将其他答卷交给本地评分器时，应先有独立依据确认候选盘和 A–E 的对应关系。

## 真人参照

328 人完成挑战。主分析纳入有占星经验、且在正式作答前预计至少答对 3 题的 152 人，其余 176 人属于研究方标记的另一组。脚本逐行核对筛选条件、12 题的正误与该人的总分。下表来自作者公开的[匿名答卷主表](https://docs.google.com/spreadsheets/d/1pYd5_I0V12tvB-ogjcHIfk-1K0_Es1VqiFuqkLSd5o8/edit?gid=0)。

| 每人答对题数（满分 12） | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 人数 | 8 | 31 | 35 | 43 | 26 | 9 |

组内每人平均答对 2.4934 题，中位数 3 题，最高 5 题。报告给出的均值 95% 置信区间为 2.29–2.70 题。每题从五个选项中等概率猜测，期望为 2.4/12。逐题命中人数及数据指纹见[来源记录](../data/sources/clearer-astrology.json)。

## 离线复算

保存主表的 [CSV 导出](https://docs.google.com/spreadsheets/d/1pYd5_I0V12tvB-ogjcHIfk-1K0_Es1VqiFuqkLSd5o8/export?format=csv&gid=0)，从仓库根目录运行以下命令。第一条生成汇总，第二条按原表的选项编码核对一份已封存的本地答卷。

```sh
python scripts/build_clearer_astrology.py baseline --responses main.csv
python scripts/build_clearer_astrology.py score --responses main.csv --predictions predictions.json
```

预测文件采用 JSON 对象。例如 `{"CT-Q01":"B","CT-Q02":null}` 表示第一题选择 B、第二题弃答，这个字母仅示格式。分母固定为 12，缺答和弃答分别登记。评分器拒收重复题号、未知题号及五个字母以外的选项。程序使用 Python 标准库，仅在本机处理 CSV 和答卷。

## 原卷材料的使用范围

作者明确邀请读者分析公开的匿名成绩表。表中没有志愿者的 43 项自述、五选一的原盘图片或出生参数。研究方提供了可互动参与的在线挑战，尚未找到允许离线重建的完整题目材料包或公开再许可。网站条款限制自动收集和抓取服务内容，并对内容的复制、分发及改编规定了授权条件。核对依据见[站点条款第 1、2、3、5 节](https://www.clearerthinking.org/clearer-thinking-terms-of-service)。

本来源登记为 **12 题的真人基线，当前可本地施测的原题为 0**。真人成绩进入比较时，须注明参照的是上述筛选组。制作可对外部模型施测的同卷，还需要覆盖完整题干、盘图、选项对应以及该种处理用途的授权材料。
