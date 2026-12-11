# 模型在每个命盘选了什么

[逐题作答](answers.jsonl)包含 1,255 行。每行对应一个模型、一个运行条件、一次首答或另行登记的补测等阶段，以及一道题。共有 945 个具体选项、15 次明确弃答。其余 295 个题位保留原收件状态。题号可连接[公开试题索引](../../indices/items.jsonl)。每盘的 `position` 为 1 至 5，表示作答时的顺序。

| 数据范围 | 首答题位 | 另列题位 | 实收具体选项 | 明确弃答 |
|---|---:|---:|---:|---:|
| 冠军百题，四个 max 型号、GPT-6 Astra/high 三个条件、Astra/max 仅紫微工具 | 800 | 50 个技术补测 | 800 | 0 |
| 冠军百题，Step-5/max，Step Code、Codex、DSH 三个宿主 | 300 | 20 个技术补测、5 个提交前恢复、15 个宿主退出后的服务端终答 | 100 | 0 |
| 香港六例，Step-5/max 七政四余与人类图 | 60 | 七政四余 C011 的 5 个技术补测 | 45 | 15 |

OpenAI 百题的 800 个首次题位中有 750 个选项，另外 30 项中断、20 项无法确认。50 个补测选项都对应先前没有选项的题。八个条件各取首答，只有首答缺失时才用同条件的技术补测，最终每组都有 100 个选项。Step 三宿主的 100 个选项中，75 个来自宿主首答，10 个来自宿主技术补测，另有 15 个来自服务端迟到终答。宿主退出后的答卷始终单列。

香港六例使用[北京时间 17:31:16 的原始统计](../../sources/step-hk30-common-case.json)。Step 三宿主使用 2026 年 12 月 11 日北京时间 **17:40:00** 前写入的盲收文件，42 份文件的版本冻结在[收件清单](host-intake-lock.json)。同一宿主、阶段、命盘有专门的更正记录时，逐题表采用更正后的盲收结果，清单同时保留原记录摘要。其他百题组取已完成的独立判分批次。各组、各阶段的记录数、文件摘要列在[数据清单](manifest.json)。

## 查看一份原答

打开一条 `answered` 或 `abstain` 记录，取 `public_final.sha256`，即可在 [finals](finals/) 目录读取同名 JSON 文件。**192 份有选项或明确弃答的命盘终答均有对应文件**。不同命盘给出字节完全相同的答文时共用一个文件，去重后为 144 份。逐题表是我们依据既有盲收资料所作的结构化摘录。原答文件则按下列方式区分。

| `public_final.kind` | 命盘终答数 | 公开内容 |
|---|---:|---|
| `whole_file` | 78 | 原来保存在磁盘上的终答文件仅含选择，逐字节保留。`sha256` 与 `container_sha256` 相同。 |
| `verbatim_field` | 37 | 从收件 JSON 或宿主正式终答事件的指定字段取出完整终答文本，按 UTF-8 保存。外层收件文件另有摘要。 |
| `verbatim_json_fragment` | 74 | 从较长终答逐字摘出末尾含选择的 JSON，只公开这段 JSON。 |
| `verbatim_stream_text` | 3 | 按原顺序拼回服务端最后一轮公开终答文本片段。这三份答文在宿主退出后到达。 |

摘取程序要求每份原答中的五个选项与逐题盲收一致。允许的内容为固定 JSON 字段、题号或题序、选项字母，以及香港卷明确弃答的 `X`。收件原件中的人名、出生资料、题干、分析文字、请求和认证信息均不随此目录发布。供授权复核的 SHA-256 到原文件路径映射留在私有研究区。

## 逐题字段

- `suite`、`case_id`、`question_id` 标明题卷、命盘和冻结原题号。`host` 的 `official_api` 表示直连接口，`step_code`、`codex`、`dsh` 是 Step-5 的三个客户端。
- `model` 和 `effort` 记录型号与请求档位。`condition` 的 `self_cli` 表示开放自研排盘工具和离线 Python，`no_self_cli_python` 表示仅开放 Python，`self_cli_optimized` 另加事前固定的历史优化提示词，`ziwei_cli_only` 仅开放紫微工具和 Python。香港卷的 `qizheng_moira` 与 `human_design` 使用各自的预排盘。
- `phase` 将 `first`、`technical_makeup_v1`、`technical_presend_recovery_v1`、`service_only` 分开。最后两者分别为提交前故障后另行登记的恢复，以及服务端在宿主退出后才返回的终答。
- `status=answered` 时，`choice` 是原卷的选项字母。`abstain` 指模型明确弃答，`refused` 指收件记录判定拒答。两者的 `choice` 均为空。
- `interrupted` 为中断，`unconfirmed` 为提交或收件无法确认，`not_submitted` 为已确认未提交。`no_intake_in_snapshot` 指首答计划中有该题位，但在这次冻结的宿主盲收资料中没有记录，共 155 项。不能据此判断是否曾发送。它们的 `intake_sha256` 为空，`case_source_sha256` 指向公开题号索引。
- `scored=true` 表示已有评分记录覆盖该题位，包括按全卷固定分母计零的失收项。`false` 表示该题位没有对应评分记录，且收件状态为中断、确认未提交或快照无盲收件。`null` 表示找到了收件，但本次材料未确认其评分。`hit` 仅转录原有逐题对错记录。判分来源只存分组或分盘汇总时，此处保留 `null`；全表有 795 行保留了原裁判的逐题对错。导出时没有重新判题。
- `intake_sha256` 指向逐题选择或状态的来源文件，`scoring_source_sha256` 指向已有判分来源。`case_source_sha256` 是另行取得的单盘提交、回执、故障或题号索引摘要。`terminal_source_sha256` 是含终答文本的原始文件摘要，`terminal_state` 保留宿主盲收或故障收据明确给出的结束状态。缺少相应文件时留空。

## 工具使用记录

[工具调用表](tool-calls.jsonl)收录可以逐行核对的 3,101 次工具调用，来自冠军百题的 196 个模型、条件、阶段和命盘组合。每行保留题卷、模型、宿主、档位、条件、阶段、盘号、单盘调用序号、工具名、成功标志和源文件摘要。没有保留参数、命盘返回值、代码或模型分析。它记录工具调用次数，不能作为 API 请求次数、题目数或费用。没有相应日志的盘不产生此表记录。服务端迟到的终答沿用首答期间的工具调用。

## 复核和重新摘取

在仓库根目录用 Python 运行下面的命令。复核仅使用公开文件，检查题号、每盘五个题位、重复记录、终答摘要与选项，以及工具调用的归属。

~~~sh
python scripts/export_observed_model_answers.py --verify-public
~~~

持有原研究档案的读者可以离线重建。参数依次指向私有研究目录、命理基准本地构建目录、综合命理 555 磁盘收件目录。程序默认按本次宿主收件清单读取，未使用模型接口。需要保留原文件映射时，另给 `--private-index` 指定仓库外的文件。

~~~sh
python scripts/export_observed_model_answers.py --study PRIVATE_STUDY --local PRIVATE_BUILD --receipts PRIVATE_RECEIPTS --out REBUILT
python scripts/export_observed_model_answers.py --verify-public --out REBUILT
~~~

