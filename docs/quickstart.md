# 从一道题开始比较八字与紫微斗数

主卷有 **34 个命例、94 道题**。两份试卷各含 94 个题包，同一题的背景、候选项和顺序相同。先打开两份 `Q012.json`，看清楚两组各自得到哪些信息，再分别收卷和计分。

[安装与取题](#安装与取题) · [怎样比较两种盘](#怎样比较两种盘) · [其他试卷](#换一份卷) · [复核已有实验](benchmark-guide.md#同样答对-9-题换盘后改选了-21-题)

## 安装与取题

在仓库根目录运行以下命令。需要 Python 3.11 或更高版本、Node.js 和 npm。下载脚本按[固定版本清单](../data/indices/source_lock.json)取得 BaziQA 的 17 份年度赛题，逐份核对 Git 对象指纹。已有相同版本的本地副本时，跳过第三行，在第四行用 `--source` 指向副本根目录。

```sh
python -m pip install -e ".[charts]"
npm ci --ignore-scripts
python scripts/fetch_upstream.py --output ../mingli-local/source
python -m mingli_paired.build --source ../mingli-local/source --output ../mingli-local/work
```

这一步在 `../mingli-local/work` 生成题目、命例和参考答案。只做[人生事件定年 AI 基准集](https://github.com/Han-1413141/life-event-timing-bench)时，可以在这里转到专项说明。继续做 94 题主卷，运行以下命令。

```sh
python -m mingli_paired.china_time --root ../mingli-local/work --out ../mingli-local/main
```

程序只为入选主卷的命例排盘，默认使用 lunar-python 1.4.8 和 iztro 2.6.5。生成、判分和比较均在本地完成，模型作答另行组织。以下路径均相对于 `../mingli-local/main`。

| 文件 | 谁使用 | 内容 |
| --- | --- | --- |
| `bazi/packets/Q012.json` | 八字组 | 四柱、大运、起运信息，以及婚期题和候选年份 |
| `ziwei/packets/Q012.json` | 紫微组 | 五行局、十二宫、星曜、大限，以及同一道婚期题 |
| `bazi/form.json`、`ziwei/form.json` | 组织者 | 各卷编号、题号、选项映射和内容指纹 |
| `judge/keys.jsonl` | 评分者 | 两卷共用的原题参考答案 |

只想试用评分程序时，可用仓库自带的六道虚构题。仅需安装 Python 项目，无需 Node.js、赛事原件或模型账号。示例会在新目录中生成两份答卷、各自的成绩和 `paired-report.json`。

```sh
python -m pip install -e .
python examples/run_demo.py --out ../paired-demo
```

## 怎样比较两种盘

1. **逐题发送。** 固定模型版本、推理预算、提示词、排盘引擎和工具权限。每题开一个新会话，只给受试模型一个题包，请它返回一个选项字母。不得向其开放互联网、题源、其他题包、已公开的答案或过往答卷。
2. **分别收卷。** 原始输入、输出、工具调用和异常按试卷分开保存。题包文件名去掉 `.json` 就是 `item_id`。八字卷、紫微卷各用自己 `form.json` 中的 `form_id`。
3. **保留首答。** 只记录模型在当前卷上选择的字母。程序会按选项内容还原原题编号。若出现技术中断，保留首答状态，按[技术补测规则](evaluation.md#登记作答与计分)另存证据和补测结果。

两份答卷分别保存为 `../mingli-local/bazi-answers.json` 和 `../mingli-local/ziwei-answers.json`。以下示例只演示写法，字母不表示参考答案。

```json
{
  "form_id": "填入这份卷的编号",
  "rows": [
    {"item_id": "Q001", "status": "answered", "choice": "A"},
    {"item_id": "Q002", "status": "abstain"}
  ]
}
```

先查看单卷首答，再比较两卷。下例把八字放在左侧，紫微放在右侧。

```sh
python -m mingli_paired.scoring score --form ../mingli-local/main/bazi/form.json --keys ../mingli-local/main/judge/keys.jsonl --answers ../mingli-local/bazi-answers.json
python -m mingli_paired.scoring score --form ../mingli-local/main/ziwei/form.json --keys ../mingli-local/main/judge/keys.jsonl --answers ../mingli-local/ziwei-answers.json
python -m mingli_paired.scoring compare --left-form ../mingli-local/main/bazi/form.json --left-answers ../mingli-local/bazi-answers.json --right-form ../mingli-local/main/ziwei/form.json --right-answers ../mingli-local/ziwei-answers.json --keys ../mingli-local/main/judge/keys.jsonl
```

单卷报告的 `first_attempt` 同时给出全卷准确率、有效作答率和只在有效回答中计算的准确率。漏交的题记为 `missing`，与弃答、拒答和格式无效分别统计。即使只交了示例中的两行，主卷分母仍是 94。

配对报告的 `all_planned` 包含全部 94 题，`both_valid` 只计两边都有有效选择的题。`left_only` 和 `right_only` 分别表示仅八字组答对、仅紫微组答对的题数。`right_minus_left_pp` 是紫微组减八字组的准确率差，单位为百分点。区间估计按命例分组重抽，同一命例下的题一起进入样本。

要看模型具体改了哪些选择，查 `both_valid.option_changes.item_ids`。其中两次都答错又改选的题单列在 `both_wrong_item_ids`。若 `engine_mismatch` 为 `true`，两份卷还更换了排盘引擎，报告分差时须同时说明这一点。

评分程序会核对题包和新版试卷登记的答案指纹。请保留 `form.json` 同级的 `packets` 目录，使用本次出卷生成的答案键。

## 换一份卷

在 `mingli_paired.china_time` 的命令中添加下表参数，同时给 `--out` 指定新目录。判分时一并替换试卷、答案键和答卷路径。

| 参数 | 题数 | 适用范围 |
| --- | ---: | --- |
| `--paper timing` | 26 | 主卷中的定年题，比较事件发生的年份、区间或年龄段 |
| `--paper recorded` | 35 | 按赛事原报时辰排盘，单列历史时制或出生地精度不同的命例 |
| `--paper secondary` | 77 | 采用二手资料提供的参考答案，单独报告 |

另有 [83 道其他赛事原盘题](china-time.md#其他赛事原盘卷)，需要按来源重建盘图、文字和评分资料。

默认使用固定种子均衡调整选项位置。`--order original` 保留来源顺序。要单独测位置偏差，可以在默认排列下加 `--rotation 1`，其余条件保持一致。引用其他选项位置的题保持原序。换序前后用 [`scoring order`](evaluation.md#原序与换序) 比较，避免将字母位置变化误记为改选。

如已用登记版本的自研命理 CLI 生成净盘，可以用 `--charts` 指定目录。程序核对盘面和来源指纹。比较两种盘时使用同一套生成工具，另换工具的实验单独登记。

[各卷的时间与评分口径](china-time.md) · [旧版赛事原卷复现](legacy-quickstart.md) · [命理赛事双盘对照 AI 基准集](../README.md)
