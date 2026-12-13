# 旧版赛事原卷复现

本页保留已发布实验的环境和题号，包含本版已移出的命例。当前评测请用[现行出卷说明](quickstart.md)。

先安装 Python 3.11 或 3.13、Node.js 和 npm。下载本仓库后，在含有 pyproject.toml 的目录打开终端。下面的命令把原始题目和试卷放在旁边的 mingli-local 目录。下载器从 [BaziQA](https://github.com/ChenJiangxi/BaziQA) 的固定提交读取 17 个年度的转写文件，逐一验证 Git 对象指纹。已取得相同版本资料时，也可以直接将其传给 `build`。

```shell
python -m pip install -e ".[charts]"
npm ci --ignore-scripts
python scripts/fetch_upstream.py --output ../mingli-local/source
python -m mingli_paired.build --source ../mingli-local/source --output ../mingli-local/work
python -m mingli_paired.charts --cases ../mingli-local/work/cases.jsonl --output ../mingli-local/work/charts --node-dir .
python -m mingli_paired.tracks --install ../mingli-local/work
```

### 出八字卷和紫微卷

各运行一行，会得到一份 80 题的八字卷和一份 45 题的紫微卷。

```shell
python -m mingli_paired.views prepare --root ../mingli-local/work --out ../mingli-local/bazi80 --subset human_native_bazi --track bazi --form original
python -m mingli_paired.views prepare --root ../mingli-local/work --out ../mingli-local/ziwei45 --subset human_native_ziwei --track ziwei --form original
```

### 出两份同题百题卷

下面两行用相同的 100 道题出卷。模型做第一份时只看八字盘，做第二份时只看紫微盘。每份卷都按命盘另开对话，分别保存答卷。

```shell
python -m mingli_paired.views prepare --root ../mingli-local/work --out ../mingli-local/paired100-bazi --subset human_paired100 --track bazi --form original
python -m mingli_paired.views prepare --root ../mingli-local/work --out ../mingli-local/paired100-ziwei --subset human_paired100 --track ziwei --form original
```

想知道纯靠运气能拿几分，可以运行下面一行。它会计算每道题随机选一个选项的期望分，也会统计所有题都选 A 能答对多少。程序不会调用模型。真人分数可以直接在[试卷目录](papers.md)里查。

```shell
python -m mingli_paired.scoring baseline --root ../mingli-local/work --subset human_paired100
```

要像看试卷一样翻页，可以把生成的八字卷导出为网页。双击网页，在每个命盘下就能读到原题和选项。其他几份卷同样可导出，见[离线阅读和整套导出](offline-reader.md)。

```shell
python scripts/render_paper.py --paper ../mingli-local/bazi80 --out ../mingli-local/八字试卷.html
```

## 文件里有什么

例如，八字卷的 bazi80/packets 目录下有 16 份文件，每份对应一个命盘。模型只读这份题包。form.json 记录题号和选项顺序，交给评分程序。参考答案保存在 work/keys.jsonl，答题时不要把这个文件交给模型。紫微卷的用法相同。

程序默认把当年考生能看到的事实提示保留下来。某些盘有流派、排运或其他术数的专门说明，这些说明按[评测协议](evaluation.md)处理。想测试题面能提供多少线索，可以用同一套题生成无盘对照卷。答案文件的写法见[完整示例](../examples/run_demo.py)。

要整理香港大赛以外的原题，可以另外安装读取来源网页和题图所需的依赖，再按[各比赛的重建说明](source-catalog.md)下载相应原件。

```shell
python -m pip install -e ".[sources]"
```

[返回项目首页](../README.md)
