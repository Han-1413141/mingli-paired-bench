# 五盘一次性技术补测

Step-5/max 在自研排盘 CLI 条件下完成五个已登记的单盘补测，新增 25 个有效选项、7 个命中。Step Code 为 3/5，Codex 为 4/10，DSH 为 0/10。五盘每盘实际向服务端提交一次。另有三个启动过程在本地发送请求前结束，没有形成模型作答。

| 数据 | 用途 |
|---|---|
| [choices.csv](choices.csv) | 只列本批 25 个选择及命中，保留对应宿主的首答收件状态。 |
| [finals/](finals/) | 五份宿主原终答的 `text` 字段，按 UTF-8 原样保存。每份只含五个原题号及选项字母，不含宿主会话标识。 |
| [common-items.csv](common-items.csv) | 三方共同题的逐题对照。每个宿主均列明选项、命中以及选项来自首答还是哪一次补测。 |
| [scores.json](scores.json) | 各宿主、各盘新增成绩，以及三种统计范围下的完整分子、分母。 |
| [provenance.json](provenance.json) | 登记、归档、收件、原终答容器、公开终答、赛事题键及导出文件的 SHA-256。 |

首答仍见 [first.csv](../first.csv)，此前的补测及服务端迟到答卷仍见 [supplements.csv](../supplements.csv)。本批按 SHA-256 验证收件包和独立盲收清单，逐题核对收件表、盲收原件和宿主原终答中的选择。判分沿用四届赛事认可答案和组织方独立留存的题键。

`first` 只比较三方都取得有效首答的 25 题。`first_plus_v2` 加入本批后，三方共有 35 题。`first_plus_all_official_makeups` 纳入新旧两批后，三方共有 40 题。同一宿主和原题只能计入一个有效选择。程序遇到重复有效选项会报错。本批五盘均对应首答空缺，与旧批有效宿主补测没有重叠。提交前恢复没有新增选择，仅服务端迟到的 20 个选项不进入三种比较。跨统计范围查看时，同一题会重复出现，不能把三组行数相加当作总题数。

## 离线复核

在仓库根目录运行以下命令，可核验 25 个选择与五份原答、全部共同题与各项成绩，并确认旧首答和旧补测的文件摘要未变。若已持有[锁定的 BaziQA 版本](https://github.com/ChenJiangxi/BaziQA/tree/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174)，可再加 `--upstream BAZIQA_CHECKOUT` 逐题重核官方答案。

~~~sh
python data/step-hosts/makeup-v2/score.py
~~~

持有原始快照的研究者还可指定 `--snapshot SNAPSHOT --organizer-keys KEYS_JSONL --upstream BAZIQA_CHECKOUT --folder REBUILT`，从封存包重新摘取和判分。无须向模型发送请求。

