# 六款公开命理工具的同宿主对照

六款产品保留此前实测的版本与入口。GitHub REST API 的星数查于 2026 年 12 月 11 日北京时间 13:37。旧批使用原生 Codex 和 gpt-6-luna/max，每组 10 盘、50 题。“有效”指提交了可判的选项，“缺项”包括回执未知或不完整的题位。

| 产品与冻结版本 | 本次开放的产品功能 | 星数 | 冻结版本许可 | 旧批有效 | 命中 | 缺项 | 冠军百题再测 |
|---|---|---:|---|---:|---:|---:|---|
| [赛博算命 Skill · bazi-pai-pan](https://github.com/jinchenma94/bazi-skill/tree/112a5d84cd1a001a0038cafca3be68d93e4c0cc9) | 原版说明与 Python 八字排盘 | 4,400 | MIT | 50 | 20 | 0 | 首盘 5 题有效、命中 0 题 |
| [mingli-skills · AI 命理工程化](https://github.com/weizeW/mingli-skills/tree/c16eca0964ec79268aa20415c09a9ce242b8c009) | 原版奇门遁甲说明与 qimen.py | 115 | 冻结仓未见许可文件 | 50 | 18 | 0 | 已登记 |
| [太卜 · taibu-divination](https://github.com/hhszzzz/taibu/tree/4b2a51a97390179ebe219ecbfb6646047b8aaba4) | 原版说明与八字命盘 | 852 | 根目录 AGPL-3.0-only，三个子包各有 MIT 许可 | 45 | 17 | 5 | 已登记 |
| [bazi-ziwei-skills · 八字紫微合盘](https://github.com/dzcmemory-web/bazi-ziwei-skills/tree/2cde65c2b289666dec5924a3086f3c86386bcbc3) | 原版说明与八字、紫微合盘 | 151 | MIT | 50 | 19 | 0 | 已登记 |
| [Cantian AI · Bazi MCP](https://github.com/cantian-ai/bazi-mcp)，[bazi-mcp@0.1.0](https://registry.npmjs.org/bazi-mcp/0.1.0) | 原版 MCP 服务的八字排盘 | 436 | ISC | 45 | 15 | 5 | 增强留存首盘已获准派发 |
| [命语 · Mingyu MCP](https://github.com/Brhiza/mingyu)，[mingyu-mcp@0.4.3](https://registry.npmjs.org/mingyu-mcp/0.4.3) | 原版 MCP 服务的八字与紫微排盘 | 634 | 运行包 AGPL-3.0-only。当前 GitHub 主仓标为 MIT | 45 | 14 | 5 | 已登记 |

太卜和命语在旧批各有一盘回执未知，Cantian AI 有一盘回执不完整。这三盘各含五题。六个产品组均无已记录的明确弃答。相同旧卷、同一 Luna 和 Codex 宿主下，自研 CLI 有效 50 题、命中 23 题。仅开离线 Python 的通用组有效 15 题、命中 5 题，另有 30 题明确弃答、5 题回执未知。旧批成绩文件 SHA-256 为 `70013ce1bac20cc2a99e7f9a9375e3c28e257a215cac4e565d5ca6e789329db5`。

新批取香港青年术数家协会 2011、2012、2015、2016 四届完整原题，共 20 盘、100 题。四届冠军按未删题的原始答对数分别为 8/15、8/15、15/35、23/35，合计 54/100。旧批只有 10 道题的题干与新卷相同，且所用模型和资金来源不同，所以新批复用旧答卷 0 份。

七个同宿主条件统一使用 gpt-6.2-astra/max、原生 Codex 和官方 Responses API 额度。每盘先分析、再提交答案，题目和选项保持原顺序。各组都能用同一项离线 Python，六个产品组每次另开一款产品，沿用旧批的功能范围。第七组使用自研 CLI，其排盘函数和两轮提示与既有直连自研组逐盘核对一致。主比较在七个原生 Codex 条件之间进行。另列同一自研 CLI 的纯 Responses 组，以观察更换宿主后的差异。已有纯 Responses 自研 CLI 首批在相同百题上得到 90 个有效选项、命中 36 题（18 盘完成、2 盘技术失败）。这项比较同时包含工具声明与对话历史在两种宿主中的传递方式，单独登记的技术补测另报。模型自行决定是否调用工具。

每盘使用独立的临时 Codex 配置目录和空工作目录，创建临时会话（ephemeral）。宿主请求中的 baseInstructions 和 developerInstructions 均为空字符串。关闭模型自动替换，隔离配置不加载项目指令，禁用附带的原生技能。每盘仅向模型登记该组的函数，产品程序在无网络的本地环境中执行。

首盘第一笔正式 HTTP 请求长 5,078 个 UTF-8 字节。按 Unicode 码点计，整份 JSON 为 3,862 字符。input 数组有两项。一项是 user 消息，只有一段 912 字符的题面，与冻结的第一轮提示逐字相同。另一项是标为 developer 的 additional_tools 结构，登记 run_python、skill_bazi、read_skill 三个函数。三段函数说明分别为 58、53、84 字符。请求未带顶层 instructions 字段，也没有 system 或 developer 角色的文本消息。原始实体 SHA-256 为 `fbf4527509bd68a4bf178e408fc0cc2db77f2a06f463da190597420d01dae6fe`。这些数值描述客户端发到官方 API 的请求。供应商收到请求后的内部指令与处理条件对本研究不可见。


截至 2026 年 12 月 11 日北京时间 14:16，赛博算命 Skill 的首盘已收齐并独立判分，5 题均有有效选择，命中 0 题。两轮共 5 笔 HTTP 200，均由官方返回 gpt-6.2-astra/max。模型调用了 1 次八字排盘，阅读原版说明 2 次。按官方用量和标准价折算为 1.2660372 美元。本项采用各届冠军的年度原始答对总数，这份汇总没有该盘的冠军分数。

首盘留存了实际 HTTP 请求与响应、原生宿主消息和模型收到的工具结果。产品子进程和宿主的原始标准输入、输出和错误流未单独留存。增强版已在离线试件中保存这些原件，覆盖正常调用和工具返回错误。Cantian MCP 的首盘已获准使用增强版。其余组截至上述时间尚无正式成绩。
