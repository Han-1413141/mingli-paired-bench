# 双轨出卷与计分

同一个出生盘的两组受试者回答同一套题。八字组看四柱和大运，紫微组看五行局和十二宫。两组共用题目、赛前中性提示、参考年份、场景指令、模型版本和答题预算。这里的正确率表示与赛事参考答案一致的比例。原题已经公开，成绩会受到训练材料重合、排盘方法和题目所含信息的影响。

## 选择题卷

同题双盘百题用 `human_paired100`（基础题库名 `champion100`），含 2011、2012、2015、2016 年全卷，20 盘、100 题，逐盘保留原题序和原选项顺序。人类冠军原始得分合计 54/100，按各届赛事规则为 45/80。这是四位当届冠军的成绩合计。资料未保留完整逐题作答，不能给它计算与模型的逐题翻转数。另有两份按原命题方法和已发表冠军盘分建立的赛事卷，八字 80 题、紫微 45 题，对应参照为 46/80 和 25/45。百题里的严格双轨子集 `human_paired_strict85` 保留 17 盘、85 题和对应冠军的 46/85。母库的 `paired_strict` 则含 511 题，可用于扩大测试；54/100 仅对应完整原卷。

在仓库根目录运行下列命令。需要 Python 3.10 或以上，计分和统计使用标准库。本地数据编译及净盘生成见项目首页。示范目录仅含虚构内容，直接可跑。

```console
python -m pip install -e .
python examples/run_demo.py --out ../paired-demo
python -m mingli_paired.views prepare --root ../local-data --subset champion100 --track bazi --out ../run-bazi
python -m mingli_paired.views prepare --root ../local-data --subset champion100 --track ziwei --out ../run-ziwei
python -m mingli_paired.views split --root ../local-data --subset paired_strict --seed 20261210 --dev-percent 20 --out ../split.json
```

每个 `packets/Cxxx.json` 是一份独立试卷，只含本盘编号、参考年份、本组净盘、已核定的共同赛事提示以及本盘题目。题序按来源题号，承接前题的项目须随先行题呈现；例如冠军卷 Q110 引用 Q109。程序拒绝缺少所需前题的子集。题面需在本地合法重建。无出生时刻而不能双排的命例不进入严格双轨组，完整来源题库仍保留它。若指定卷包含尚未生成的净盘，出卷会停止。

**哪些赛前提示进入双轨。** 默认 `--context-policy neutral-facts`。程序核验来源年度文件的 Git 对象、盘号、年份和整段原文摘要，随后只提取经过逐项核对的中性事实。两轨收到相同文字。适用盘号为 C004、C019、C022、C023、C028、C055、C059、C063、C069、C076。C004 去掉标题末尾的术数名，C028 去掉定盘题头，C069 只取家庭排行与出生地两项。C031 的八字运程、流派计算要求、出题人履历、时辰核定过程及与作答无关的身份文字，均不作为两轨共有提示。C013 无出生时刻，无法生成双轨净盘。未审定的其他来源不自动传入背景或备注。

这里复用原题与原选项，统一后的净盘、信息范围和答题环境与当年现场有别。汇报冠军对照时应标明使用了哪些提示。敏感性分析可加 `--context-policy chart-only`，省去全部赛前事实提示。两种方法应使用同一提示政策，在不同的新目录生成。卷面摘要和题源内容摘要均覆盖实际呈现的提示；不会覆盖已经存在的试卷目录。

**作答隔离。** 每一盘、每一轨、每一次复测均开空白会话，只交给受试者该盘的一份 JSON。裁判保管 `keys.jsonl`、全卷清单、来源、另一轨净盘与历史输出。工具若开放，限定为当前盘、当前术数的只读接口。执行环境不得挂载全题库、裁判目录或其他单元的收件，不开放原题检索；单独建文件夹不能替代权限隔离。固定提示词、模型和版本、推理档位、工具清单和版本、超时、轮次、预算、补测条件及输入摘要。可用的单选回复约定为“按题号给出一个显示字母；明确放弃则写弃答”。工具只做离线出卷、转录和计分，不启动受试进程。

**开发与测试划分。** 按 `split_cluster` 作确定性分配。题库编译器将相同出生日期或同一赛事组涉及的记录连在一起，取传递关系后确定组号。同一命盘全部问题、两个方法和所有排列都继承该组。固定数据版本与种子时，一个组在不同子集中保持同样归属。20% 是组的分配概率，小卷的实际题数比例会不同，也可能产生空分区。生成的 `split.json` 列两侧的题号，按该清单筛选开发材料。同生日归组是防止信息泄漏的控制，不能用于认定自然人身份。

## 原序与换序

原序卷是人类成绩、已发表同卷结果及新作答并列时的共同条件。研究位置影响时另开 `balanced` 组。按选项数量分别分块，使用固定种子决定题在块中的位置及原字母的基准排列，然后逐题循环移动。完整的大小为 k 的块让每个原位置出现在每个显示位置恰好一次，末块计数最多相差一。算法不读答案，不会强制正确答案字母均匀。依赖“上述各项”等位置的题保持原序。显示为 A 的内容在裁判文件中仍有固定身份，例如原题 T01 的 C 始终为 `T01.C`。

```console
python -m mingli_paired.views prepare --root ../local-data --subset champion100 --track bazi --form balanced --seed 20261210 --out ../run-balanced
python -m mingli_paired.views prepare --root ../local-data --subset champion100 --track bazi --form balanced --seed 20261210 --rotation 1 --out ../run-rot1
python -m mingli_paired.scoring order --keys ../local-data/keys.jsonl --left-form ../run-bazi/form.json --left-answers ../first.json --right-form ../run-balanced/form.json --right-answers ../reordered.json
```

换序分析在同一术数、同一盘面和同一原题内容下进行，只对确实改变次序的题统计前后命中、双方有效数和所选内容是否一致；原序未变的题另计。k 选题要覆盖全部位置，运行该组从 0 到 k−1 的轮换，其他长度分层分析。独立同序复测用于估计自然波动，重复题始终沿用同一题号。冠军没有参与这些重排测验。

## 登记作答与计分

每份答卷用 `form.json` 中的 `form_id` 绑定实际题面与盘面。只传显示字母，A–E 按该题实际 2–5 个选项取用。转录单元应保存原始回执和最终选择。裁判评分前封存输入、答文及运行配置摘要。一份 JSON 可按以下格式编写，示例中的编号及选择均为虚构。

```json
{
  "form_id": "<当前卷的 SHA-256>",
  "rows": [
    {"item_id": "T01", "status": "answered", "choice": "B"},
    {"item_id": "T02", "status": "abstain"}
  ]
}
```

也可用 JSONL，每行均带同一个有效 `form_id`。当前卷的所有计划题位都在分母中。遗漏行计为 `missing`。越卷、重复行、错盘号与自相矛盾的状态会报错。条件或轮次不同的回答分别建批，每题每轮只接收一条终答。

| 终态 | 记法与得分 |
|---|---|
| `answered` | 唯一最终选项。还原到原选项后，命中任一认可项得该题分，否则得零。E 可为有效项。 |
| `abstain`、`refused` | 明确弃答或拒答，分别计数，得零。 |
| `invalid` | 无法解析、出现多个最终选项或字母越界，得零。单选题有多个认可答案时仍只允许选一个。 |
| `missing`、`not_submitted` | 没有该题作答或明确未派发，分别计数，得零。 |
| `technical_failure`、`unconfirmed` | 已核定的技术失败与回执终态未知，分别计数，得零。未知提交保留，不重发。 |

```console
python -m mingli_paired.scoring score --form ../run-bazi/form.json --keys ../local-data/keys.jsonl --answers ../first.json --out ../score.json
python -m mingli_paired.scoring compare --keys ../local-data/keys.jsonl --left-form ../run-bazi/form.json --left-answers ../first.json --right-form ../run-ziwei/form.json --right-answers ../second.json --out ../paired.json
python -m mingli_paired.scoring baseline --root ../local-data --subset champion100
```

报告同时给出命中数/计划题数、有效单选数/计划题数（覆盖率）、命中数/有效单选数，以及各状态的数量。零分母显示为 `null`。BaziQA 每题一分。四届百题另列赛事计分，2011 和 2012 年保留三组全部成绩，2015 和 2016 年分别从七组中去掉一个最高和一个最低的组分，各届满分依次是 15、15、25、25。并列时去掉一个相应值，结果不变。此表只对齐全的百题原序卷产生。

独立来源按原规则登记。单选题可以用 `items.jsonl` 的 `weight` 指定每题满分（正整数，省略为 1），例如 10 或 20。报告同时保留答对几题、实际取得几分与可能的总分。多选、开放题或主观题需单独注册和判分；通用入口拒绝 `response_format` 为多选及 `score_eligible=false` 的项目。赛事混合得分、人类整届成绩及只取可机判单选题的分数各列各的分母。单题权重不能代替某届去掉最高最低组的赛事规则。

独立赛事若只提供原盘图，可用 `python -m mingli_paired.views register-source --items ../external/items.jsonl --label original-event --out ../source-form.json` 冻结原序、题号、题权重和本地题目清单摘要，再把登记文件交给上述 `score` 命令。此入口接受标记为 `single_select` 或 `single_choice` 的试题，裁判可用单个 `answer` 或 `accepted_answers` 数组给键。它不重排原盘、不生成双轨试卷，也不把不同来源的赛事分数合在一起。紫微研习社第九期计分文字与图示存在冲突，该期只比较逐题正确率。登记的原文和权重用于复核，不能据此复原当届正式榜单。

**技术补测。** 先按原始凭据盲查，确认终态是未产生有效内容的网络或进程中断，登记本次补测的题号、试次、预算和证据。原作答的遗漏、弃答、拒答、无效、已答错以及未知提交不进入补测名单。已知鉴权或付费失败也不能写成网络中断。备份原始收件与证据文件，外部核对证据摘要后再判分。

`score` 可另接 `--eligibility ../eligible.json --makeup-answers ../makeup.json`。资格文件包含 `form_id`、原答卷文件字节的 `original_sha256` 和 `eligible` 数组；每行给出 `item_id`、`reason`（`network_interruption` 或 `process_interruption`）和 `evidence_sha256`。补测答卷仍绑定同一卷，不能加入非名单题。报告保留首答不变，单列有资格题位上的补测成绩与采用有效补测选择后的全卷成绩。程序校验登记和资格，不自动认证断流原因，也不执行重发。

## 配对、区间与基线

双轨对照先核验原题、显示顺序、选项映射及题号相同，再列两边均对、仅左对、仅右对、两边均未命中。分差为右减左，以百分点表示，分别报告全计划题位及双方都给出有效选择的题位。后一种分母会随覆盖变化。若两边选择多来自不同事件和个性问题，不能把某位命主的五道题当成五个独立出生盘。工具按盘成对有放回重抽。同出生日期或同赛事组若涉及多个盘号，则按构建时的同一 `split_cluster` 共同抽入，报告分别给出命盘数和抽样组数。每次保留入样组的全部题，用当次题数重算分差；默认 4,000 次、种子 20261210，以 2.5% 与 97.5% 分位数给出区间。只有一个有效抽样组时不计算区间。分差和区间按题计数，外部题的加权总分在左右组各自摘要中列出。只有同等模型与宿主配置下的差异才能解释为所测两种输入条件的比较。

[四届百题机会基线](../data/champion100_opportunity.json)来自冻结题键。逐题均匀抽一个选项时，该题命中概率是认可选项数除以选项数；100 题期望答对 24.5 题。始终选原序 A 实得 17/100，赛事计分为 14/80。这两项都没有调用模型。合成示范检验文件和程序能否衔接，结果不进排行榜。已经封存的人类与模型成绩另见项目成绩表。
