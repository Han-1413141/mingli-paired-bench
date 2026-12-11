# 法国档案 v1.1 的三种东南亚历法卷

爪哇 Weton、巴厘 Pawukon 和缅甸 Mahabote 都可按档案所记钟点生成完整的 305 题。把每人的出生钟点前后各移 30 分钟，并允许出生地点在登记市镇的范围内变化，**三种盘都保持不变的有 271 题**。其余 34 题保留在完整卷中。各问的题号、题干、共同资料、作答格式和整数评分键沿用 v1.1 档案卷。[档案母卷](thousand-archive-v1.1.md)

| 排盘方法 | 登记钟点与市镇范围，盘面稳定 | 前后 15 分钟稳定 | 前后 30 分钟稳定 | 前后 30 分钟会换盘 |
| --- | ---: | ---: | ---: | ---: |
| 爪哇 Weton | 305 | 301 | 292 | 13 |
| 巴厘 Pawukon | 305 | 299 | 293 | 12 |
| 缅甸 Mahabote | 305 | 304 | 296 | 9 |
| 三种方法共同满足 | 305 | 294 | **271** | **34** |

**换日按出生地计算。** Weton 从日落起采用次日的星期和 Pasaran，共 59 人移至次日。Pawukon 在日出前沿用前日的日名和 Wuku，共 82 人移至前日。两者在民用午夜前后可以保持同一天。Mahabote 沿用冻结的七宫教材版本，按当地民用星期排盘，4 月 16 日换年，星期三在当地钟点严格晚于 12:00 时以 Rahu 替代 Mercury。[三种方法的历例与规则出处](southeast-calendars.md)

**时间精度按情景报告。** 305 份出生钟点中，220 份为整点、57 份为半点，另有 28 份记录到其他分钟。原档未给出逐人的测量误差。表中前后 15 分钟和 30 分钟是统一的敏感性窗口；271 是在指定条件下可作同题比较的人数。

法国本土出生者 304 人，布鲁塞尔出生者 1 人。程序逐人读取已经核查的历史地方钟、UTC 和偏移秒数，保留巴黎平时的 9 分 21 秒等历史偏移。日出、日落沿用原基准的标准折射、海平面高度和无遮挡地平线。空间敏感性取法国 199 个市镇和布鲁塞尔市的现代边界外接矩形，并纳入登记坐标、独立核验坐标及 100 米边缘余量。现代市界是出生地点的近似范围，历史街址及当地山体遮挡无逐人记录。[法国行政边界](https://www.data.gouv.fr/datasets/contours-administratifs) · [布鲁塞尔市界](https://opendata.brussels.be/explore/assets/limites-administratives-des-communes-en-region-de-bruxelles-capitale/)

## 本地重建

使用仓外重建的 v1.1 档案母卷和一个新的仓外输出目录。地理缓存首次使用时从法国、布鲁塞尔的公开数据服务下载，之后按登记的 SHA-256 离线读取。

```powershell
python -m pip install -e ".[migration]"
python scripts/build_archive_southeast.py --archive ../mingli-paired-bench-local/archive-integers-v1.1 --geometry-cache ../mingli-paired-bench-local/southeast-geography-v1 --out ../mingli-paired-bench-local/southeast-rebuilt
```

三个盘种也可独立生成。在同一命令中添加 `--track weton`、`--track pawukon` 或 `--track mahabote`，每次指定新的输出目录。单独生成 Mahabote 时可以省略 `--geometry-cache`。

- `participant/<盘种>/questions.jsonl` 保存按登记钟点生成的完整 305 题。
- `stable/participant/<盘种>/questions.jsonl` 保存该盘种在前后 30 分钟与市镇位置变化下稳定的题。
- `paired/participant/<盘种>/questions.jsonl` 保存三法共同稳定的 271 题。完整构建时写入三份，题号及顺序一致。
- `private/boundaries.jsonl` 与 `private/paired-ids.json` 保存逐题换日和各时间窗口的共同题号。`summary.json` 登记人数、各卷摘要和父卷评分键摘要。评分始终按父卷的同一题号取答案。

整套重建与三个单法重建均沿用九个公开历例。完整结果已经与冻结卷核对，单法各自生成的完整卷和稳健卷也逐字节一致。[协议与文件摘要](../data/protocols/archive-southeast-v1.1.json) · [重建脚本](../scripts/build_archive_southeast.py)

