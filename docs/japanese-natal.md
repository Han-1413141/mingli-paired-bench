# 日本九星气学与宿曜本命宿

香港六个命例的 30 道原题，以及法国档案 v1、v1.1 各自的 305 道题，都有两份可配对的新卷。一份只给九星气学的本命星和月命星，另一份只给宿曜本命宿。两套盘的题号、题目顺序和共同资料均沿用无盘卷。宿曜卷仅有一个出生特征；v1.1 档案 305 人中出现了全部 27 个宿。九星卷在同一批人中出现了 76 种实际的年、月星组合。以上为卷面覆盖数。[机器登记](../data/protocols/japanese-natal.json) · [卷面与单盘试测摘要](../data/protocols/japanese-natal-release.json)

## 九星气学的年星与月星

园田真次郎编《改正方位明鉴》第四版（大正馆，1934）第 8 页，把年界定在立春的时刻，所举昭和三年（1928）1 月 20 日一例，年为一白、月为六白。年星每个节气年退一位，一白之后为九紫。无位真人《九星学与人生》（1915）第 86–87 页按年支分三组，列出十二节月的月星。按寅月、卯月到丑月顺数，每月同样退一位。年星为一白、四绿、七赤时，寅月为八白；二黑、五黄、八白时，寅月为二黑；三碧、六白、九紫时，寅月为五黄。原表的大正四年寅月为八白，另用现代公开例 1990 年 5 月 15 日核对，得一白、五黄。[园田第 8 页原件](https://dl.ndl.go.jp/pid/1102174/1/10) · [无位真人第 86–87 页原件](https://dl.ndl.go.jp/pid/953835/1/55) · [现代生日算例](https://e-keisan.com/fortune/kyusei.html)

出生地的历史法定钟点先还原为 UT。程序以 Astronomy Engine 2.1.19 算同一瞬间太阳的视黄经，315°起立春，以后每 30°进入下一节月。这样香港与欧洲在同一瞬间使用同一节界。巴黎合成算例在 2024 年 2 月 4 日 UT 08:26 和 08:28 跨立春，年、月组合从四绿、六白转为三碧、五黄；香港天文台年历公布的立春钟点为香港时间 16:27。香港六例及两版档案各自 305 例，把钟点前后各移 15 分钟，年、月星均未改变。这一卷只评价出生年、月星所提供的信息。[天文引擎](https://pypi.org/project/astronomy-engine/2.1.19/) · [香港天文台年历](https://www.hko.gov.hk/tc/gts/astron2024/files/HKO_almanac_2024.pdf#page=7)

## 宿曜的二十七宿月日表

采用《文殊师利菩萨及诸仙所说吉凶时日善恶宿曜经》（不空译、杨景风修注，大正藏 T1299）的二十七宿月日查法。十二个旧历月初一依次从室、奎、胃、毕、参、鬼、张、角、氐、心、斗、虚起，次日顺推一宿，跳过牛宿。闰月与同序号的平月共用起点，例如闰九月从氐起。杨景风以二月初五为毕宿；日本国立天文台另给出八月十五、九月十三均为娄宿。现代完整公历算例 1986 年 10 月 19 日为日本旧历九月十六，本命宿是毕。此处的宿由日历查表得到，不用于推算月球当时的实测位置。中古宿曜师使用的行星、十二宫和宿度盘另有文献，本卷只提供本命宿。[《宿曜经》卷上算例，PDF 第 12 页](https://dlbs.liberal.ntu.edu.tw/FULLTEXT/sutra/T/T21n1299.pdf#page=12) · [日本国立天文台的月首表与两个算例](https://eco.mtk.nao.ac.jp/koyomi/wiki/C6F3BDBDC8ACBDC9.html) · [现代算例及闰月约定](https://www.senjutsu.jp/labo/shukuyou-uranai/labo_etc01) · [中古宿曜命盘研究](https://www.jstor.org/stable/26854471)

以**出生地登记的公历日**查同名日期的日本历表，换日点为出生地民用午夜。1872 年底以前取 HuTime 的日本历史历表（据内田正男《日本历日原典》）；1873 年起取 HuTime 的明治以后旧历，依据官历、神宫历及其注明的历史重建。每个公历月固定取 1 日、16 日，从转回的旧历日数推算朔日，得到 2,189 个月首。相邻两朔相距 29 或 30 日，完整月份覆盖 1829-12-26 至 2006-11-20。下载只使用固定的公共日期序列。[历史日本历](https://www.hutime.org/basicdata/calendar/calendars/Japanese.html) · [明治以后旧历及各时期的原始依据](https://www.hutime.jp/basicdata/calendar/calendars/OldJapanese.html) · [HuTime API](https://ap.hutime.org/cal/index_en.html)

跨国使用本命宿，要说明取哪一天。若将同一出生瞬间统一投影到固定 UTC+9 的日期，再查相同日本历表，香港 6 人中有 1 人换宿，档案 v1 的 305 人中有 106 人换宿，v1.1 有 100 人换宿。主卷采用出生地登记日；UTC+9 仅用于报告日期选择的影响。香港、档案 v1、档案 v1.1 的闰月出生数分别为 1、10、11。

## 复现与试测

在仓库根目录使用已有香港公开重建包和档案私有目录。首次联网下载通用月首表，随后可离线生成各卷。下载返回的原始 JSON 和转换后的月首表都保存在指定的历表目录。可重复提供 `--archive`，每个档案版本有独立的输出。原始出生资料、题文和逐盘试测请求仅保存在本地。

```powershell
python -m pip install -e ".[migration]"
python scripts/fetch_japanese_calendar.py --out ../japanese-calendar
python -m mingli_paired.japanese_natal --matched-pack ../hong-kong-public-pack --archive ../archive-integers-v1 --archive ../archive-integers-v1.1 --calendar ../japanese-calendar/month-starts.json --out ../japanese-natal-v1
```

原协议的试测用两个独立的 C011 请求，每个请求只给一个盘种，沿用五题的顺序和匿名编号 1–5。研究负责人持有冻结的本地派发目录时可用以下命令生成原格式请求。交接清单登记 `gpt-6.2-astra/max`、每轨一盘、原请求格式程序和两个实际请求的 SHA-256。试测成绩由收件负责人按有效回执另行登记。

```powershell
python scripts/prepare_japanese_pilot.py --pack ../japanese-natal-v1 --migration ../migration --out ../japanese-pilot-v1
```

