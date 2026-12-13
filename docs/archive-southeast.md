# 法国出生档案的东南亚历法复算

法国档案年龄题已退出正式基准。爪哇 Weton、巴厘 Pawukon 和缅甸 Mahabote 的复算保留以下历史钟点敏感性统计。现行正式基准使用出生时辰明确、题面和答案可回到原始出处核对的赛事题。见[中国时辰赛事卷](china-time.md)。

| 排盘方法 | 登记钟点与市镇范围，盘面稳定 | 前后 15 分钟稳定 | 前后 30 分钟稳定 | 前后 30 分钟会换盘 |
| --- | ---: | ---: | ---: | ---: |
| 爪哇 Weton | 305 | 301 | 292 | 13 |
| 巴厘 Pawukon | 305 | 299 | 293 | 12 |
| 缅甸 Mahabote | 305 | 304 | 296 | 9 |
| 三种方法共同满足 | 305 | 294 | **271** | **34** |

**换日按出生地计算。** Weton 从日落起采用次日的星期和 Pasaran，共 59 人移至次日。Pawukon 在日出前沿用前日的日名和 Wuku，共 82 人移至前日。两者在民用午夜前后可以保持同一天。Mahabote 沿用冻结的七宫教材版本，按当地民用星期排盘，4 月 16 日换年，星期三在当地钟点严格晚于 12:00 时以 Rahu 替代 Mercury。[三种方法的历例与规则出处](southeast-calendars.md)

**时间精度按情景报告。** 305 份出生钟点中，220 份为整点、57 份为半点，另有 28 份记录到其他分钟。原档未给出逐人的测量误差。表中前后 15 分钟和 30 分钟是统一的敏感性窗口；271 是在指定条件下三种盘均保持稳定的档案人数。

法国本土出生者 304 人，布鲁塞尔出生者 1 人。程序逐人读取已经核查的历史地方钟、UTC 和偏移秒数，保留巴黎平时的 9 分 21 秒等历史偏移。日出、日落沿用原基准的标准折射、海平面高度和无遮挡地平线。空间敏感性取法国 199 个市镇和布鲁塞尔市的现代边界外接矩形，并纳入登记坐标、独立核验坐标及 100 米边缘余量。现代市界是出生地点的近似范围，历史街址及当地山体遮挡无逐人记录。[法国行政边界](https://www.data.gouv.fr/datasets/contours-administratifs) · [布鲁塞尔市界](https://opendata.brussels.be/explore/assets/limites-administratives-des-communes-en-region-de-bruxelles-capitale/)

## 本地复算

安装本仓库的 `migration` 依赖后，使用仓外留存的 v1.1 档案和一个新的仓外输出目录。几何缓存供 Weton 和 Pawukon 使用，缓存文件按登记的 SHA-256 核对。单独复算 Mahabote 可加 `--track mahabote` 并省略几何缓存。

```powershell
python scripts/build_archive_southeast.py --archive ../mingli-paired-bench-local/archive-integers-v1.1 --geometry-cache ../mingli-paired-bench-local/southeast-geography-v1 --out ../mingli-paired-bench-local/southeast-chart-audit
```

`private/charts/` 保存历史记录编号和盘面。`private/boundaries.jsonl` 与 `private/paired-ids.json` 保存换日和稳定性记录。`summary.json` 登记数量及文件指纹。[原版协议与文件摘要](../data/protocols/archive-southeast-v1.1.json)
