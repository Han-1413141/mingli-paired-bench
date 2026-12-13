# 生成试卷，给模型判分

下载仓库并安装 Python 3.11 或更高版本、Node.js 和 npm。以下命令在仓库根目录运行。安装依赖后，下载脚本会取得固定版本的 17 份年度赛题并核对指纹。出卷和评分都不会向模型服务提交请求。

```shell
python -m pip install -e ".[charts]"
npm ci --ignore-scripts
python scripts/fetch_upstream.py --output ../mingli-local/source
python -m mingli_paired.build --source ../mingli-local/source --output ../mingli-local/work
python -m mingli_paired.china_time --root ../mingli-local/work --out ../mingli-local/main
```

最后一条命令只为主卷入选的 34 个命例排盘。`main/bazi/packets`、`main/ziwei/packets` 各有 94 个文件。可以先打开两份 `Q012.json`，看同一个问题换盘后有什么变化。模型每次只读其中一个文件。`form.json` 记录选项映射，`judge` 保存评分用答案，两者都不交给模型。

## 怎样比较两种盘

1. 固定模型版本、推理预算、提示词与工具权限。每题使用全新会话，模型只返回所选字母。不向模型开放互联网、答案目录和其他题的记录。
2. 两组分别保存原始输入、输出、工具调用和异常。每个文件名去掉扩展名就是答卷题号。按每个目录自己的 `form_id` 登记答案。
3. 评分时保留缺答、无效和拒答。首答和补测分开记录。旧版试卷的答案字母不能直接抄到新版。

以下为**格式示例**，字母仅示意填写方式。把 `form_id` 替换为相应 `form.json` 的实际值。

```json
{
  "form_id": "填入这份卷的编号",
  "rows": [
    {"item_id": "Q001", "status": "answered", "choice": "A"},
    {"item_id": "Q002", "status": "abstain"}
  ]
}
```

```shell
python -m mingli_paired.scoring score --form ../mingli-local/main/bazi/form.json --keys ../mingli-local/main/judge/keys.jsonl --answers ../mingli-local/bazi-answers.json
python -m mingli_paired.scoring compare --left-form ../mingli-local/main/bazi/form.json --left-answers ../mingli-local/bazi-answers.json --right-form ../mingli-local/main/ziwei/form.json --right-answers ../mingli-local/ziwei-answers.json --keys ../mingli-local/main/judge/keys.jsonl
```

## 换一份卷

`--paper timing` 只出 26 道定年题，`--paper recorded` 出 35 道原报时辰题，`--paper secondary` 出 77 道二手答案题。每次选择新输出目录。83 道其他赛事题另见[原盘卷说明](china-time.md#其他赛事原盘卷)。

默认按固定种子均衡调整选项位置，两种盘使用同一顺序。`--order original` 保留来源顺序。需要检查位置偏差时，用 `--rotation 1` 等轮换可移动选项，位置有含义的选项保持原样。重排结果单独报告。

已有自研命理 CLI 生成的净盘目录时，可以用 `--charts` 复用。程序核对盘面、来源和题目指纹，避免把不同版本混成同一条件。默认生成使用 lunar-python 和 iztro。

[各卷的时间与评分口径](china-time.md) · [原赛事历史复现](legacy-quickstart.md) · [返回首页](../README.md)
