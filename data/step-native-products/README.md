# 七种工具条件的百题答卷

六款公开软件和自研命理 CLI 各占一组，使用同一个 Step-5/max 模型、原生 Codex 客户端与 20 盘比赛题。每盘五题。先由客户端向模型提供本组工具，再由模型自行决定是否调用。这里按研究进度发布七个条件都已结束首次尝试的命盘。客户端未能交卷的情况也保留在表中。

| 文件 | 可核对的内容 |
|---|---|
| [发卷前的分析登记](analysis-registration.json) | 百题的题号、缺时区的 15 题、七组都具备排盘条件的其余 85 题，以及共同作答的计分规则 |
| [首盘验证记录](pilot-intake.json) | 首个 Cantian 命盘有几次真实请求、工具有没有被调用、第二轮是否收到结果 |
| [调用次数变更记录](protocol-changes/README.md) | 原设置何时停止派发，哪些单元在切换前已经领取，旧答卷与新规约如何区分 |
| [当前阶段成绩](results/README.md) | 各组的题数、有效选择和技术缺答，及已核明的收件原因 |
| [全部逐题选择](results/choices.csv) | 每个工具和题号对应的首次选择、认可答案、是否交卷及是否命中 |
| [与自研 CLI 的同题比较](results/paired.csv) | 双方都给出有效选项的题数，以及同对、同错或只有一方正确的题数 |
| [逐盘收件依据](results/receipts.json) | 原生用量、实际的工具使用情况、独立收件指纹、题源与产品版本 |
| [140 份首试核验](results/first-attempt-verification.json) | 终态、失收原因、发送与用量统计、已核原件指纹 |
| [首试成绩与配对明细](results/first-attempt-summary.json) | 每组首试成绩、七组共同题、同版配对、分差与按命盘计算的区间 |
| [23 份技术补测](results/technical-supplement-public.csv) | 每盘的独立收件、用量和材料指纹 |
| [补测逐题选择](results/technical-supplement-choices.csv) | 115 个题位及认可答案，未交卷位置保留空白 |
| [官方 API 独立复核](protocol-changes/paired-direct-review.json) | 同题配对的 Step-5/max 官方回执、核对结论和数据指纹 |

例如，一盘因工具报错而没有终答时，五个原题号仍在逐题表中，模型的选择留空。一个工具交了卷、另一个没有交卷时，两者在这一盘没有可配对的分数。完整实验说明和旧版五十题的成绩见[六款工具测试](../../docs/six-native-products.md)。

安装本仓库后，可在仓库根目录运行 `python scripts/compare_step_products.py`。程序先列各组的首试命中数、有效选择和缺答，再找七组在同一运行规约下均有选择的共同题。每个产品与自研 CLI 的两组比较也按规约和同题配对，另列共同具备排盘条件的 85 道题。分差按整盘重抽样估计区间。一组只有一个共同命盘时，区间留空。[计算程序](../../scripts/compare_step_products.py)
