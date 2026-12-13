# 在哪里找原题、答卷和成绩

现行[出卷清单](protocols/china-time.json)和[716 道原题去留表](protocols/contest-review.csv)分开提供。每道入选原题只计一次。

新加入的[跨体系数据目录](atlas/)列出赛事逐题对照、英印两种文本的校读结果、历史实验和知识题出处。[印度赛事重建指南](../docs/atlas-india.md)提供原始网页和盘图的本地下载与校验方法。

香港比赛的题由当年的命题人提供，BaziQA 整理了历年赛题和参考答案。本项目按同一个命例和题号把原题、参赛者成绩和模型选择对应起来。伦敦读者赛、国内论坛赛及 FateSign 排盘题各有自己的出处。

| 想核对什么 | 从这里开始 |
|---|---|
| 香港赛题来自哪一届，哪些答案有勘误 | [赛事、转写与使用范围](../docs/provenance-and-rights.md) · [555 道题的参考选项](raw/baziqa/reference_options.jsonl) · [取得固定版原卷的方法](raw/baziqa/README.md) |
| 真人交过什么答案，模型能和哪些人比较 | [香港及国内赛事原始记录](raw/domestic-contests/) · [伦敦原刊题图和赛果](raw/london-reader-contests/) · [哪些年份有整届、分盘或逐题成绩](../docs/human-baselines.md) |
| 同一批百题，原作者的 GPT-6 与我们的模型各选了什么 | [原作者三轮逐题选项](raw/baziqa/champion100_gpt6_bazi_thick.csv) · [本项目逐题选择](raw/model-runs/answers.jsonl) · [工具调用记录](raw/model-runs/tool-calls.jsonl) · [成绩比较](../docs/results-100.md) |
| 六款公开工具与自研命理 CLI 怎么比 | [七个条件及发卷前登记](step-native-products/README.md) · [原始选择与缺答](step-native-products/results/choices.csv) · [全量首试与共同题成绩](step-native-products/results/first-attempt-summary.json) |
| 自研 CLI 实际检索了哪些古籍，模型收到了哪几段 | [四部书的版本和许可](classic-rag/README.md) · [九份实际入库的转录](classic-rag/wikisource-texts.zip) · [真实查询、段号与摘录位置](classic-rag/c006-query.json) · [Step-5 古籍与普通组逐题对照](classic-rag/step-first-contrast.csv) |
| 同一个 Step-5 通过 Step Code、Codex 和 DSH 答题，成绩是否改变 | [三种客户端的 300 个首答题位](step-hosts/first.csv) · [三方都交回选项的题](step-hosts/common-first.csv) · [独立判分和输入条件](../docs/step.md) |
| 如何在不改选项的情况下估计盲猜得分 | [各字母和模型在相同原题上的成绩](sources/champion100-position-baselines.json) · [固定题组](protocols/joint-guessing.json) · [各组命中清单](sources/champion100-group-results.json) · [计分方法](../docs/chance-control.md) |
| 改变选项位置后，两次选的是同一项吗 | [Step-5 首试的显示字母与原选项](sources/step-option-order-firsts.csv) · [17 份卷的回执与配对计数](sources/step-option-order-firsts.json) |
| 同一个模型读八字、紫微、七政四余或人类图，有多少题答得不一样 | [香港六例逐题作答](sources/step-hk30-six-case-items.csv) · [各条件六盘成绩](../docs/step-hk30-six-case-results.md) |
| 七政四余、人类图和四种生日输入怎样与当届冠军比较 | [各卷题数、最终首答和分开的技术补测](step-champion/README.md) · [六组的逐题选择和弃答](step-champion/20261211-183407/逐题首答.csv) |
| AI 能不能从给定的出生时地正确排盘 | [FateSign 授权公开的 12 道原题和参考四柱](ai-chart-comparison/fatesign-1.0.0/cases.json) · [排盘实测数据](ai-chart-comparison/) · [历法、星位和宫头的评分方法](../docs/ai-chart-comparison.md) |
| 人物档案里的出生钟点怎样核实 | [五份巴黎出生登记的档案馆原页与匿名钟时摘录](birth-registers/README.md) · [馆藏号、影像坐标和校验值](birth-registers/records.json) |

[原始数据归档版及下载](https://github.com/Han-1413141/mingli-paired-bench/releases/tag/data-2026-12-11)保留当时发布的材料。后续收回的答卷与新增来源放在本页对应的目录里，原下载包保持原样。每个来源分别注明原件、转录、去标识字段及许可。含个人生辰和生平的完整比赛卷按原出处取得。认证信息不随模型记录发布。
