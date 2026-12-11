# Step-5 七组工具的同盘首答

这是当前试测的动态快照，七组首试均已结束的命例才列入。同一研究的归档版本以发布时的快照为准。每组计划参加四届赛事的 20 盘、100 道题。目前有 4 盘的七组首试均已结束，命例编号为 C004、C005、C006、C007。

| 工具组 | 已结束首试盘 | 收到有效选项 | 答对 | 未收到终答的盘 |
|---|---:|---:|---:|---:|
| [Cantian bazi-mcp 0.1.0](https://github.com/cantian-ai/bazi-mcp) | 4 | 20/20 | 3 | 0 |
| [bazi-pai-pan（八字排盘）](https://github.com/jinchenma94/bazi-skill/tree/112a5d84cd1a001a0038cafca3be68d93e4c0cc9) | 4 | 15/20 | 2 | 1 |
| [mingli-skills（奇门模块）](https://github.com/weizeW/mingli-skills/tree/c16eca0964ec79268aa20415c09a9ce242b8c009) | 4 | 20/20 | 5 | 0 |
| [taibu-divination（八字模块）](https://github.com/hhszzzz/taibu/tree/4b2a51a97390179ebe219ecbfb6646047b8aaba4) | 4 | 20/20 | 4 | 0 |
| [bazi-ziwei（八字、紫微合盘）](https://github.com/dzcmemory-web/bazi-ziwei-skills/tree/2cde65c2b289666dec5924a3086f3c86386bcbc3) | 4 | 10/20 | 1 | 2 |
| [mingyu-mcp 0.4.3](https://github.com/Brhiza/mingyu) | 4 | 15/20 | 1 | 1 |
| 自研命理 CLI | 4 | 0/20 | — | 4 |

### 已有原件可核对的未交卷情况

- C004 自研 CLI。此前已有 38 次工具调用，当前回合又提出 4 个，超过 40 次上限。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。
- C005 自研 CLI。本回合请求了菜单外的 `ziwei_view`。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。
- C006 自研 CLI。本回合请求了菜单外的 `ziwei_view`。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。
- C007 自研 CLI。此前已有 25 次工具调用，当前回合又提出 16 个，超过 40 次上限。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。

七组使用同一原生 Codex 宿主、相同的两轮提示和 StepThesis 官方接口。模型自行决定是否调用本组工具。未知回执及技术中断保留原始状态，未给出有效选项的题不进入配对比较。C007、C008、C009 的原题没有时区，六款外部产品无法排盘，自研 CLI 仍可按原卷所给时刻运行。这 15 题与其他 85 题分列。

[逐题原始选择](choices.csv) · [产品与自研 CLI 的同题比较](paired.csv) · [收件状态和原件摘要](receipts.json) · [主办方来源与参考选项](../../raw/baziqa/README.md)
