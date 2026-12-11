# Step-5 三宿主独立判分

三个客户端按相同的赛事题序作答。每个宿主各有 20 盘、100 道首答题位。`host` 取 `step_code`、`codex`、`dsh`。下面的表只发布盘号、题号、宿主、阶段、收件状态、选项字母和判分；校验所需的匿名文件摘要另存。成绩与实验条件见[三宿主实测](../../docs/step.md)。

| 文件 | 用法 |
|---|---|
| [first.csv](first.csv) | 全部 300 个首答题位。每个宿主的每题只出现一次。 |
| [common-first.csv](common-first.csv) | 三个宿主均收到有效首答的原题，每题一行，可直接比较三个选择和三个判分。 |
| [supplements.csv](supplements.csv) | 已登记技术补测、提交前故障恢复、宿主退出后服务端才返回的答卷。三类都未追加到首答。 |
| [summary.json](summary.json) | 各宿主首答覆盖与成绩、三方共同题及按两两组合统计的相同选择、双方答对与单方答对数。 |
| [provenance.json](provenance.json) | 最终盲收清单、逐盘判定、冻结赛事数据、独立组织方答案表和四份本次导出文件的 SHA-256。 |

`first` 为宿主首次作答。`technical_makeup_v1` 是登记的技术补测，`technical_presend_recovery_v1` 是提交前故障后的恢复，`service_only` 是服务端晚到终答。未交回选项时，`choice` 和 `hit` 同时留空，`receipt_status` 保留原盲收原因。`answered` 表示选项有效，`interrupted` 表示中断，`unconfirmed` 表示没有核实终答，`refused` 包含服务端拒答或过滤，`not_submitted` 表示提交前停止。前三个宿主列的共同题只取 `first`。

每题获认可的选项直接取自 [BaziQA 固定提交](https://github.com/ChenJiangxi/BaziQA/tree/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/data)所收的赛事记录。导出程序按[冻结的 Git 对象标识](../indices/source_lock.json)核验四届赛事文件，以年份和赛事原题序关联[公开原题编号](../indices/items.jsonl)，再与组织方事前留存的答案表逐题核对。2015 年第 18 题 Q108 接受 B 和 D。选中任一认可选项记 `1`，其他有效选择记 `0`。全卷命中数以每宿主计划的 100 题为分母；比较选项时仅取实际交卷的共同题。历史赛事公开材料由原来源保存。

首答封存后的另一次五盘技术补测共有 25 个有效选项。该批[原始终答、独立判分和共同题对照](makeup-v2/README.md)单独存放，未改写本目录的首答或旧补测表。

## 离线复核

只需 Python 标准库。在仓库根目录运行第一条命令即可验证文件摘要、300 个首答题位、三方共同题及各项统计。已有锁定版本的 BaziQA 仓库时，第二条命令还会从赛事文件逐题核对答案。

~~~sh
python data/step-hosts/compare.py
python data/step-hosts/compare.py --upstream BAZIQA_CHECKOUT
~~~

持有私有收件原件的复核者可以重新导出。将 `--as-of` 设为 `summary.json` 中的时点，以固定服务端迟到答卷的收录范围。在每个宿主的首答清单中，程序按每盘的文件指针和摘要读取，包括独立收件更正的命盘。服务端晚到单元须有宿主未收到终答的明确记录。

~~~sh
python data/step-hosts/compare.py --blind-intake ORIGINAL_INTAKES --organizer-keys ORGANIZER_KEYS_JSONL --upstream BAZIQA_CHECKOUT --as-of SNAPSHOT_TIME_WITH_OFFSET --folder REBUILT
~~~

