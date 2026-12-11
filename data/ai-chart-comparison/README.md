# 排盘原题、作答与评分数据

这里可以下载 FateSign 的 12 道八字原题，查看 Step-5 的首次作答，或复算 13 款历史模型在同一批题上的中文规则提示成绩。[实验方法与成绩表](../../docs/ai-chart-comparison.md)说明两套卷的来源和各组分母。

| 文件 | 收录内容 | 如何使用 |
| --- | --- | --- |
| [FateSign 原始案例文件](fatesign-1.0.0/cases.json) | 12 个历法边界案例，含输入、计算规则与标准四柱。完整文件与上游 Git 字节相同 | 用条目中的 `id` 对应下列文件的 `case_id`。作者给出的未知时柱为 `null` |
| [Step-5 首次作答与逐字段计分](step5-first-attempts.jsonl) | 20 行，FateSign 12 题、真实出生 8 题。全部有 HTTP 200，15 题收到终答 | `fields` 区分 `correct`、`incorrect`、`no_answer`。整题命中数按 `score_status=correct` 统计。技术失收和达到上限均计入预定分母 |
| [Step-5 在 FateSign 12 题的可见答文](step5-fatesign-visible-answers.jsonl) | 9 份完整答文，3 个达到输出上限的空结果。保留答错的两份原答 | `first_answer` 是已发送给使用者的终答正文，未收到正文时为 `null`。`visible_answer_sha256` 按解码后的原文 UTF-8 字节计算。原题提示与上游某行的 `prompt` 完全相同，该行号和提示的 SHA-256 附于同一条记录 |
| [首次缺答的五题独立补测](step5-technical-makeup-v1.jsonl) | 每题只补一次，2 份终答、2 次达到输出上限、1 次 HTTP 503。纽约夏令时题附补测可见原文，真实出生卷仅列字段对错 | 作为独立批次统计，保留全部首次结果。补测未指定输出上限时，`requested_output_limit` 为 `null` |
| [13 款历史模型的中文规则组](fatesign-2026-11-23-zh-spec-results.jsonl) | 2026 年 11 月 23 日原作者发布的 468 次作答。每款模型 12 题，每题 3 次 | 按 `model`、`case_id`、`run` 查题。每行保留整题状态、答对柱数、可确定柱数、原生停止原因及对应的原始文件行号 |
| [同题本地程序计算结果](fatesign-local-engine-results.jsonl) | 每道边界题分别用默认 CLI、换算后 CLI、换算后 lunar-python 计算，共 36 行 | `supported` 表示接口接收该输入。`output_pillars` 为实际输出，`whole_correct` 为整题结果。`fields_correct` 只列已知柱 |
| [来源和文件指纹](source-manifest.json) | FateSign 固定提交、六份上游文件的 Git blob ID、SHA-256、字节数、官方链接，以及本次两份题卷的冻结哈希 | 所有 `source_raw_line`、`source_scored_line` 和 `same_prompt_upstream_raw_line` 都从 1 开始计数，按固定提交的 JSONL 原序定位 |

## 来源与许可证

**BaZi Calculation Benchmark** 由 FateSign（Hyperflops G.K.）制作。[项目说明](https://fatesign.com/en/methodology/benchmark/) · [原始仓库固定版本](https://github.com/StarProtocolTeam/bazi-benchmark/tree/c8187ee0dc458bc209d3144374328c60ca3456e5) · [原作者引用信息](fatesign-1.0.0/CITATION.cff)。

[FateSign 数据许可原文](fatesign-1.0.0/LICENSE-DATA.md)明确将 `cases.json` 试题和上游 README 的案例表置于 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 下。这里原样附上案例文件、数据许可、引用文件及该许可原文所链接的[代码许可证](fatesign-1.0.0/LICENSE)。项目代码的 MIT 许可与试题许可分别适用。

历史模型的[原始提示和回答](https://github.com/StarProtocolTeam/bazi-benchmark/blob/c8187ee0dc458bc209d3144374328c60ca3456e5/llm-eval/results/2026-11-23/raw.jsonl)与[作者逐条评分](https://github.com/StarProtocolTeam/bazi-benchmark/blob/c8187ee0dc458bc209d3144374328c60ca3456e5/llm-eval/results/2026-11-23/scored.jsonl)可按固定版本查阅。上游数据许可明列的范围不包括这些模型答卷。本目录只从中整理评分事实、计数和行号，未打包其原始回答、推理内容或提示全文。Step-5 的 9 份可见终答取自本项目对公开边界案例的独立实测，与上述历史模型原件分别提供。

真实出生卷使用紫微斗数学堂的比赛原盘和附有出生资料来源记录的两份西洋占星原盘。真实命例只发布题号、术数、收件情况及字段对错，不发布可供重建个人出生资料的题面、完整盘面值或终答。R01、R02、R03 各代表一个命例，每例各出一道八字题和一道紫微题。R04 和 R05 各出一道西洋占星题。本次排盘测量不考查个人生平或事件预测。
