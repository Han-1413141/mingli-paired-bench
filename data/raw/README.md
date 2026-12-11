# 原始数据与出处

如果想知道一个分数是怎么算出来的，可以从这里查到模型选了什么、人类当时怎样作答，以及参考答案来自哪里。每批数据保留自己的比赛年份、题号和记录日期；同一道题由几位模型或选手作答，仍只算一道原题。

| 资料 | 实际能查到什么 |
|---|---|
| [香港赛事与 BaziQA](baziqa/) | 香港青年術數家協會命题，BaziQA 整理转写。[555 道题的参考选项](baziqa/reference_options.jsonl)按年度和题号定位。[四届百题的原作者三轮作答](baziqa/champion100_gpt6_bazi_thick.csv)可直接逐题比较。上游编号含有生辰的记录换用本库题号。 |
| [香港获奖记录、術數縱橫和乾网答卷](domestic-contests/) | [43 条获奖记录](domestic-contests/hong-kong-2023-awards.csv)保留香港 2023 年的总分和赛事分。[两场论坛的逐题表](domestic-contests/forum-responses.csv)含 59 份答卷的 579 条真实选择，保留一处字母和文字冲突。选手用匿名编号表示。 |
| [伦敦占星学会读者赛](london-reader-contests/) | 1930–1938 年原刊的 [7 张题图](london-reader-contests/questions/)和 [15 张揭晓、成绩图](london-reader-contests/answers/)。取自 IAPSOP 收藏的 11 份期刊，附刊期、页码、裁取范围及原 PDF 指纹。|
| [人物档案与其他赛事](archive-and-other-sources/) | 千题卷 v1.1 中的 305 道档案题，包括职业事件和寿命，另列紫微斗数学堂、台湾 ISZN 和煮茶论命的赛事资料。来源等级、原赛计分和档案整数题分别记录。 |
| [本项目的主要模型答卷](model-runs/) | 冠军百题的模型选择、术数盘面实验和 STEP 的宿主答卷。可沿模型、输入条件、题号和补测标志查到对应记录。 |
| [扩展文字、音频与实时模型](extended-model-runs/) | 逐题标记已作答、弃答、已派失收或未派。文字模型实际收回 115 个选项。跨模态模型实际收回 75 个题位，其中 63 个给出了有效选择。 |
| [国内两盘 STEP 初测](domestic-cli-pilot/) | 两份只含选项的[原始终答](domestic-cli-pilot/answers/)、19 道题的[模型与真人对照](domestic-cli-pilot/question-comparison.csv)，以及自研 CLI 起运年龄和比赛原帖之间的差异。 |
| [伦敦 1930 年开放题的 STEP 答卷](carter-step-pilot/) | 一次实测的[完整可见答文](carter-step-pilot/visible-answer.txt)、原题英文转写、发出的请求、回执摘要和按原刊判分层次做的对照。 |

**原件与转录怎样区分？** 原字节文件可以按 SHA-256 与来源比对。期刊裁图保留原版面，只取赛题或赛果所在区域。匿名逐题表保留实际选项和分数，用稳定编号代替人名或含生辰的标识。每个子目录说明具体做法。馆藏和赛事资料的许可分别注明，仓库根目录的 MIT 许可证适用于项目软件。

**怎样取得完整香港试卷？** 在仓库根目录运行下列命令，可取得 BaziQA 固定提交的 17 个年度原文件，并逐个核对 Git 对象指纹。完整题文和个人生辰只在本地重建。[比赛主办方与转写作者](../../docs/provenance-and-rights.md) · [本地出卷步骤](../../docs/quickstart.md)

```sh
python scripts/fetch_upstream.py --output ../mingli-local/source
```

**怎样核对本目录的副本？** 在仓库根目录运行 `python scripts/check_raw_data.py`，它会读取 [SHA256SUMS](SHA256SUMS) 核对各文件。原生请求、完整输出流、工具输入输出、媒体和失败回执另有研究者本地档案。公开选择表不含认证信息和个人命主长叙述。正式答题时只向模型提供该卷的作答材料，请勿把这个含答案的目录一并提供给模型。

如需了解某种术数本身的文献来源，查[159 个术数条目的来源索引](../../docs/coverage-index.md)。其中列出的传统有些已有实测试卷，有些只收录了方法和史料。
