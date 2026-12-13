# 从逐题答卷读懂历史实验

[命理赛事双盘对照 AI 基准集](../README.md)现行版有 **289 道赛事题**，另设 **588 道知识题**。开展新实验请从[国内主卷 94 题](china-time.md)和[双盘出卷指南](quickstart.md)开始。这里的 30 题、85 题和 100 题来自筛选前的不同试卷，各自保留原题号和分母。

[香港六例逐题比较](#同样答对-9-题换盘后改选了-21-题) · [四届百题与冠军](#四届百题怎样与冠军比较) · [工具和提示词](#工具和提示词改变了哪些结果) · [更多试卷和题源](#更多试卷和题源)

## 同样答对 9 题，换盘后改选了 21 题

在[香港六例实验](step-hk30-six-case-results.md)中，Step-5 使用 max 档，分别看子平八字盘和紫微斗数盘。每组都是 6 个命例，每例 5 题。两组的共同资料、问题、选项顺序和系统指令相同，**30 题全部收到首答，均未使用补测**。

按[原题号逐题配对](../data/sources/step-hk30-six-case-items.csv)，两个 9/30 只有 3 题共同答对。换盘后有 6 题由对变错、6 题由错变对，另有 9 题改选了不同的错误选项。合计 21 题改变了选择，12 题改变了得分。

| 八字卷与紫微卷的选择 | 题数 | 原题号 |
| --- | ---: | --- |
| 都答对 | 3 | Q052、Q396、Q429 |
| 只有八字组答对 | 6 | Q051、Q426、Q427、Q430、Q523、Q525 |
| 只有紫微组答对 | 6 | Q046、Q047、Q049、Q399、Q520、Q521 |
| 都答错，选项不同 | 9 | Q048、Q050、Q053、Q054、Q397、Q398、Q400、Q428、Q522 |
| 都答错，选项相同 | 6 | Q045、Q516、Q517、Q518、Q519、Q524 |

例如，2013 年第 8 题 `Q047` 问学历。八字组选择了 B「预科毕业」，紫微组选择了 C「大学以上」，比赛认可 C。紧接着的 `Q048` 中，八字组选 C，紫微组选 D，比赛认可 A。这两题都改了选择，只有第一题的分数发生变化。[当届题源](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/data/hkjfma_2013.json) · [原题编号索引](../data/indices/items.jsonl)

### 用公开文件复核

在仓库根目录启动 Python，运行下面的代码。只需标准库和仓库里的 CSV，无需下载赛题或调用模型。代码只取两种盘的首次有效选择，以命例和原题号配对。这里能直接比较字母，因为本次实验两组的选项顺序相同。

```python
import csv
from pathlib import Path

answers = {"子平八字盘": {}, "紫微斗数盘": {}}
path = Path("data/sources/step-hk30-six-case-items.csv")
with path.open(encoding="utf-8-sig", newline="") as stream:
    for row in csv.DictReader(stream):
        track = row["配置"]
        if track not in answers or row["阶段"] != "首次":
            continue
        key = (row["命例"], row["原题号"])
        assert key not in answers[track] and row["作答"] == "选答"
        answers[track][key] = (row["所选项"], row["认可答案"])

bazi, ziwei = answers["子平八字盘"], answers["紫微斗数盘"]
assert bazi.keys() == ziwei.keys() and len(bazi) == 30
changed, changed_both_wrong = [], []
bazi_hits = ziwei_hits = 0
for key, (left, expected) in bazi.items():
    right, reference = ziwei[key]
    assert expected == reference
    accepted = expected.split("/")
    bazi_hits += left in accepted
    ziwei_hits += right in accepted
    if left != right:
        changed.append(key[1])
        if left not in accepted and right not in accepted:
            changed_both_wrong.append(key[1])

print(bazi_hits, ziwei_hits, len(changed), len(changed_both_wrong))
print(changed)
```

第一行应为 `9 9 21 9`，第二行列出 21 个改选题号。要核对[完整实验报告](step-hk30-six-case-results.md)和逐题表是否与[公开记录](../data/sources/step-hk30-six-case-results.json)一致，在终端运行 `python scripts/build_step_hk30_six_case_results.py --check`。

### 哪些结果用到了补测

同一轮共有 20 种盘面或生日算法，其中 12 种收齐六例首答，6 种通过技术补测补齐，另有 2 种仍缺一例。无盘对照单列。韩国唐四柱首答命中 10/30，人类图命中 5/30、明确弃答 15 题，无盘对照 30 题全部弃答。七政四余补测 `C011` 后命中 6/30。[各组首答、补测及缺答明细](step-hk30-six-case-results.md#单独登记的技术补测)

每组只有一次首答，未通过同条件反复作答估计模型自身的波动。新版改为每题独立发送，旧六例中的部分题已在[复核时移出](contest-review.md)，因此保留旧卷成绩供同条件对照。

## 四届百题怎样与冠军比较

2011、2012、2015、2016 年的完整原卷合计 20 个命例、100 题。[GPT-6.2 Astra/max 只使用紫微工具和离线 Python](ziwei-100.md)时，首答 100 题全部有效，答对 50 题。四届冠军在对应原题上合计答对 54 题。2012 年并列冠军原始分相同，该届只计一次。按当届赛事去掉最高、最低盘等规则计算，冠军合计 45/80。

| 对照范围 | 命例 | 题数 | 对应冠军的原始命中数 |
| --- | ---: | ---: | ---: |
| 有逐盘得分依据的八字命题 | 16 | 80 | 46/80 |
| 有逐盘得分依据的紫微命题 | 9 | 45 | 25/45 |
| 四届完整原卷 | 20 | 100 | 54/100 |

三份卷有重合。八字、紫微的归类依据是命题人公开的命题方法。参赛者实际采用什么方法，按当年记载处理。2015 年冠军答对 15/35，获奖表保留了每盘得分，可进一步拆为八字命题 11/25、紫微命题 4/10。只公布年度总分的届次，仅比较整卷成绩。

[历史试卷](papers.md) · [旧版出卷命令](legacy-quickstart.md) · [各届人类成绩](human-baselines.md) · [评分方法](evaluation.md) · [原始答卷与证据](../data/README.md)

## 工具和提示词改变了哪些结果

同一模型在相同百题上使用不同工具时，先看两组都交回有效选择的题。比如 GPT-6.2 Astra/max 使用八字、紫微工具和离线 Python 时，首答收到 90 个有效选项，答对 36 题。另有 10 题因技术故障未收到答案，补测答对 2 题。[逐题回答和阶段记录](../data/raw/model-runs/README.md)把这两轮分开保存。

| GPT-6.2 Astra/max 的工具范围 | 首答命中 / 计划题数 | 两组均有效的 90 题 | 加入技术补测后 |
| --- | ---: | ---: | ---: |
| 仅紫微工具与离线 Python | 50/100 | 47/90 | 无需补测 |
| 八字、紫微工具与离线 Python | 36/100 | 36/90 | 38/100 |

在共同的 90 道题中，双方都对 33 题，只有紫微组答对 14 题，只有混合工具组答对 3 题。模型自行选择查询内容，另有一盘的背景标题删除了术数名。具体查询次数、输入差别和分组结果见[紫微百题报告](ziwei-100.md)。

**位置偏差。** 旧版百题若每题都选 B，恰好也是 38/100。其中 2015 年 35 题里有 18 题接受 B。恒选 B 和采用补测后的混合工具组，仅 14 题共同答对。按每道题的选项等概率猜答，期望为 24.5/100。[各届答案位置](answer-positions.md) · [原序复答与换序](option-order.md) · [换序结果](option-order-results.md)

**提示词。** 在 GPT-6 Astra/high 的另一组实验中，计入技术补测后，仅用离线 Python 命中 43/100，增加自研命理 CLI 后为 42/100，再使用优化提示词为 44/100。后两组之间有 9 题从错变对，7 题从对变错。优化过程见过部分相近题目，按命盘重抽得到的分差区间为 −5 至 +9 个百分点。[各组首答与补测明细](results-100.md)

**不同排盘产品。** 在旧版 50 题里，GPT-6 Luna 使用六款公开工具分别答对 14 至 20 题。Step-5/max 的冠军百题实验另设七组，每组只开放其中一款产品或自研 CLI。140 份首试中有 76 份收到终答。七组使用相同规则且都有有效选择的 20 道题里，自研 CLI 命中 6 题，六款工具各命中 5 至 7 题。[工具版本和比较条件](six-native-products.md) · [逐题首答与工具记录](../data/step-native-products/README.md)

## 更多试卷和题源

### 换盘、换工具和换题型

| 比较内容 | 可查到的记录 |
| --- | --- |
| 跨体系换盘 | [六例另 12 组输入](atlas-step.md)以及[七政四余](qizheng.md)、[人类图](human-design.md)等方法。[159 项资料目录](coverage-index.md)区分文献、分支、可排盘方法和已有答卷 |
| 有冠军成绩的年度卷 | [Step-5 六组答卷](../data/step-champion/README.md)包含 540 个首答题位和 20 个技术补测题位。2016 年同 35 题，七政四余命中 14 题，人类图命中 3 题、弃答 25 题，冠军命中 23 题 |
| 宿主与检索 | [Step Code、Codex 和 DSH](step.md)记录同一模型通过不同客户端使用工具的表现。[古籍检索实验](classic-rag-100-stage.md)与[原文片段和查询](../data/classic-rag/README.md)可对应查看 |
| 选项位置与猜答 | [印度 AstroSage 19 期](atlas-india.md)原序恒选 A 命中 8/19，轮换四个位置后平均为 25%。[百题联合计分](chance-control.md)将不同命盘的两三道题组成 49 组，均匀猜答期望通过约 2.8 组 |
| 其他题型 | [不给选项的 11 道年份题](year-response.md)要求直接填年份。[排盘计算卷](ai-chart-comparison.md)核对四柱、星位和宫头。[基础知识 405 题](atlas-knowledge.md)与[跨地区知识 183 题](atlas-world.md)单独报告 |
| 其他题库 | [与 Fate-Bench 对齐的 81 题](atlas-sources.md)中，50 题有可对应的冠军总分，冠军合计命中 31 题 |

### 比赛原件与人类作答

香港赛事的基础转写来自 [BaziQA](https://github.com/ChenJiangxi/BaziQA)，包括 17 届比赛的 555 道题。依据主办方场刊、获奖表和原卷，13 届共 429 题可查冠军的整卷原始命中数，其中 4 届共 155 题还有逐盘得分。[2025 年颁奖场刊](https://hkjfma.org/?p=13600)记录冠军命中 32/40。[2019 年的统计表](https://hkjfma.org/?page_id=9961)还保留了同一命盘 5 道题各 508 份作答的分布。

[香港 2023 年获奖表与两场论坛赛答卷](contest-responses.md)可用于核对模型和更多参赛者的成绩。GPT-6.2 Astra/max 使用自研 CLI 在香港当届按原规则得 14/30，与 12 位亚军同分。两场论坛赛共 19 道原题，另有[59 份答卷、579 条逐题记录](../data/raw/domestic-contests/README.md)。[乾网 2015 年的冠军卷](external-evidence.md)中，9 道单选命中 5 题，含分析题的原赛总分为 47/100。

[台湾国际紫微学会 2023 年比赛](iszn.md)公开了 13 个命盘、40 道题和 159 条成绩记录。答题时仅提供盘图、题干和选项，裁去答案与讲解。原赛最高分为 67.5 分，主办方未列逐题分值，保留原分。另有[伦敦占星学会六轮读者赛](london-contests.md)留存原刊题面、揭晓和投稿记录，其中 1930 年的一道开放题保留了 13 份答卷的分层统计。

[原题来源与本地重建](source-catalog.md) · [已归档的数据版本](https://github.com/Han-1413141/mingli-paired-bench/releases/tag/data-2026-12-11) · [数据卡](../DATA_CARD.md) · [引用与许可](provenance-and-rights.md)
