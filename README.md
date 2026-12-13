# 命理赛事双盘对照 AI 基准集

**同一位命主，同一道题，把八字盘换成紫微斗数盘，模型会改选哪一项？**

![Step-5 在香港六例的 30 道题上，两种盘各答对 9 题，21 题改选。3 题都对、各有 6 题只在一组答对、15 题都错](assets/overview.svg)

[生成第一份双盘试卷](docs/quickstart.md) · [逐题答卷](data/sources/step-hk30-six-case-items.csv) · [716 道原题的取舍](docs/contest-review.md) · [排盘工具](docs/six-native-products.md) · [历次实验](docs/benchmark-guide.md)

在[香港六例的历史实验](docs/step-hk30-six-case-results.md)里，每个命例的五题一起作答。Step-5/max 看两种盘都答对了 **9/30**。逐题配对后，只有 3 题两次都对，6 题只在八字组答对，6 题只在紫微组答对。两次都错的 15 题里，还有 9 题选了不同的错误答案。

拿 2013 年的学历题 `Q047` 来看。八字组选择了 B「预科毕业」，紫微组选择了 C「大学以上」，比赛认可 C。两次首答的题干、背景、选项顺序和推理档位一致。可以在[原始逐题表](data/sources/step-hk30-six-case-items.csv)中按题号查到这两行，也可以[用一段 Python 代码复核 21 道改选题](docs/benchmark-guide.md#同样答对-9-题换盘后改选了-21-题)。

## 从一份 94 题的主卷开始

[国内主卷](docs/china-time.md)取自 11 届比赛的 34 个命例。每题独立出两份输入。性别、出生年、比赛年份、必要背景和选项保持相同，八字组看到四柱、大运和起运资料，紫微组看到十二宫、星曜和大限。两组用同一套赛事认可答案评分。

> **2011 年赛事 · Q012**　命主生于 1972 年，在哪一年结婚？
>
> 候选年份为 1992、1995、1996、1997、1999。两组都能看到相应的周岁范围。例如 1992 年生日前后分别为 19 和 20 岁。[查看当届比赛](https://hkjfma.org/?p=124)

按[安装与取题步骤](docs/quickstart.md)准备好固定版本的赛事资料和排盘依赖后，在仓库根目录运行以下命令。

```sh
python -m mingli_paired.china_time --root ../mingli-local/work --out ../mingli-local/main
```

进入 `../mingli-local/main`，分别打开 `bazi/packets/Q012.json` 和 `ziwei/packets/Q012.json`，分两次独立会话作答。每次只发一个题包。`form.json` 记录选项映射，`judge` 存放答案，均留给评分端。[答卷格式与配对计分命令](docs/quickstart.md#怎样比较两种盘)

## 289 道赛事题怎样组成

| 试卷 | 原题 | 命例 | 用什么核对 |
| --- | ---: | ---: | --- |
| [国内主卷](docs/china-time.md#主卷) | **94** | 34 | 比赛官方答案。出生时制和盘面通过核对 |
| [原报时辰卷](docs/china-time.md#原报时辰卷) | 35 | 12 | 官方答案。按原报时辰排盘，另列有历史时制或地点精度差异的记录 |
| [二手答案卷](docs/china-time.md#二手答案卷) | 77 | 25 | 转载资料中的参考答案，成绩单列 |
| [其他赛事原盘卷](docs/china-time.md#其他赛事原盘卷) | 83 | 30 | 沿用原赛盘图、四柱或盘面，含图片选择和双字段题 |

前三卷合计 **206 道双盘对照题**。只测迁居、婚育等事件的发生时间，可以使用[人生事件定年专项](https://github.com/Han-1413141/life-event-timing-bench)。这 26 题已经计入主卷。

[独立知识卷](docs/atlas-knowledge.md)共 **588 题**，考历法、排盘和文献规则。基础卷 405 题，[跨地区卷](docs/atlas-world.md) 183 题，共 117 道开发题和 471 道测试题。知识成绩与赛事答题成绩分别报告。

## 还能做哪些比较

| 比较对象 | 可查证的材料 |
| --- | --- |
| 模型与历届冠军 | [旧版紫微百题](docs/ziwei-100.md)中，GPT-6.2 Astra/max 答对 50 题，四届冠军在对应原题合计答对 54 题。该成绩只对应旧版 100 题 |
| 命盘与算法 | [香港六例](docs/step-hk30-six-case-results.md)有 18 组配置收齐答卷，其中 12 组收齐首答、6 组包含技术补测。另列无盘对照 |
| 自研 CLI 与公开产品 | [六款排盘工具](docs/six-native-products.md)与[排盘程序核对](docs/ai-chart-comparison.md)分别记录作答和排盘差异 |
| 七政四余、人类图、印度占星等 | [按体系查实验](docs/systems-and-tests.md)。[159 项资料目录](docs/coverage-index.md)区分体系、分支、算法和文献，并标明哪些有实测 |

## 题源与引用

从 [BaziQA](https://github.com/ChenJiangxi/BaziQA) 整理的 555 道香港赛事题及其他 161 道赛事题中逐题筛选。[审查表](data/protocols/contest-review.csv)保留每道题的去向。各卷按表中所列来源核对。原盘卷的双字段题须两项都对才得分。已公开的赛题和答案可能被模型读过，报告成绩时请同时注明试卷、排盘引擎和检索条件。

[数据卡](DATA_CARD.md) · [原始资料](data/raw/README.md) · [名人卷的取舍](docs/celebrity50.md) · [引用与许可](docs/provenance-and-rights.md) · [五术 AI 基准集](https://github.com/Han-1413141/five-arts-bench)
