# BaziQA 历届试题的参考选项和作者作答

[四届百题逐题对照表](champion100_gpt6_bazi_thick.csv)每行一题，可直接比较赛事认可的选项与 BaziQA 作者 GPT-6 八字厚盘三轮提交的选项。2011、2012、2015、2016 年合计 100 题，三轮分别答对 **44、49、46** 题。在全部 17 届 555 题上，同一条件分别答对 **222、241、237** 题。其余 11 个实验条件也保留了三轮逐题选项。

| 文件 | 内容与来源 |
| --- | --- |
| [reference_options.jsonl](reference_options.jsonl) | 555 题参考选项。按赛事年份和当届题号连接上游年度文件与本仓库题号。每题带有来源类别和百题入选标记。 |
| [predictions/](predictions/) | BaziQA 已发表的 12 个条件，每份 555 题 × 3 轮，共 19,980 条。用本仓库的 `item_id` 替换上游题号，`model`、`run` 和 `answer` 的值及记录顺序保持不变。空字符串保留为空答。 |
| [verbatim_rows/](verbatim_rows/) | 从 12 份预测原件逐行截取使用匿名编号的记录，保留每行的原始字节和换行。涉及 2021–2023 三届 120 题，每个条件 360 行，合计 4,320 行。这些记录已包含在上一行的 19,980 条中。 |
| [editions.jsonl](editions.jsonl) | 从 17 份年度原件各提取一条元数据。保留上游原值，包括比赛名称、届次、年份、题数、盘数、答案来源和题面及答案出处。 |
| [champion100_gpt6_bazi_thick.csv](champion100_gpt6_bazi_thick.csv) | 从上述数据合并生成的百题对照表，每题一行。列 `accepted_options` 用 `B|D` 表示两项均可得分。 |
| [upstream/](upstream/) | [上游许可及赛事权利附注](upstream/LICENSE)、[作者整理历届冠军原始成绩的绘图代码](upstream/tools/make_champion_chart.py)均完整保留上游 Git 对象的原始字节。绘图代码内的 `DATA` 是该版本有记录的 12 届冠军原始成绩。 |
| [manifest.json](manifest.json) | 17 份年度原件、12 份上游预测原件的路径、Git blob、SHA-256 和字节数，各导出文件的 SHA-256，以及盘面和模型输入目录的 Git tree。 |

## 题号和计分

`item_id`、`case_id` 及 `champion100` 来自[本项目题目索引](../../indices/items.jsonl)。`year` 和 `question_no` 定位当届题目，`source_coordinate` 写成 `2015-Q18` 等形式。按 `item_id` 连接作者作答与参考选项，再按 `run` 划分三轮。上游题号中完全由 `P`、`Q`、数字及连字符组成的，另保留为 `source_question_id`，用于对照逐字节摘录。

每题选中认可选项得 1 分，空答得 0 分。2015 年第 18 题（`Q108`）的原始 `answer` 是 `B`，上游另列 `accepted_answers` 为 `["B","D"]`。其余 554 题按单一参考选项评分。365 题采用上游标为 `official` 的赛事答案，190 题采用标为 `secondary` 的转载答案，四届百题均属前者。

在本仓库根目录执行下列命令即可离线复算，不需要上游仓库或模型账号。第二条命令可另加 `--condition` 参数，名称取自预测文件名，去掉 `.jsonl` 后缀。

```sh
python scripts/export_baziqa_source_rows.py score
python scripts/export_baziqa_source_rows.py score --subset all555
```

## 取得固定版本的题面和盘面

赛事由香港青年術數家協會主办，试题由协会及各届命题者创作。[BaziQA 的许可](upstream/LICENSE)把整理者的转写、元数据和代码列入 MIT，并说明在其仓库中按题署名收录赛事题目供研究。本目录提供题号、选项字母和作者实验记录。整题文字、命盘和出生资料保留在[上游固定版本](https://github.com/ChenJiangxi/BaziQA/tree/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174)，上游按年资料另有[题目和答案的具体出处](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/sources/README.md)。多数上游预测原件的题号含性别和出生日期，所以完整公开比较表统一使用本项目题号。

只需年度题面、选项和参考答案时，在仓库根目录运行下列命令。脚本按固定提交下载 17 份原 JSON，逐份核对 Git blob。每年的文件名、SHA-256 和固定下载地址见[清单](manifest.json)的 `years`。

```sh
python scripts/fetch_upstream.py --output ../BaziQA-years
```

如需作者实际使用的完整盘面、研究输入和未替换题号的预测文件，以下命令将指定提交中的相关原件打包到仓库之外。已有包含该提交的 BaziQA Git 副本时，可直接将第二、三条命令中的仓库路径换成该副本。年度 JSON 共 17 份，不含名人题库。

```sh
git clone --bare --filter=blob:none https://github.com/ChenJiangxi/BaziQA.git ../BaziQA-source.git
git -C ../BaziQA-source.git archive --format=zip --output=../BaziQA-contest-inputs.zip f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174 -- LICENSE "data/hkjfma_*.json" "data/contest8_*.json" charts results/v2.3.0/inputs results/v2.3.0/preds
python scripts/export_baziqa_source_rows.py export --repository ../BaziQA-source.git --output ../BaziQA-export
```

`charts/` 存上游常规八字及紫微盘，`results/v2.3.0/inputs/` 存 11 个两轮实验条件所用的 6 种盘式和实际题面。第 12 个条件使用作者的[逐题公开基线](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/eval/run_baseline.py)。本地导出工具只读取指定的 Git 对象，不受当前检出分支影响。

引用赛事材料请注明香港青年術數家協會与相应届别。引用三轮作答请注明 [ChenJiangxi/BaziQA 技术报告](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/results/v2.3.0/technical_report.md)及具体条件。数据标签 `v2.3.0` 的提交为 `c62ca451ef53e1e2599f515864625e6df532c698`。本目录采用随后发表三轮记录的提交 `f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174`，两者的 17 份年度文件逐一相同。BaziQA 原论文作者为 Jiangxi Chen 和 Qian Liu，[原论文](https://doi.org/10.48550/arXiv.2602.12889)的 200 题实验与此处的 555 题版本分别引用。
