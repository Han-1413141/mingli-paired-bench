# Step-5 七组工具的同盘首答

这是当前试测的动态快照，七组首试均已结束的命例才列入。同一研究的归档版本以发布时的快照为准。每组计划参加四届赛事的 20 盘、100 道题。目前有 20 盘的七组首试均已结束，命例编号为 C004、C005、C006、C007、C008、C009、C021、C022、C023、C024、C025、C026、C027、C028、C029、C030、C031、C032、C033、C034。

模型和题卷保持原登记。第一版每盘最多调用工具 40 次，每阶段最多请求模型 12 次。旧版已领取的 41 个首试保留原件。后续版本撤销这两类次数上限，按实际收件分列。

| 运行版本 | 工具组 | 已结束首试盘 | 收到有效选项 | 答对 | 未收到终答的盘 |
|---|---|---:|---:|---:|---:|
| 第一版 | [Cantian bazi-mcp 0.1.0](https://github.com/cantian-ai/bazi-mcp) | 7 | 30/35 | 6 | 1 |
| 第一版 | [bazi-pai-pan（八字排盘）](https://github.com/jinchenma94/bazi-skill/tree/112a5d84cd1a001a0038cafca3be68d93e4c0cc9) | 6 | 25/30 | 4 | 1 |
| 第一版 | [mingli-skills（奇门模块）](https://github.com/weizeW/mingli-skills/tree/c16eca0964ec79268aa20415c09a9ce242b8c009) | 6 | 25/30 | 8 | 1 |
| 第一版 | [taibu-divination（八字模块）](https://github.com/hhszzzz/taibu/tree/4b2a51a97390179ebe219ecbfb6646047b8aaba4) | 6 | 30/30 | 6 | 0 |
| 第一版 | [bazi-ziwei（八字、紫微合盘）](https://github.com/dzcmemory-web/bazi-ziwei-skills/tree/2cde65c2b289666dec5924a3086f3c86386bcbc3) | 6 | 10/30 | 1 | 3 |
| 第一版 | [mingyu-mcp 0.4.3](https://github.com/Brhiza/mingyu) | 6 | 20/30 | 2 | 2 |
| 第一版 | 自研命理 CLI | 4 | 0/20 | — | 4 |
| 无次数上限版 | [Cantian bazi-mcp 0.1.0](https://github.com/cantian-ai/bazi-mcp) | 13 | 35/65 | 11 | 6 |
| 无次数上限版 | [bazi-pai-pan（八字排盘）](https://github.com/jinchenma94/bazi-skill/tree/112a5d84cd1a001a0038cafca3be68d93e4c0cc9) | 14 | 35/70 | 10 | 7 |
| 无次数上限版 | [mingli-skills（奇门模块）](https://github.com/weizeW/mingli-skills/tree/c16eca0964ec79268aa20415c09a9ce242b8c009) | 14 | 25/70 | 8 | 9 |
| 无次数上限版 | [taibu-divination（八字模块）](https://github.com/hhszzzz/taibu/tree/4b2a51a97390179ebe219ecbfb6646047b8aaba4) | 14 | 35/70 | 11 | 7 |
| 无次数上限版 | [bazi-ziwei（八字、紫微合盘）](https://github.com/dzcmemory-web/bazi-ziwei-skills/tree/2cde65c2b289666dec5924a3086f3c86386bcbc3) | 14 | 30/70 | 10 | 8 |
| 无次数上限版 | [mingyu-mcp 0.4.3](https://github.com/Brhiza/mingyu) | 14 | 35/70 | 12 | 7 |
| 无次数上限版 | 自研命理 CLI | 16 | 40/80 | 15 | 8 |

### 已有原件可核对的未交卷情况

- C004 自研 CLI。此前已有 38 次工具调用，当前回合又提出 4 个，超过 40 次上限。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。
- C005 自研 CLI。本回合请求了菜单外的 `ziwei_view`。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。
- C006 自研 CLI。本回合请求了菜单外的 `ziwei_view`。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。
- C007 自研 CLI。此前已有 25 次工具调用，当前回合又提出 16 个，超过 40 次上限。 Step 原生回合已完整返回工具请求和用量，客户端验证失败，未交第二阶段终答。
- C008 自研 CLI 使用无次数上限版。TLS 握手提前结束，未发送 HTTP 请求，未收到模型选项。
- C021 自研 CLI 使用无次数上限版。TLS 握手提前结束，未发送 HTTP 请求，未收到模型选项。
- C007 的 bazi-pai-pan（八字排盘） 收到完整工具请求，其中原始参数只有一个字节，无法解析为 JSON。第一版客户端在此停止，未取得终答。
- C007 的 bazi-ziwei（八字、紫微合盘） 已提交末次请求，供应商回执不明。该单元没有重发。
- C007 的 mingyu-mcp 0.4.3 收到完整工具请求，其中原始参数只有一个字节，无法解析为 JSON。第一版客户端在此停止，未取得终答。
- C009 的 mingli-skills（奇门模块） 已收到 12 个原生回合。宿主发起第 13 回合时，第一版客户端在提交前终止，未取得终答。
- C009 的 bazi-ziwei（八字、紫微合盘） 已收到 12 个原生回合。宿主发起第 13 回合时，第一版客户端在提交前终止，未取得终答。

C021 的四个已派工具组在第一阶段遇到本地数据库错误，没有收到第二阶段终答。八字排盘、八字紫微各有一份完整的原生工具回执，已按原回合补记用量。另两组末次请求的供应商回执不明。

自研 C004、C007 的原始工具回合超过第一版上限，未产生终答。用户已授权在 140 个首试结束后按新规约各补答一次，补答另列，不覆盖首试。配对表按产品和自研对照各自的版本分列，跨版本行单独标明。

自研 CLI 的 C004、C007 各发出一次独立补测。两笔连接随后重置，答卷和用量均未知。另有 21 份首试在首次 POST 前停止，按单独批次登记。其中 C028 的三份首批补测均在提交后失收。原登记为 CONNECT 的 C007 和这三份 C028 经原件复核均为直接连接。[C004 回执](technical-followup-c004.json) · [C007 回执与连接勘误](technical-followup-c007.json) · [C028 三份回执与连接勘误](technical-followup-c028-first-three.json)

七组使用同一原生 Codex 宿主、相同的两轮提示和 StepThesis 官方接口。模型自行决定是否调用本组工具。未知回执及技术中断保留原始状态，未给出有效选项的题不进入配对比较。C007、C008、C009 的原题没有时区，六款外部产品无法排盘，自研 CLI 仍可按原卷所给时刻运行。这 15 题与其他 85 题分列。

23 份技术补测均已封存。14 份完整交卷、9 份缺终答，共 70 个有效选择、28 个正确。所有未完成题位保留空白选择，原首试数据未改。[补测逐盘状态](technical-supplement-public.csv) · [补测逐题选择](technical-supplement-choices.csv) · [补测文件指纹和用量](technical-supplement-public.json)

[逐题原始选择](choices.csv) · [产品与自研 CLI 的同题比较](paired.csv) · [收件状态和原件摘要](receipts.json) · [主办方来源与参考选项](../../raw/baziqa/README.md)
