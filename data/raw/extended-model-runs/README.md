# 扩展文字、音频与实时模型的逐题原答

2026 年 12 月 11 日北京时间 15:11 账户停付。文字组 19 个型号交回 23 盘，115 个有效选择中答对 23 个。跨模态组 7 个型号交回 15 盘，75 个题位中答对 13 个。其中 63 个题位有有效选择，2 个明确答 X，10 个没有有效选项。两组均使用 2011、2012、2015、2016 四届的同一套 100 题，均无型号完成本组全卷。

| 逐题下载 | 扩展文字（27 个型号） | 跨模态（16 个型号与条件组合） |
| --- | --- | --- |
| 收到终答，含原选择及判分 | [115 行](text/received.csv) | [75 行](multimodal/received.csv) |
| 已尝试，未收到可判分终答 | [15 行](text/attempted-without-final.csv) | [30 行](multimodal/attempted-without-final.csv) |
| 停付前未派发 | [2,570 行](text/not-dispatched.csv) | [1,495 行](multimodal/not-dispatched.csv) |
| 已尝试各盘的原件指纹及选项摘录地址 | [26 盘](text/case-evidence.csv) | [21 盘](multimodal/case-evidence.csv) |

每行代表一个型号在一个实验条件下的一道题。同一道题可能由几个型号作答。用 `model`、`condition`、`case_id` 关联逐盘原件，用 `question_id` 区分同盘的五道题。已尝试的盘均为第一次施测，`attempt_number` 为 1。每盘的对话轮次和工具调用均属于这一次施测。未派发的题没有尝试编号。`year` 为比赛年份。

## 如何读取选项与状态

- `choice` 是模型给出的选项字母，`hit` 是独立评分人的判定，1 表示答对，0 表示未答对。跨模态终答中明确写了 X 的题保留 X，未给有效选项的题留空，这两类在收卷成绩中都记 0。
- 未收到终答和未派发的题，`choice`、`hit` 均留空。文字组 `stage1_only` 表示只做了第一阶段，`submitted_final_without_native_completion` 表示已提交后续作答请求，但事件流未返回完整终答。
- 跨模态组的 6 盘未取得可判分终答。其中 `native_second_turn_empty` 是第二轮完成但没有最终文字（1 盘），`submitted_unknown` 是提交后的状态未知（3 盘），`incomplete_no_second_turn` 是只有首轮记录（1 盘），`request_rejected` 是接口拒绝（1 盘）。`not_submitted` 和文字组的 `undispatched` 指未派发。
- 文字组 `self_cli` 是允许使用自研排盘 CLI 和离线 Python 的条件。推理档位见 `effort`，固定档留空。跨模态组无工具，且没有登记可比的推理档位。`audio_chat_native_speech` 是文字题面、原生语音作答并附转写，`realtime_text` 是实时文字输入输出，`live_spoken_transcript` 是 Live 文字题面加静音输入，`audio_chat_text` 是 Chat Audio 纯文字请求。`control_ordinary` 和 `control_live` 分别是普通及 Live 题面的纯文字参照。

## 如何核对原件

[文字组的 23 段选项原文](text/options/)和[跨模态组的 13 段选项原文](multimodal/options/)均从第二阶段终答中逐字节截取，保留模型原有的空格、换行与选项，不补写为统一格式。两份文字终答本身就只有选项 JSON，其余文件均为摘录。跨模态另外两盘收到终答，但没有符合封存判分格式的选项 JSON，分别是 `gpt-audio-1.5` 和 `gpt-realtime-mini-2025-12-15` 的 C004。每盘五行仍列在收卷表内。

逐盘索引的 `source_sha256` 是文字组原始收件文件（`answer.json` 或 `failure.json`）、跨模态组原始收件凭条（`receipt.json`）的 SHA-256。`final_text_sha256` 在文字组按 `answer.json` 中模型可见终答字段 `provider.answer` 解码后的 UTF-8 字节计算，在跨模态组按原始第二轮终答或转写文件 `round-2.txt` 的字节计算。`excerpt_file` 相对于本组目录，`offset_utf8` 是摘录在该终答字节串中从 0 开始的位置，`excerpt_bytes` 是长度，`excerpt_sha256` 是摘录指纹。音频组另列已归档第二轮 WAV 的 `final_audio_sha256`。语音、含个人经历的完整转写、请求、服务凭据及模型内部推理均未收入公开文件。

收卷数据沿用已封存的逐题判分。导出程序核对了原始收件与判分文件的指纹、题号和选项，未重发试题。参见[文字组实验说明](../../../docs/text-models-at-stop.md)、[跨模态实验说明](../../../docs/multimodal-at-stop.md)和[本地档案导出程序](../../../scripts/export_extended_answers.py)。
