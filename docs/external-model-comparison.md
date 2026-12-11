# 2023 年全球算命師大賽：不同厂商的模型做过哪些相同的题？

2023 年全卷有 **8 个命盘、40 道四选一题**。BaziQA v2.3.0 保存了 OpenAI、Anthropic、月之暗面三个厂商在这份卷子上的逐题答卷，每种条件独立作答三次。主办方得奖表上有**七位并列冠军**，按表中顺序，原始答对数分别为 **21、20、19、19、19、18、18/40**。去掉各自最高分和最低分的命盘后，七人都得 **15/30**。下表以全部 40 题计分，与原始答对数比较。[协会得奖表](https://hkjfma.org/wp-content/uploads/2023/09/367708265_10227006713327386_8653851229976436861_n-1.jpg) · [逐盘得分记录](../data/human/case_scores.csv) · [BaziQA 技术报告](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/results/v2.3.0/technical_report.md)

## 本次官方 API 实测

两个模型各做一遍修订版整卷，均可调用自研排盘工具和离线 Python。两组都收到 40 个有效选项。2023 年的比赛规则还会去掉每位选手最高和最低的命盘得分，保留 6 盘、30 题。对模型使用同一规则，得到下表最后一列。

| 模型与推理档 | 全部 40 题首答 | 与旧转写严格同文的 15 题 | 同文且共有出生字段一致的 5 题 | 当届赛事规则 |
|---|---:|---:|---:|---:|
| GPT-6.2 Astra · max | **18/40（45%）** | 3/15 | 0/5 | **14/30** |
| GPT-6 Astra · high | **14/40（35%）** | 3/15 | 1/5 | **11/30** |

按全卷原始分，GPT-6.2 Astra 与两位答对 18 题的冠军同分，比三位答对 19 题的冠军各少 1 题，比另两位各少 2 题和 3 题。GPT-6 Astra 比七位冠军各少 4 至 7 题。按赛事规则，两组分别比七位冠军的 15/30 少 1 分和 4 分。[独立计分、各人分差及收卷摘要](../data/sources/external-model-scores.json)

### 和 43 份已公布的获奖成绩比

除七位并列冠军，协会还公布了 [12 位并列亚军](https://hkjfma.org/wp-content/uploads/2023/09/367709173_10227006713487390_2402161550757507200_n.jpg)和 [24 位并列季军](https://hkjfma.org/wp-content/uploads/2023/09/367694853_10227006713767397_5927952724709152324_n.jpg)的整卷总分，以及每人最高、最低一盘的分数。三张表合起来，可以比较模型在同一届 43 份获奖记录中的位置。

| 模型与口径 | 模型得分 | 人分低于模型 | 人与模型同分 | 人分高于模型 |
|---|---:|---:|---:|---:|
| GPT-6.2 Astra/max，全部原题 | 18/40 | 19 | 14 | 10 |
| GPT-6.2 Astra/max，去掉各自最高、最低一盘 | 14/30 | 24 | 12 | 7 |
| GPT-6 Astra/high，全部原题 | 14/40 | 0 | 0 | 43 |
| GPT-6 Astra/high，去掉各自最高、最低一盘 | 11/30 | 0 | 0 | 43 |

按当年评奖规则，GPT-6.2 Astra/max 配自研 CLI 的 **14/30 和 12 位亚军同分**。名单只覆盖获奖者，无法从中求出模型在所有参赛者中的百分位。亚、季军表只给盘分的两个极值和总分，不能据此复原每盘或每题作答。

## 同一版本的原作成绩

三组都采用八字厚盘。程序事先排出命盘及相关信息，模型先分析，再按题序提交选项。表中数字直接取自已有的逐届汇总。作者给三个模型都设置了 `high`，各厂商使用各自的 CLI。

| 厂商 | 原作请求的模型 | 第一次 | 第二次 | 第三次 |
|---|---|---:|---:|---:|
| OpenAI | `gpt-6-astra` | 12/40 | 15/40 | 13/40 |
| Anthropic | `claude-opus-5-5` | 10/40 | 13/40 | 12/40 |
| 月之暗面 | `k3.1-pro` | 12/40 | 13/40 | 12/40 |

同型号 GPT-6 Astra 的本次 `high` 首答为 14/40，相比原作三轮依次多 2 题、少 1 题、多 1 题。GPT-6.2 Astra 的本次 `max` 首答为 18/40，比这三轮分别多 6、3、5 题。两项研究使用的宿主、工具和命盘输入各有差异，GPT-6.2 还更换了模型和推理档。[两组正式首答与原作三轮记录](../data/sources/external-model-scores.json)

新测使用 BaziQA v2.3.0 的赛事原序，命盘编号 **C086–C093**，题号 **Q396–Q435**。此前公布的四届百题来自 2011、2012、2015、2016 年，与这份 2023 年卷共有 0 题。原作的其余九组条件、三个厂商各组的三轮结果及四届百题既有成绩均可从数据表查询。[原作预测档案](https://github.com/ChenJiangxi/BaziQA/tree/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/results/v2.3.0/preds) · [跨研究数据表](../data/sources/external-model-scores.json) · [四届百题成绩](results-100.md)

## 旧版题目能对上多少？

早期 BaziQA、chenmisss 的 Study 3 与 LookFate 使用同一套旧转写。2023 年的 40 个题位、选项顺序所对应的得分字母，与 v2.3.0 可以逐一对上。校对实际文字后，**15 题**的题干、四个选项和全部认可答案都一致；比对时统一了简繁、空格、标点、大小写及选项前的字母标签。其余 25 题有文字差异。旧第 14 题把当前婚姻状况写成婚前，第 34 题的年份漏掉了首位数字。用 40 题的旧分作同届参照时，这些题面差异会影响解释。[旧版题库](https://github.com/ChenJiangxi/BaziQA/blob/b53d964fbc466a293096740492bc8ce7c93686eb/data/contest8_2023.json) · [修订版题库](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/data/contest8_2023.json)

严格相同的原题号是 **1、2、3、6、8、11、15、16、18、19、22、25、26、27、28**。五个命盘的出生钟点在新旧版本中相差一小时，都在同一传统时辰内。若进一步要求两版原有的出生年月日、时分、地点及性别字段全部相同，则余下 **5 题**，为原题号 **1、2、3、11、15**。主办方得奖表按命盘计分，15 题与 5 题都没有可直接对应的冠军小计。[逐题版本标记](../data/sources/external-model-scores.json)

| 旧版公开记录 | 条件及计分 | 2023 年旧版全卷 | 有效选项数 | 严格同题 | 严格同题且共有出生字段一致 |
|---|---|---:|---:|---:|---:|
| DeepSeek V4 Pro | Study 3，仅排盘，每题三答取多数 | 12/40 | 34/40 | 4/15 | 2/5 |
| Gemini 3.1 Pro Preview | Study 3，仅排盘，每题取首答 | 11/40 | 38/40 | 3/15 | 1/5 |
| Claude Opus 4.8 | Study 3，仅排盘，每题取首答 | 13/40 | 40/40 | 6/15 | 2/5 |
| LookFate 模式 0 | 平台排盘和解盘，Gemini 提取选项 | 11/40 | 40/40 | 4/15 | 2/5 |
| LookFate 模式 1 | 平台排盘和解盘，Gemini 提取选项 | 10/40 | 37/40 | 3/15 | 1/5 |

Study 3 的主表选用预先定义的仅排盘对照 K13。遇到解析失败或多数票不足时，题目计零分。Gemini 早期文件从 Vertex 取得，后来改用 OpenRouter；Gemini 和 Opus 即使存有多条响应，公布的分析也只取第一条。数据表同时收录三个模型各 14 种提示条件，包括裸生辰及各方法的两个提示版本。[Study 3 运行配置](https://github.com/chenmisss/mingli-benchmark/blob/baedb3d12db1d2081065efb708ff98e05bc561cb/study3-results/RUN-MANIFEST.json) · [原作计分程序](https://github.com/chenmisss/mingli-benchmark/blob/baedb3d12db1d2081065efb708ff98e05bc561cb/scripts/study3-analyze-v2.ts)

LookFate 原仓库按模式编号记录了每题提取到的选项。模式 0 五年合计 69/200，模式 1 为 78/200，与网站的 Air v1.0、Pro v1.0 总分和 2025 年分数分别吻合。网站展示的五个通用模型沿用早期 BaziQA 的对照成绩，在数据表中各列一次。[模式 0 原始计分](https://github.com/look-fate/fate_benchmark/blob/f6022a490b3d1806689463f57c4195252be794cb/scores-0/contest8_2023.json) · [模式 1 原始计分](https://github.com/look-fate/fate_benchmark/blob/f6022a490b3d1806689463f57c4195252be794cb/scores/contest8_2023.json) · [LookFate 产品榜](https://www.lookfate.com/benchmark)

## 只有年度汇总的榜单

早期 BaziQA 的多轮条件每年独立做 5 遍，每遍 40 题。2023 年五次平均，GPT-5.1 Chat 为 36.0%，DeepSeek Chat V3 为 33.5%，Gemini 2.5 Flash 为 33.0%，DeepSeek R1 为 32.5%，Gemini 3 Pro Preview 为 26.5%。AuraMate 产品页另报灵伴为 34.5%，没有列出该产品的重复次数。固定版早期报告和产品页给出的年度汇总支持旧版整卷参照；15 题和 5 题两列需要逐题记录，本表留空。AuraMate 页面引用的当届冠军 37.5% 与主办方奖表的原始分及去高低后的分母不同。[早期 BaziQA 报告](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/benchmark_report.md) · [AuraMate 原文](https://auramate.net/article/ai-bazi-reasoning-benchmark)

2024 年另有完整 40 题和冠军原始分 26/40。两版有 25 道严格同题，但有命盘修订了出生时辰，另有一盘更正了性别。为保留一套完整赛事作为新测，本次选择 2023 年。数据表列出了 2024 年各题的版本标记与相应外部成绩。[2024 年协会得奖表](https://hkjfma.org/wp-content/uploads/2024/08/WhatsApp-Image-2024-08-09-at-23.58.12.jpeg) · [两届版本对照](../data/sources/external-model-scores.json)
