# 六款公开命理工具的同宿主对照

六款产品保留此前实测的版本与入口。GitHub REST API 的星数查于 2026 年 12 月 11 日北京时间 13:37。旧批使用原生 Codex 和 gpt-6-luna/max，每组 10 盘、50 题。“有效”指提交了可判的选项，“缺项”包括回执未知或不完整的题位。

| 产品与冻结版本 | 本次开放的产品功能 | 星数 | 冻结版本许可 | 旧批有效 | 命中 | 缺项 | 冠军百题再测 |
|---|---|---:|---|---:|---:|---:|---|
| [赛博算命 Skill · bazi-pai-pan](https://github.com/jinchenma94/bazi-skill/tree/112a5d84cd1a001a0038cafca3be68d93e4c0cc9) | 原版说明与 Python 八字排盘 | 4,400 | MIT | 50 | 20 | 0 | 首盘已获准派发 |
| [mingli-skills · AI 命理工程化](https://github.com/weizeW/mingli-skills/tree/c16eca0964ec79268aa20415c09a9ce242b8c009) | 原版奇门遁甲说明与 qimen.py | 115 | 冻结仓未见许可文件 | 50 | 18 | 0 | 已登记 |
| [太卜 · taibu-divination](https://github.com/hhszzzz/taibu/tree/4b2a51a97390179ebe219ecbfb6646047b8aaba4) | 原版说明与八字命盘 | 852 | 根目录 AGPL-3.0-only，三个子包各有 MIT 许可 | 45 | 17 | 5 | 已登记 |
| [bazi-ziwei-skills · 八字紫微合盘](https://github.com/dzcmemory-web/bazi-ziwei-skills/tree/2cde65c2b289666dec5924a3086f3c86386bcbc3) | 原版说明与八字、紫微合盘 | 151 | MIT | 50 | 19 | 0 | 已登记 |
| [Cantian AI · Bazi MCP](https://github.com/cantian-ai/bazi-mcp)，[bazi-mcp@0.1.0](https://registry.npmjs.org/bazi-mcp/0.1.0) | 原版 MCP 服务的八字排盘 | 436 | ISC | 45 | 15 | 5 | 已登记 |
| [命语 · Mingyu MCP](https://github.com/Brhiza/mingyu)，[mingyu-mcp@0.4.3](https://registry.npmjs.org/mingyu-mcp/0.4.3) | 原版 MCP 服务的八字与紫微排盘 | 634 | 运行包 AGPL-3.0-only。当前 GitHub 主仓标为 MIT | 45 | 14 | 5 | 已登记 |

太卜和命语在旧批各有一盘回执未知，Cantian AI 有一盘回执不完整。这三盘各含五题。六组均无已记录的明确弃答。旧批成绩文件 SHA-256 为 `70013ce1bac20cc2a99e7f9a9375e3c28e257a215cac4e565d5ca6e789329db5`。

新批取香港青年术数家协会 2011、2012、2015、2016 四届完整原题，共 20 盘、100 题。四届冠军按未删题的原始答对数分别为 8/15、8/15、15/35、23/35，合计 54/100。旧批只有 10 道题的题干与新卷相同，且所用模型和资金来源不同，所以新批复用旧答卷 0 份。

七个同宿主条件统一使用 gpt-6.2-astra/max、原生 Codex 和官方 Responses API 额度。每盘先分析、再提交答案，题目和选项保持原顺序。各组都能用同一项离线 Python，六个产品组每次另开一款产品，沿用旧批的功能范围。第七组使用自研 CLI，其排盘函数和两轮提示与既有直连自研组逐盘核对一致。主比较在七个原生 Codex 条件之间进行。另列同一自研 CLI 的纯 Responses 组，以观察更换宿主后的差异。模型自行决定是否调用工具。

截至 2026 年 12 月 11 日北京时间 13:57，七组已在无付费模型调用的试件中通过真实工具执行和结果回传。新试验仅放行赛博算命 Skill 的首盘。表中成绩均来自旧批，新百题须根据正式官方回执和独立评分另行报告。本页不分发第三方代码、命盘、个人资料或参考答案。
