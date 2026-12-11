# 南亚、东南亚和藏地的出生占星与历法

印度占星、斯里兰卡的个人生盘和泰国上升点盘可以围绕同一个人、同一道经历题作答，但要有出生地、当地钟点和历史时区。若资料只有当地出生日期，可以从爪哇 Weton、巴厘 Pawukon 或缅甸 Mahabote 入手。它们能保留原题和独立核实的答案，给模型的历日信息却更少。比较成绩时应同时报告每种方法能排多少人的盘，以及所有方法都能排的那一批人。

有真人成绩的首选参考是印度浦那的受控试验。要与已有模型逐项比较，可以重建三张虚构印度盘的 36 项报告任务；要核算确定答案，可以重建合婚算例。另有印度 AI 三模型同卷对照，只公布排盘汇总成绩。[机器清单](../data/sources/systems-south-asia.json)把 27 项体系、分支和历法分别关联到 36 条来源，列出输入要求、可评测的内容和数据权利。

## 哪些资料能换成另一种盘

爪哇 Weton、巴厘 Pawukon 和缅甸 Mahabote 已按同一批香港六例生成题包，各覆盖 30 道原题。历法的独立算例、换日规则和复现命令见[东南亚三种历法对照](southeast-calendars.md)。

| 体系 | 同一份出生资料能生成什么 | 缺项和分歧怎样处理 |
| --- | --- | --- |
| 印度 Jyotiṣa 本命占星 | Horā 中的 Jātaka 处理个人出生。Parāśarī 可取上升点 Lagna、行星星座、宫位、月宿、分盘和 Vimśottarī 大运。Jaimini 另有指标星 Kāraka、星座相位、Arūḍha 和自身的运限。 | 两派可用相同时地。先定恒星黄道岁差值（如 Lahiri）、宫制、月交点、分盘及运限版本，并分别给出各派所需字段。相同出生资料画成南北印度两种方格布局，仍是同一盘。[Calicut 大学教材](https://sde.uoc.ac.in/sites/default/files/sde_videos/SKT2C08%28General%29.pdf)、[ICAS 进阶课程](https://icasindia.org/ICAS/JyotishVisharada.html) |
| 印度 KP 与 Tājika | KP（Krishnamurti Paddhati）用宫头、星宿主星及次主星。Tājika 年盘可由本命太阳位置和指定年度求太阳回归。 | KP 对钟点精度敏感；约时须检查区间内宫头是否跨分界。年盘要注明选定年度和年盘地点口径。问运到哪一年应两组一致。[KP 方法](https://jyotishsarathi.com/en/guides/kp-astrology-basics)、[《年占宝珠》校译目录](https://wellcomecollection.org/works/xtr24m57) |
| 印度历算、问事、择时与 Nāḍī | Gaṇita/Siddhānta 处理历算，Saṃhitā 有公共征兆等内容。Pañcāṅga 的五项历日成分可作计算题。Praśna 按发问时刻起盘，Muhūrta 选择行事时刻。梵文 Nāḍī 文本中有生盘解释，也有现代拇指纹寻叶传统。 | 就问事、择时及寻叶另出相应任务。已有命主生日不能替代发问时间、拟行事地点或寻叶过程。印度气象部门历书可用于检查历算。[官方年历](https://mausam.imd.gov.in/responsive/rashtriyPanchang.php)、[隆德大学 Nāḍī 专著](https://lup.lub.lu.se/search/publication/9d12b260-b9e8-4a70-87bf-a3a411882279) |
| 尼泊尔 Jyotiṣa | 可按当地历书及时间地点生成 Janma Kuṇḍalī。职业教育课程和国家历书发布公告提供本地规则来源。 | 原日期先辨 Bikram Sambat 与公历，再核闰月、当地日界与历史时区。跨国出生应使用真实地点。[尼泊尔职业课程](https://ctevt.org.np/public/uploads/docs/2019-06-11_Prarambhik%20Jyotish%20Curriculum%20L-%201%20Final.pdf)、[历书委员会](https://npns.gov.np/content/10/panchanga-publication-20830602/) |
| 斯里兰卡 Kendara、Porondam | Kendara 是个人生盘。僧伽罗传统 Visi Porondam 用双方命盘核对二十项婚配因素。 | 一人出生资料可排本人盘；原问题若询问两人婚配，需要双方资料。包含科伦坡历史调钟年份的个案要按当时当地钟点换算。已有 5,000 则征婚启事的研究统计人们是否要求合盘，未跟踪婚后结果。[国家图书馆非遗调查，第 102 页](https://www.natlib.lk/pdf/ich_sri_lanka.pdf)、[研究者的会议摘要，第 10 页](https://tiikm.com/publication/ICOSS_2017_Abstract_Book.pdf) |
| 藏地历算与占算 | 藏医历算院介绍时轮历算及元素占算；后者使用五行、十二年属、八卦和九宫数。完整本命服务登记性别、出生日、时、地等信息。 | 粗粒度年属与完整生盘要分开。Phugpa、Tsurphu 及不丹、蒙古历的年/月/日并非处处相同。公历转藏历需保留闰月、缺日、重复日的位置；登记服务所需的姓名可在受试材料中以编号代替。[藏医历算院](https://mentseekhang.org/introduction-to-tibetan-astrology/)、[输入说明](https://mentseekhang.org/faq/)、[Janson 历算论文](https://www2.math.uu.se/~svantejs/papers/calendars/tibet.pdf) |
| 泰国 Suriyayātra 与 Phrommachat | 前者可按指定地点和时刻生成上升点及星位；后者有按十二动物年等规则排列的手册。 | 学术论文曾用清迈建城盘校核建城时刻和星位，这是历史历算例。仅给生肖年时，不能直接推导个人上升点。[清迈原研究](https://sjst.psu.ac.th/journal/45-3/16.pdf)、[大英图书馆 Or 13650](https://searcharchives.bl.uk/catalog/032-001608339) |
| 缅甸 Mahabote、八日分类及传统生盘 | Yan Naing Aye 的开源历算把公历当地日转为缅历年与星期，据此算七类 Mahabote。另一种八日分类把星期三分上午、下午。 | 当地日期足以求前者，不能拿七类公式替代八日分类。周三缺时应列两种可能。完整 Zata 生盘另有出生档案与盘式。[原作者代码](https://github.com/yan9a/mmcal/tree/9bd2349f168972daff44be026877080bb55e3a37)、[缅甸历史辞典](https://ndl.ethernet.edu.et/bitstream/123456789/54155/1/61.pdf.pdf)、[Zata 馆藏说明](https://www.alvin-portal.org/alvin/attachment/document/alvin-record%3A467927/ATTACHMENT-0010.pdf) |
| 巴厘 Pawukon、爪哇 Weton | 巴厘 Pawukon 含三十个七日的 wuku，每 210 日重复，相关 Otonan 是出生纪念仪式。爪哇 Weton 把七日星期与五日 Pasaran 配对，每 35 日重复，可按表得 Neptu 数。 | 二者都可用当地历日及各自周期起点重算。跨日界或不明历法需保留两种日期。重复组合会让不同出生者获得相同输入，评测应登记碰撞数量。[印尼政府巴厘习俗志，第 98 页](https://repositori.kemendikdasmen.go.id/26958/1/ADAT%20ISTIADAT%20DAERAH%20BALI%201976-1977.pdf)、[爪哇研究中心](https://javanologi.uns.ac.id/2022/10/17/weton-en/) |
| 老挝、柬埔寨 | 老挝琅勃拉邦有按阴历出生日算个人运势的手稿，也讨论村、市、国家。法国馆藏目录有高棉学者译出的占星用表。 | 老挝本可作为复原历日算法的原件线索，高棉本先做转录并确认输入。两者均未检得主办方核分的同题成绩或附事后外证的逐例卷。[DREAMSEA 馆藏](https://www.hmmlcloud.org/dreamsea/detail.php?msid=3364)、[法国馆藏目录](https://ccfr.bnf.fr/portailccfr/ark%3A/16871/004b79171415) |
| 越南 Tử Vi 与按出生年合婚 | Tử Vi 是越南紫微传统；可以把同一人的日、时按越南历和派别排盘。按出生年判婚配是另一项做法，人口研究有外部婚配记录。 | 要给研究新增一条 Tử Vi 轨，须说明越南历转换及安星版本，与现有紫微轨逐字段比较。越南普查只提供出生年月，论文用公历一月归入上个农历年估算年属；普查所记地区也不等于出生地点。[本地排盘实例](https://nhatnguyet.org/en/tien-ich/tu-vi)、[婚配原研究附录 A](https://www.econ.cuhk.edu.hk/wp-content/uploads/2025/08/AstroMatrimony-CDN-July2024.pdf) |

## 真人对照能用到哪一步

**浦那试验可以引用人类成绩，不能直接抽取原题重跑。** Narlikar、Kunte、Dabholkar 和 Ghatpande 于 2008 年在马哈拉施特拉邦开展试验，2009 年发表于 *Current Science* 96(5), 641–643。两组儿童各 100 人，一组来自学业表现优秀的学生，一组来自特殊教育学校。生日、时刻和地点由家长提供，研究者排盘、编码，浦那大学统计人员保管对应关系。占星师按编码盘判断组别，判定依据是既有学校记录，并无统一的逐人智力量表。作者确认遮蔽身份，所见材料未逐字段交代发出的盘是否同时遮去了日期、地点和钟点。[论文书目与摘要](https://openurl.ebsco.com/contentitem/gcd%3A37600100?id=ebsco%3Agcd%3A37600100)、[负责人详报](https://skepticalinquirer.org/2013/03/an-indian-test-of-indian-astrology/)

51 人索取试卷、27 人交卷，每人从同一池随机领 40 盘。详报给出的个人最高分是 24/40，平均 17.25/40；另一个机构看完整 200 盘，答对 102 盘。不同个人的试卷有重合，27 × 40 是作答次数，独特命盘仍是 200 张。公开材料可核总分及成绩分布，未找到可下载的逐盘输入、参与者分配、作答与目标标签。2022 年同一研究团队成员另将两组扩至各 338 人，比较 16 项原则在 34 个对象上的分布，补样包括有较高学历的成人，应视为有重合的规则分析。[负责人所列个人与机构成绩](https://skepticalinquirer.org/2013/03/an-indian-test-of-indian-astrology/)、[后续作者对样本与规则的说明](https://skepticalinquirer.org/2022/05/indian-astrology-a-reality-check/)

印度也有公开的学科考试。德里大学 2024 年 5 月的原卷直接考 Jyotiṣa 体系，UGC-NET 2014 年 6 月第 73 科有原卷及官方答案目录，但该科同时包括语法、逻辑、哲学等内容。二者适合筛选原始知识题；在没有对应发布的考生答卷或成绩时，不能给这些题附加“冠军分数”。本轮未核实到本区域同时公开个人出生时地、独立经历标签和参赛者逐题得分的比赛。[德里大学试卷](https://sanskrit.du.ac.in/userfiles/downloads/QuestionPapers/MAQuestionPapers/May2024/4thSemMay2024/OEC_121303410_I_Survey%20of%20Indian%20Astrology.pdf)、[UGC 原题索引](https://www.ugcnetonline.in/question_papers_june2014.php)、[同届答案索引](https://www.ugcnetonline.in/Updated_keys_june2014.php)

越南的婚姻研究有独立的人口普查与家庭调查数据，能研究人们是否依合婚信念择偶、亲友是否改变援助。论文附录列出 1989、1999、2009 年普查抽样和出生年月换算方式。要重做个体分析需按 IPUMS 的微观数据使用条件申请，无法从论文附录补出具体出生日时供各体系同题运算。[原研究与样本附录](https://www.econ.cuhk.edu.hk/wp-content/uploads/2025/08/AstroMatrimony-CDN-July2024.pdf)

## 可复建的题库和已有 AI 结果

| 来源 | 公开的题目或结果 | 在本项目可作何种比较 |
| --- | --- | --- |
| Vedic Kundli Report Pipeline | 三个虚构出生盘，每盘分 12 段任务，共 36 项。固定版本公开每项给模型的材料、生成文本、参照文本、评分细目和总表，已在本地取得。三盘整份报告的加权分为 75.2、75.0、74.9。 | 可用同一输入和评分细目逐项比较报告覆盖、盘面事实及解释质量。日志的模型标签是 `claude-haiku-5-5`，三次均为 `provider=file` 回放；模型身份来自作者记录，未见服务商逐次回执。三个命主均为虚构，不计人生事件命中率。[固定版本与说明](https://github.com/sap-bhatt/vedic-kundli-report-pipeline/tree/ede7029d00b6300016f339e4238f61f5285d516c)、[逐任务原分](https://github.com/sap-bhatt/vedic-kundli-report-pipeline/blob/ede7029d00b6300016f339e4238f61f5285d516c/examples/scores.json) |
| OurNakshatra 印度占星问答 | 取到固定版本的完整 JSONL，602 行，包含题干、回答、来源。去掉首尾空白后有 594 个不同的题干。数据卡标为训练集，采用 CC BY 4.0。 | 可立即重建术语、规则检索和知识问答。数据公开时间早于测试时须报告可能的训练暴露。同题干先分组，再决定是否有多个可接受回答；缺少既有模型逐题作答。[固定版本](https://huggingface.co/datasets/OurNakshatra/ournakshatra-vedic-astrology-core/tree/dd1934fa80f58cdb636f83ca4f8e23b2cfd6aa9e) |
| Vedic AI 的 Kundli Milan | 产品作者枚举双方各 108 种月宿分段，报告 11,664 对、93,312 项因素与参考表一致。实际下载的 JSON 含 4 个合成输入及相应逐项结果，包含缺时和夏令时重复钟点。 | 可用这 4 个样例检查星历、时区与分数含义。其余 11,664 对是作者公布的汇总，配对计分一致性不能充当真实婚姻结果。[方法](https://vedicai.co.in/accuracy/kundli-milan)、[原始四例 JSON](https://vedicai.co.in/accuracy/kundli-milan/fixtures.json) |
| Vidhata 的三模型排盘 | 2026-11-13，31 盘 × 2 次 × 3 模型，合计 186 次，均无工具。作者报告六项核心字段全对率为 GPT-5.5 76%、Claude Opus 5.5 85%、Gemini Pro 31%。31 盘中仅 5 盘为普通例，其余多经筛选靠近边界。 | 可引用为该批困难盘的模型汇总。页面另用单盘六问评价语言和内容。未找到可按题 ID 对齐的请求、输出和判卷文件，不能作本项目人生经历题的人机同题对照。[原报告](https://vidhata.app/ai-astrology-benchmark) |
| Kundly AstroBench | 产品方 2026-10-11 快照含 303 次咨询；报告 27,182 个计算值符合参考，1,383 条盘面陈述中有 1,378 条正确。后来修改了方法与模型。 | 可作为把“计算值”“模型陈述”“解释评分”分别计数的实例。网页提供汇总，其中 303 次咨询不是 303 个有外证的命例。[原报告](https://getkundly.com/accuracy/) |
| AstroGenesis 事件排序 | 同一网站登记 570 人、3,445 个有记录的历史事件，按 Vimśottarī 大运子期排序。网页称真实盘、安慰剂盘、随机放窗的前 30 窗捕获率分别为 80.2%、81.9%、79.4%；结果 JSON 的 `published_summary.top30` 则给出 81.94%、匹配随机窗 61.19%、所选窗覆盖生涯时间 86.50%。 | 网页与下载件的数值或对照口径不一致，须按版本和对照定义引用，不能拼成同一结果；回顾性评估集在开发中已看过。JSON 为分组汇总，没有 3,445 行独立预测回执，适合借鉴时间窗覆盖与错盘控制。[网页](https://astrogenesis.net/benchmark)、[结果 JSON](https://astrogenesis.net/dated-event-benchmark.json)、[规范](https://astrogenesis.net/benchmark-spec.json) |
| astro-timing-study | 独立开发者公布规则代码、预注册文档、结果 JSON 及后续修正。基于 Astro-Databank 记录，涉及 K. N. Rao、Parāśarī 及 KP 等规则。 | 可借鉴错配出生盘、按人物和发生日期处理依赖的设计。作者明确不附清洗后数据库；代码 MIT 与原数据授权分别适用。[固定版本与修正记录](https://github.com/L0ad1ing/astro-timing-study/tree/73a021e0080e0634b606c1b1994da04c2adbfe3e)、[数据说明](https://github.com/L0ad1ing/astro-timing-study/blob/73a021e0080e0634b606c1b1994da04c2adbfe3e/data/README.md) |

**另有一份公开百题，其答案没有通过星历复核。** Hugging Face 的 `Torilando1998/vedic-ephermeris-benchmark` 带有 100 个唯一案例 ID。使用每行给出的当地时刻、IANA 时区和经纬度，用 Swiss Ephemeris 2.10.03、Moshier 星历及标准 Lahiri 岁差重算，太阳所在星座相符 0/100，月亮 11/100，上升点 8/100。所谓原始模型错误率在每行都写同一个 94.2%，无对应模型、答案或得分。保留文件指纹供复核，排盘答案与模型基准分均不采用。[发布者标注的方法和固定数据版本](https://huggingface.co/datasets/Torilando1998/vedic-ephermeris-benchmark/tree/c0e4cc90597fecfb086bb5020c8382240b5ebc9c)

## 如何接到现有同题卷

香港六例已经生成爪哇 Weton、巴厘 Pawukon、缅甸 Mahabote、藏式普巴历生年，以及印度 D1 加 Vimśottarī 运限五种视图，每种都与原卷共用 30 道题。藏式卷给出生年元素、年属和九宫数，印度卷保留原 D1 并给出大运、出生分运和余年。[东南亚三种历盘](southeast-calendars.md) · [藏式生年与印度运限](tibetan-vimshottari.md)

先按[双排协议](chart-protocol.md)区分精确钟点、时辰代表值及缺时个案。若属历日法，从当地日历取日，无需虚构出生城市；若属天球本命盘，生地和历史时区须有来源。原卷里记有“严格资料”的题也要核出生地能否定位到计算所需精度。遇到边界，用该人的实际时段检查上升点、月宿及本题所需分盘是否稳定；公布所有体系共同覆盖的案例数及题数，再比较相同问题。

受试模型只看该体系排好的盘、原题和选项；同一人的姓名、原生日时地和外部履历留在主办方。日时地从提示里删除只能减少直接识别，盘面仍可能指向出生时代；若使用名人，另登记身份可识别性。历算题用历书或独立引擎给分，术语题用公开参考作答，人生经历题沿用有外部证据的结局。这样可以分别回答“算对了吗”“懂这条规则吗”和“换盘后同题表现怎样”。
