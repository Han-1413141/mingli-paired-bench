# 跨体系实测与知识卷

想自己给 AI 出卷，可以先看[出题和评分步骤](../../docs/atlas.md)。本目录给组织者查证来源、定位题号和核算分数。给受试模型时，只取生成目录中的一份题面。这里的来源、参考答案和其他模型答卷都会暴露信息。

## 实测

| 资料 | 如何使用 |
|---|---|
| [周岁题](open/career.jsonl)和[环法名次题](open/tour.jsonl) | 共 122 人。保留出生年等基础资料及按生日得出的一个数字。模型条件由程序另行生成。两卷各自对照无盘和加生日数字时的成绩。 |
| [年龄题原始筛选](career/report.json)、[答案](career/targets.jsonl)与[严格测试卷](open/event-holdout.json) | 核对授奖、选举记录和已满周岁。严格版排除与校准或开发资料共用事件日或相同基础资料的人。 |
| [环法届次与来源](tour/report.json)和[名次](tour/targets.jsonl) | 用参赛年份和当年最大名次核对误差。按比赛届次分组。 |
| [跨体系底卷](registry/subjects.jsonl)和[筛选范围](registry/summary.json) | 613 道已有题的命例、分组和可用盘面索引。与原来的千题卷重叠。 |
| [方法目录](registry/topics.json)和[实际输入](registry/views.json) | 分清一种传统、它的分支和同一算法的不同输出。每种输入列出可出卷范围。 |
| [Fate-Bench 逐题核对](fate-overlap/alignment.jsonl)和[差异统计](fate-overlap/summary.json) | 区分答案字母相同、语义和出生记录核对通过、整盘可比较的情况。详见[勘误记录](../../docs/atlas-sources.md)。 |
| [印度赛题原页及参考答案](india/rounds.jsonl)和[原图核验](india/summary.json) | 27 期的来源、参赛人数和筛选理由。用[本地重建工具](../../docs/atlas-india.md)取回 98 个原件。 |
| STEP [首轮](step-hk/first/)和[补答](step-hk/supplement/) | 同一香港命例换盘的逐份选择、用量和原件摘要。两次登记、判分、报告分开。[怎样复查](../../docs/atlas-step.md)。 |
| [无盘参照](no-clock-answers.jsonl)和[离线程序成绩](controls.json) | 前者沿用原档案卷校准值。后者记录固定策略与不同试卷的成绩，便于解释模型的命中率和误差。 |

## 知识

[首套 405 题](knowledge/manifest.json)按规则划分，另有[海外卷 184 题](world/manifest.json)按来源和题目方向划分。表格、年历数据、书目、题量和题库摘要分别可查。两套题目由[首套出题程序](../../src/mingli_paired/atlas_knowledge.py)和[海外卷程序](../../src/mingli_paired/atlas_world.py)生成。知识成绩单列。

## 材料和权利

[来源摘要](sources.lock.json)记录构建需要的上游版本与文件校验值。[原始资料说明](../../docs/atlas-sources.md)列出原网站、档案、版本和使用范围。出生资料使用 Thierry Graff 维护的 [Open Gauquelin Database](https://opengauquelin.org/about)，涉及 Michel Gauquelin、Françoise Gauquelin 等人的工作。筛选、去标识和降低日期精度后的 OGD 派生数据沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。Wikidata 的结构化事实采用 [CC0](https://www.wikidata.org/wiki/Wikidata:Licensing)。

个人的准确生辰、受使用条件约束的比赛原文、整套图像和服务端完整请求、响应在本地分开保管。公开表只提供复核所需的字段、原始链接和摘要。仓库中的代码许可不涵盖第三方原件。
