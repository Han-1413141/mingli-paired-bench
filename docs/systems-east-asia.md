# 东亚生辰命理的同题比较

现有香港赛事卷可以直接比较子平、紫微和新接入的韩国唐四柱。**唐四柱已经排出冠军百题全部 20 张盘，也给已有的六例 30 题生成了第三种东亚盘面。** 同一个人始终对应同一组题。香港赛分属于当届参赛人，至今未取得当届冠军用唐四柱逐题作答的记录。[原有人类参照](human-baselines.md) · [唐四柱复排协议](../data/protocols/dangsaju.json)

东亚文献还提供两种参照。日本和清代各有一个可查原始生辰、另可核对有日期结局的公共历史人物。越南论坛保留了一道由命盘推断事件的同题记录，可核对一位参赛者交卷、提示与公布答案的先后。韩国的民间资格登记和日本机构的入馆选拔，都没有给出可换算成同题命中率的成绩。[来源及证据登记](../data/sources/systems-east-asia.json)

## 韩国唐四柱怎样排，怎样比较

子平写出四组干支。唐四柱（당사주）把十二星按子至亥排成一圈，从生年的地支找到第一颗星。以这颗星为正月，数到出生月得到月星；以月星为初一，数到出生日得到日星；再以日星为子时，数到出生时支得到时星。四星依次对应初年、中年、晚年和平生。韩国国立韩文博物馆 2021 年介绍的十件馆藏中，有多件同一传统但题名不同的写本，不宜按书名重复计算体系。[韩国学中央研究院《韩国民族文化大百科》唐四柱](https://encykorea.aks.ac.kr/Article/E0013895)、[韩国国立韩文博物馆馆藏唐四柱写本](https://www.hangeul.go.kr/webzine/202111/sub1_2.html)。

两个公开算例均可逐位核对。2011 年韩国报刊所举蛇年三月初四辰时，年、月、日、时四星依次为天文、天驿、天艺、天权。另一篇教程明确给出虚构算例，马年三月初八午时得天福、天孤、天破、天刃。本地程序与这八处落星全部一致，另通过韩国阴阳历库公布的一例闰月和一例平月日期转换。[韩国报刊唐四柱逐步算例，2011](https://www.yeongnam.com/web/view.php?key=20110811.010260723550001)、[马年合成唐四柱算例](https://sajurok.com/column/dangsaju-meaning-how-to-read)、[韩国阴阳历离线库 0.3.1](https://pypi.org/project/korean-lunar-calendar/0.3.1/)。

本次固定韩国阴历表，以阴历新年换年，闰月沿用同名月序。外国命例以出生地当地标准日期进入该历表，以当地时支推星。原卷写时支时照录，写精确钟点且明示夏令时时先扣一小时，跨午夜随日期换算。这个选择保持各术数看到同一场出生的原题记载。另一种韩国软件对韩国输入统一减 30 分钟再换日，两种口径应分别登记。[韩国唐四柱实现公开历法、闰月和钟点口径](https://yeok.kr/dangsaju/)。

| 题卷 | 本次完成 | 使用条件 |
| --- | ---: | --- |
| 香港四届冠军百题 | 20 例，100 题 | 18 例只记时支，2 例记有钟点。3 例缺地名及时区，可按题载日期和时支排星；限制在原有严格资料子集时为 17 例、85 题。 |
| 跨体系冻结的迁移卷 | 6 例，30 题 | 按原无盘包逐例核对题干、选项、共同资料及摘要，只替换盘面。所有命例保留原题顺序。 |
| 唐四柱公开算例 | 2 例，8 个落星 | 检验算法，独立于人生命中率。 |

净盘只含四颗星及其对应阶段，按每个命例单独提供给受试者。原冻结包与按公开协议重建的六份无盘卷逐字节相同。程序核对六个命例及其顺序、各自的题号顺序、共享资料摘要和无盘卷文件摘要，再交付追加条件。两套母包均生成相同的唐四柱题包和交接索引。机器协议保留首批母包的完整文件摘要供追溯。[生成模块](../src/mingli_paired/dangsaju.py) · [机器协议](../data/protocols/dangsaju.json)

唐四柱的历日换算使用 [korean-lunar-calendar 0.3.1](https://pypi.org/project/korean-lunar-calendar/0.3.1/)，四星推法按上列韩国学中央研究院条目实现。香港原实验的八字盘来自 `mingli-agent-cli 0.4.0`，紫微盘还使用 `ziwei-cli 0.1.0`。开源复排分别使用 lunar-python 1.4.8 和 iztro 2.6.5。唐四柱追加条件只读取这几种母包中的无盘题卷。西洋与印度占星的星历和岁差设置沿用香港迁移协议。[香港多体系协议](../data/protocols/natal-migration.json) · [八字与紫微引擎来源](chart-protocol.md)

在仓库根目录安装 `korean-lunar-calendar==0.3.1` 和本项目。下例生成冠军百题净盘，同时给既有迁移卷增建一套题包。输出目录应为尚不存在的新目录。仅需要百题净盘时省略 `--matched-pack`。

```sh
python -m mingli_paired.dangsaju --root ../mingli-paired-bench-local --matched-pack ../mingli-paired-bench-local/natal-public-v2-verification/public-pack --output ../mingli-paired-bench-local/dangsaju-output
```

## 哪些名称对应不同的算法

| 体系与地区 | 同一生辰转换出的盘面 | 输入差异与评分用途 |
| --- | --- | --- |
| 子平四柱，中国、日本、韩国、越南 | 年月日时四柱，配大运。日语“四柱推命”、韩语“사주명리”、越南语“Tứ Trụ／Tử Bình”可指这一家族。 | 记录节月、换日、地方时及起运口径。格局、调候和盲派可在同一盘上按各自明定的规则分别读盘。原题标明盲派，也不能代替选手的方法记录。[国立政治大学《子平学之理论研究》](https://thesis.lib.nccu.edu.tw/thesis/detail/f55bc057bbdefe8bf032062c9dc542ec/)、[《命理珍宝》作者及出版方的盲派书介](https://play.google.com/store/books/details?id=Sbx8EAAAQBAJ)、[韩国四柱命理民俗研究，含子平、唐四柱、土亭](https://dl.nanet.go.kr/detail/KDMT1201076761) |
| 紫微斗数，中国与越南 | 阴历年月日和时支安命宫、身宫和星曜。区分三方四正的读法、飞星四化的取法，以及生年四化表和大限方向。 | 性别及年阴阳影响顺逆。越南 Tử Vi 的具体实现对闰月、火铃起法及特定天干四化表有版本差；保留安星表来源。越南历史历与将现代历法外推的结果也会不同。[ISZN 第二届命理师大赛题解、成绩](https://iszntw.ezycourse.com/zh/blog/2023-international-purple-micro-society-second-numerologist-competition-exam/)、[越南国立河内大学，越南民间紫微与相术](https://js.vnu.edu.vn/SSH/article/download/2299/2186)、[越南语紫微安星实现，自述规则与版本分歧](https://nhatnguyet.org/en/tien-ich/tu-vi)、[胡玉德，越南历史历与推算历的区别](https://honguyenviet.com/amlich/vncal_en.html) |
| 五星星命、七政四余，中国 | 日月五星、虚曜在星宿和宫度的位置。琴堂、果老等称谓应指明所据文本。 | 核对历元、宿距、计算虚曜的方法。要复算地方升点须有地点和可换算的时刻。敦煌 P.4071 留下十一曜位置文字；原圆盘图已佚，研究者逐项比对天文计算。可以检验复原盘面。[敦煌 P.4071 释读及十一曜位置的比较](https://www.jstage.jst.go.jp/article/historiascientiarum/26/3/26_153/_article)、[《星学大成》四库本](https://zh.wikisource.org/wiki/星學大成_(四庫全書本)/全覽) |
| 河洛理数与称骨，中国 | 前者以生辰干支取数，起卦、取元堂并推岁运；后者给年月日时查重量，按总量查歌。两者基础输出不同。 | 分别锁定起卦法和重量表。有男女分例时保留题载性别。可以直接评分卦爻或分量；欲检验经历则另需事实答案。[台湾华文电子书库《大杂字不求人》，见称骨分量年月日时表](https://taiwanebook.ncl.edu.tw/zh-tw/book/NTUL-9900007270/reader)、[《河洛理数》联合馆藏](https://ci.nii.ac.jp/ncid/BA60273537)、[《河洛理数》编者序和目录](https://www.ncc.com.tw/books/goods.php?id=2959&to_cn=1) |
| 铁板神数与出生奇门，中国 | 铁板某些版本用刻分和既知六亲资料选取条文；奇门终身局以出生时刻排九宫。 | 铁板考刻所用的六亲字段须从被测答案剔除。奇门须登记定局及阴阳遁规则，原题属问事时应另录起问时刻。[铁板神数考刻试算的入参](https://www.tiebanshenshuapp.com/trial)、[奇门终身局起例](https://baihuamingli.com/tools/qimen-birth/)、[《兴大中文学报》九宫的术数用途](https://chinese.nchu.edu.tw/files/users/189/40-5.pdf) |
| 唐四柱与土亭秘诀，韩国 | 唐四柱给个人四星；土亭秘诀以年龄及目标年的相关数配生日取卦，常见本为 144 种。 | 土亭法不取出生时，另需目标年，结果含该年各月断语。版本有别；韩国学中央研究院提到 1978 年另有扩编本。[韩国学中央研究院《韩国民族文化大百科》唐四柱](https://encykorea.aks.ac.kr/Article/E0013895)、[韩国学中央研究院《韩国民族文化大百科》土亭秘诀](https://encykorea.aks.ac.kr/Article/E0059207) |
| 高尾流算命学、日本九星气学 | 高尾学馆以出生年月日并列阴占、阳占人体星图；九星气学则据节气年、月推本命星及月命星。 | 高尾基础星图不需要出生时分。九星在立春和节入临界才需分清先后。择方另需日期、起讫地；与本命年月星分开。[高尾学馆命式输入及阴占、阳占](https://www.sanmei-gaku.com/yourself/)、[园田真次郎编《改正方位明鉴》第四版，1934](https://ndlsearch.ndl.go.jp/books/R100000039-I1102174)、[园田等版本的九星规则与原典页码](https://uranahi.com/kyusei/sources/) [香港与法国档案实卷](japanese-natal.md) |
| 宿曜道，日本 | 按旧历月日查二十七宿的简表，与中古宿曜师以行星、宿度和十二宫制作的命盘有实质差异。 | 简表可检验本命宿。Kotyk 讨论两张有年代的中古命盘，图 14 展示其中一例；不能靠一个本命宿复原这类盘。选择吉日又是另一种用途。[《宿曜经》，大正藏 1299](https://dlbs.liberal.ntu.edu.tw/FULLTEXT/sutra/T/T21n1299.pdf)、[Kotyk，Japanese Buddhist Astrology and Astral Magic；图14及其上下文](https://www.jstor.org/stable/26854471)、[日本国立天文台历计算室，二十七宿与二十八宿](https://eco.mtk.nao.ac.jp/koyomi/wiki/C6F3BDBDC8ACBDC9.html) [香港与法国档案实卷](japanese-natal.md) |
| 六星占术，日本现代 | 细木家以生日求运命星，查指定日期的周期，另有配对和方位服务。 | 基础输入及方法归属可核，未取得同卷选手得分。把商业服务所称销量或准确率转为本基准成绩没有数据依据。[细木家六星占术公式应用](https://www.6sei.net/appli) |

蒙古佛教的历算与占卜手稿也值得另编。美国国家医学图书馆所藏图文手册有健康、择时与多种占卜用途。此次仅登记馆藏入口，未将整部手册算成能按现代个人生日复排的一门算法。[蒙古文占星与占卜手稿](https://circulatingnow.nlm.nih.gov/2014/11/13/mongolian-manuscript-comes-to-turning-the-pages/)。

## 同卷参赛者与有日期结局

| 编号 | 已取得的证据 | 可用于什么比较 |
| --- | --- | --- |
| EA-HK、EA-TW | 香港冠军百题、台湾 ISZN 2023 等均已由本项目另册核对。后者有 13 个命盘、40 道四选题和 159 条成绩记录。 | 香港冠军整卷 54/100。台湾学会最高 67.5 分，题目可按选项计命中数。两场各按原口径，不重复收题。[香港记录](human-baselines.md) · [ISZN 记录](iszn.md) |
| EA-VN-01 | 越南论坛 2015 年原帖列一张盘，要求说出事件、涉及谁、在哪年。第 1 页主持人发出事件类别提示，第 2 页有一位参赛者的回答及主持人的确认，第 3 页确认解释并订正干支流年边界。 | 可核对一份**收到提示后**的答卷中一组被主持人认可的三字段回答。原题允许从多个事件中答中一个，盘在其他帖出现过。缺出生地、全场分数及独立亲属关系证据。仅用于定性同卷对照，不换算原赛分。[越南 Tử Vi Lý Số 同卷第一帖](https://tuvilyso.org/forum/index.php?/topic/31879-doan-xem-co-han-lon-xay-ra-trong-3-nam-gan-day/)、[越南 Tử Vi Lý Số 原始交卷及发题人批答，第2页](https://tuvilyso.org/forum/index.php?/topic/31879-doan-xem-co-han-lon-xay-ra-trong-3-nam-gan-day/page/2/)、[越南 Tử Vi Lý Số 第3页的回顾与历年口径订正](https://tuvilyso.org/forum/index.php?/topic/31879-doan-xem-co-han-lon-xay-ra-trong-3-nam-gan-day/page/3/) |
| EA-JP-01 | 日本国立公文书馆的展品说明保存当地出生地和分钟，宫内厅另列结婚、就任和卸任日期。 | 可给同一个案设置日期或年份题，固定区分就任日与典礼日。三项事件归同一人；知名人物易被识别，只作公开人物的外部复核。[日本国立公文书馆，出生公告资料展第30项](https://www.archives.go.jp/exhibition/digital/gozaii/contents/30.html)、[日本宫内厅履历年表](https://www.kunaicho.go.jp/learn/about/history/history02.html) |
| EA-CN-01 | 馆刊引《清高宗实录》保存传统历日与一个时辰；另篇按宫廷档案记载交接职位的日期。馆方另有出生地点辨析。 | 可检验给定生辰时支下的事件年份。涉及地平宫度或子时前后半段的规则，须把时间和地点作为范围，不能给一个虚构的精确分钟。[故宫博物院《紫禁城》2023年第1期，第131页引《清高宗实录》卷一](https://www.dpm.org.cn/Uploads/File/2023/02/09/u63e491b0a8387.pdf)、[故宫博物院：清宫档案及传位礼日期](https://www.dpm.org.cn/building/talk/253744.html)、[故宫博物院：出生地点诸说及档案](https://www.dpm.org.cn/research_talk/248001.html) |

日本天则占馆 2024 年发布的选拔题允许多种术数，主办者称实际收到约十份私信答案，一人通过含复试、面谈的选拔。主办者还考察答题者的解释和沟通，未公开十人的逐题分数。日本四柱能力检定是资格考试，韩国资格登记和 2019 年国际易学大会获奖报道也没有给出完整可比的实战卷。越南另一论坛 2012 年帖首的四选题是发起人示范。以上均未加入现有 716 题目录。[日本天则占馆首次选拔的公开答案与评审口径](https://note.com/ivy_akane/n/nb58eb37b1172)、[日本四柱推命能力检定实施概要](https://www.kentei-uketsuke.com/sys/sityu-suimei/entry)、[韩国命理专家资格登记](https://www.pqi.or.kr/inf/qul/infQulBasDetail.do?qulId=52683)、[2019年国际易学大会获奖报道](https://www.khan.co.kr/article/201912161728018)、[越南 Lý số Việt Nam 2012 开帖规则](https://lyso.vn/xem-tu-vi/mo-quan-nghiem-ly-va-do-vui-voi-la-so-t31561/)。

心理量表与职业资料另有用途。台湾一项研究让三名紫微师判断 243 名学生，以问卷作参照；总体未见显著相关，作者另报亚组结果。韩国四柱人格研究、越南关于婚配信念的经济学研究各有自己的观测单位。韩国公众人物资料卡虽登记 39,494 行，实际发布的命理字段只有年、月、日三柱，可以筛选仅需生日的测项。它们都缺这次比赛所需的“同一命主、原题、真人答案”组合。[韩国四柱与心理量表研究](https://pubmed.ncbi.nlm.nih.gov/25837175/)、[紫微斗数与具信效度心理量表的相关](https://scholars.csmu.edu.tw/entities/publication/0504838a-2de5-459b-9bf3-47ae1c1ea0bf)、[越南婚配信念与家庭行为研究](https://www.ifo.de/en/cesifo/publications/2024/working-paper/astrology-and-matrimony-social-reinforcement-religious-beliefs)、[韩国公众人物职业与三柱资料卡](https://huggingface.co/datasets/brandonrhie/korean-public-figures-saju)。

六爻摇卦、梅花临事取数、大六壬问事用到起问、实占或观察所得的信息；择日、住宅风水还需候选日期、地点或坐向。合婚要两人的资料，姓名法、掌相和面相分别要名字或实际形象。若同一传统另有出生局，将确实用到的出生规则单列。这个界限使不同方法可以围绕同一事件作答，又不会从事后资料倒推命盘。
