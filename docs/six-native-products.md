# 六款公开命理工具的同宿主对照

## Step-5 冠军百题

北京时间 2026 年 12 月 11 日 19:06，七个工具组停止按旧版领取新题，已有 41 个盘次按旧版保存。剩余 99 个盘次使用同一新版，模型可按需继续调用工具和请求下一轮，软件不设次数上限。首份真正送达阶跃的新版请求来自自研 CLI 的 C009。[版本、离线验证与正式请求回执](../data/step-native-products/protocol-changes/README.md)

[已收逐题首答与工具回执](../data/step-native-products/README.md)按七组都结束首试的同一批命盘更新。旧适配器遇到菜单外工具名或超过调用上限时，会在收到模型工具请求后中断。例如自研 CLI 的 C004 至 C007 都没有交回终答，相关原生回合和原因分别保留。这四盘没有可用于评价自研 CLI 对错的选项。

Step-5/max 也参加这项比较。六个产品各占一组，自研命理 CLI 单列一组。每组做同样 20 盘、100 道赛事题，每盘在独立的原生 Codex 会话内先分析，再提交五个选项。这些答题请求发往阶跃的 StepThesis 接口，由阶跃账户计量。每份有效答卷都计分，同时记录模型是否主动调用工具以及工具是否成功。

2012 年的三个命例共 15 题，原始资料缺时区。六款外部产品的冻结排盘方法在这些输入上不可用，自研 CLI 仍可按题载钟点计算。因此先报告完整百题的成绩，再在其余 85 题中逐一比较各产品与自研 CLI 都交回选择的题。[发卷前冻结的题号和比较方法](../data/step-native-products/analysis-registration.json)

最先交卷的是 C004 的 Cantian 组。两个阶段分别收到了两次和一次官方模型响应。模型主动调用 Cantian 排盘一次，结果进入第二阶段，最后交回五个合法选项。北京时间 2026 年 12 月 11 日 18:32 放行其余 139 个命盘与工具的组合。[首盘收件与原件指纹](../data/step-native-products/pilot-intake.json) 单盘的收件只用于核对实验能正常运行。

### 140 份首试收卷

北京时间 2026 年 12 月 11 日 21:46，20 盘、七组的首试都已封存。76 份收到终答，43 份提交后未收到终答，21 份在首次提交前结束。700 个题位中收到 375 个合法选择，答对 104 题。另有 5 个题位来自已交卷的盘，答文未给出合法选项。[逐题选择](../data/step-native-products/results/choices.csv) · [封存结果与核验指纹](../data/step-native-products/results/first-attempt-verification.json)

| 工具 | 答对 / 有效选择 | 100 题里缺答 | 七组均有选择的 20 题 |
|---|---:|---:|---:|
| Cantian Bazi MCP | 17/65 | 35 | 7/20 |
| 赛博算命八字排盘 | 14/60 | 40 | 5/20 |
| mingli-skills 的奇门模块 | 16/50 | 50 | 7/20 |
| 太卜八字 | 17/65 | 35 | 6/20 |
| 八字紫微合盘 | 11/40 | 60 | 5/20 |
| 命语 MCP | 14/55 | 45 | 6/20 |
| 自研命理 CLI | 15/40 | 60 | 6/20 |

共享的 20 道题来自四个命盘，七组都在无次数上限的规约下作答，组间最多相差 2 题。其余答卷的覆盖范围各异。冠军的 54/100 是全卷成绩，表格保留每组缺答数。复算可从[成绩摘要](../data/step-native-products/results/first-attempt-summary.json)和[人类逐届成绩](human-baselines.md)开始。

把比较限制在具备共同排盘条件的题目，并要求两边使用相同规约、相同传输修订且都有选择后，各产品与自研 CLI 的答对数如下。每行的共同题集各自确定。

| 工具 | 产品答对 | 自研 CLI 答对 |
|---|---:|---:|
| Cantian Bazi MCP | 10/25 | 12/25 |
| 赛博算命八字排盘 | 9/30 | 13/30 |
| mingli-skills 的奇门模块 | 8/25 | 10/25 |
| 太卜八字 | 11/35 | 14/35 |
| 八字紫微合盘 | 10/30 | 10/30 |
| 命语 MCP | 9/30 | 10/30 |

在同规约的配对分析中，各组按命盘计算的分差区间均覆盖 0。进一步要求传输修订相同，Cantian 的共同题由 30 道缩至 25 道。现有首答可用于核对具体命中与失收，稳定的工具排名还缺足够共同题。技术补测另行封存。[配对明细与区间](../data/step-native-products/results/first-attempt-summary.json)

### 直连复核与技术补测

20:49，Step-5/max 经官方 API 完成一次独立复核。模型按冻结的 8 盘快照核得 175 个有效选项、39 题正确，与程序复算一致。21:54 发出的全量复核未收到 HTTP 回执或答文，700 个题位以独立的本地程序核验为准。[8 盘复核回执](../data/step-native-products/protocol-changes/api-review-01.json) · [全量直连回执](../data/step-native-products/protocol-changes/complete-firsts-direct-review.json)

22:23，阶跃官方 Step-5/max 以流式 API 完成了另一项独立复核。客户端只发一条 user 消息，未登记工具。模型核对了六组配对差值，七组共同 20 题的结果不足以支持稳定的工具增益。输入是已经登记的配对数据与两笔补测摘录。首试逐题选项、完整得分及下游汇总仍由程序直接核验。[官方直连回执与配对复核结果](../data/step-native-products/protocol-changes/paired-direct-review.json)

自研 CLI 的 C004 和 C007 分别于 22:13、22:22 发出一次独立补测。两份均在第一轮提交后连接重置，未收到 HTTP 状态、答卷或用量。原首试记录保留。另有 21 份因首试在首次 POST 前停止进入单独的补测批次。首批在 C028 分别使用参天、八字排盘和太卜，三份均在第一轮提交后失收。C007 和这三份 C028 曾登记为经 CONNECT 隧道发送。实际连接原件显示，适配器误用了直接连接。四次请求均已封存。[C004 补测回执](../data/step-native-products/results/technical-followup-c004.json) · [C007 连接勘误及回执](../data/step-native-products/results/technical-followup-c007.json) · [C028 三份补测的连接勘误及回执](../data/step-native-products/results/technical-followup-c028-first-three.json)

23 份技术补测现已全部封存，14 份完整交卷、9 份没有终答。70 个有效选择中有 28 个正确。适配器修复后，余下 18 份各轮提交前都验证了实际 CONNECT 状态和官方 TLS 证书。这批收齐 14 盘，另 4 盘缺终答。

补测共发出 88 轮请求，81 轮收到完整官方回执，记录用量为 2,049,052 token，另 7 轮用量和费用未知。后续补测于 22:40 放行。账本采样曾同时记录 7 份已领取的试卷。[全部补测逐盘状态](../data/step-native-products/results/technical-supplement-public.csv) · [115 个补测题位](../data/step-native-products/results/technical-supplement-choices.csv) · [原件指纹和用量](../data/step-native-products/results/technical-supplement-public.json)

## OpenAI 模型的工具实测

六款产品保留此前实测的版本与入口。GitHub REST API 的星数查于 2026 年 12 月 11 日北京时间 13:37。旧批使用原生 Codex 和 gpt-6-luna/max，每组 10 盘、50 题。“有效”指提交了可判的选项，“缺项”包括回执未知或不完整的题位。

| 产品与冻结版本 | 本次开放的产品功能 | 星数 | 冻结版本许可 | 旧批有效 | 命中 | 缺项 | 冠军百题再测 |
|---|---|---:|---|---:|---:|---:|---|
| [赛博算命 Skill · bazi-pai-pan](https://github.com/jinchenma94/bazi-skill/tree/112a5d84cd1a001a0038cafca3be68d93e4c0cc9) | 原版说明与 Python 八字排盘 | 4,400 | MIT | 50 | 20 | 0 | 首盘 5 题有效、命中 0 题 |
| [mingli-skills · AI 命理工程化](https://github.com/weizeW/mingli-skills/tree/c16eca0964ec79268aa20415c09a9ce242b8c009) | 原版奇门遁甲说明与 qimen.py | 115 | 冻结仓未见许可文件 | 50 | 18 | 0 | 未派发 |
| [太卜 · taibu-divination](https://github.com/hhszzzz/taibu/tree/4b2a51a97390179ebe219ecbfb6646047b8aaba4) | 原版说明与八字命盘 | 852 | 根目录 AGPL-3.0-only，三个子包各有 MIT 许可 | 45 | 17 | 5 | 未派发 |
| [bazi-ziwei-skills · 八字紫微合盘](https://github.com/dzcmemory-web/bazi-ziwei-skills/tree/2cde65c2b289666dec5924a3086f3c86386bcbc3) | 原版说明与八字、紫微合盘 | 151 | MIT | 50 | 19 | 0 | 未派发 |
| [Cantian AI · Bazi MCP](https://github.com/cantian-ai/bazi-mcp)，[bazi-mcp@0.1.0](https://registry.npmjs.org/bazi-mcp/0.1.0) | 原版 MCP 服务的八字排盘 | 436 | ISC | 45 | 15 | 5 | 首盘 5 题有效、命中 0 题，MCP 未启动 |
| [命语 · Mingyu MCP](https://github.com/Brhiza/mingyu)，[mingyu-mcp@0.4.3](https://registry.npmjs.org/mingyu-mcp/0.4.3) | 原版 MCP 服务的八字与紫微排盘 | 634 | 运行包 AGPL-3.0-only。当前 GitHub 主仓标为 MIT | 45 | 14 | 5 | 未派发 |

太卜和命语在旧批各有一盘回执未知，Cantian AI 有一盘回执不完整。这三盘各含五题。六个产品组均无已记录的明确弃答。相同旧卷、同一 Luna 和 Codex 宿主下，自研 CLI 有效 50 题、命中 23 题。仅开离线 Python 的通用组有效 15 题、命中 5 题，另有 30 题明确弃答、5 题回执未知。旧批成绩文件 SHA-256 为 `70013ce1bac20cc2a99e7f9a9375e3c28e257a215cac4e565d5ca6e789329db5`。

新批取香港青年术数家协会 2011、2012、2015、2016 四届完整原题，共 20 盘、100 题。四届冠军按未删题的原始答对数分别为 8/15、8/15、15/35、23/35，合计 54/100。旧批只有 10 道题的题干与新卷相同，且所用模型和资金来源不同，所以新批复用旧答卷 0 份。

七个同宿主条件统一使用 gpt-6.2-astra/max、原生 Codex 和官方 Responses API 额度。每盘先分析、再提交答案，题目和选项保持原顺序。各组都能用同一项离线 Python，六个产品组每次另开一款产品，沿用旧批的功能范围。第七组使用自研 CLI，其排盘函数和两轮提示与既有直连自研组逐盘核对一致。主比较在七个原生 Codex 条件之间进行。另列同一自研 CLI 的纯 Responses 组，以观察更换宿主后的差异。已有纯 Responses 自研 CLI 首批在相同百题上得到 90 个有效选项、命中 36 题（18 盘完成、2 盘技术失败）。这项比较同时包含工具声明与对话历史在两种宿主中的传递方式，单独登记的技术补测另报。模型自行决定是否调用工具。

每盘使用独立的临时 Codex 配置目录和空工作目录，创建临时会话（ephemeral）。宿主请求中的 baseInstructions 和 developerInstructions 均为空字符串。关闭模型自动替换，隔离配置不加载项目指令，禁用附带的原生技能。每盘仅向模型登记该组的函数，产品程序在无网络的本地环境中执行。

首盘第一笔正式 HTTP 请求长 5,078 个 UTF-8 字节。按 Unicode 码点计，整份 JSON 为 3,862 字符。input 数组有两项。一项是 user 消息，只有一段 912 字符的题面，与冻结的第一轮提示逐字相同。另一项是标为 developer 的 additional_tools 结构，登记 run_python、skill_bazi、read_skill 三个函数。三段函数说明分别为 58、53、84 字符。请求未带顶层 instructions 字段，也没有 system 或 developer 角色的文本消息。原始实体 SHA-256 为 `fbf4527509bd68a4bf178e408fc0cc2db77f2a06f463da190597420d01dae6fe`。这些数值描述客户端发到官方 API 的请求。供应商收到请求后的内部指令与处理条件对本研究不可见。


截至 2026 年 12 月 11 日北京时间 14:16，赛博算命 Skill 的首盘已收齐并独立判分，5 题均有有效选择，命中 0 题。两轮共 5 笔 HTTP 200，均由官方返回 gpt-6.2-astra/max。模型调用了 1 次八字排盘，阅读原版说明 2 次。按官方用量和标准价折算为 1.2660372 美元。本项采用各届冠军的年度原始答对总数，这份汇总没有该盘的冠军分数。

首盘留存了实际 HTTP 请求与响应、原生宿主消息和模型收到的工具结果。产品子进程和宿主的原始标准输入、输出和错误流未单独留存。增强版已在离线试件中保存这些原件，覆盖正常调用和工具返回错误。北京时间 14:36，Cantian MCP 的首盘已收齐，5 题有效、命中 0 题，共 6 笔 HTTP 200，标准价折算 1.4177284 美元。产品请求因宿主缺少 Windows 安装目录环境变量而未能启动 MCP，模型收到错误结果，另有 3 次离线 Python 调用成功。该盘保留在原分配组，并标记 MCP 未启动。增强版已从这盘的真实 Python 调用核对原始标准输出和标准错误，宿主的原始标准流也已保存。修正版已在与正式进程相同的环境中离线运行六款产品和自研 CLI。真实生产 MCP 子进程的标准流尚待验证。


北京时间 15:11，另一项实验的官方 API 请求返回额度耗尽，研究账户统一停止新增请求。截止此时，本组正式收到同一盘的两份答卷，共 11 笔官方 HTTP 200，标准价折算合计 2.6837656 美元。六个产品的 120 个盘次中只派发了 2 个，同宿主自研 CLI 的 20 个盘次均未派发。两份答卷合计 10 个有效选项，覆盖 5 道不同题。现有结果只描述这两个盘次，尚无七组百题成绩或冠军差值。
