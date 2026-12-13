# 法国历史出生钟点的换算

法国档案年龄题已从正式题库撤出。下文保留历史民用时换算、市镇坐标和来源核验记录。[现行命理主卷](china-time.md)

258 份首次当选议员档案中，66 份可以确定本组采用的民用时制和市镇坐标。其中 21 人出生于 1891 年法国统一时间以前。431 份寿命档案中可确定 420 份。出生钟点来自 Open Gauquelin 的登记，出生市镇由国民议会履历或法国统计部门死亡档案交叉核对。时制通过后仍保留钟点的原始粒度。职业组这 66 人中有 54 人记为整点、8 人记为半点、4 人记为其他分钟。65 人的出生资料在原库列为 5 级、待核出生证，1 人列为 2 级、已关联出生证。寿命组 420 人均为原库 5 级。[Open Gauquelin 字段与数据](https://opengauquelin.org/downloads)

## 钟面指哪一种时间

**统一以前。** 巴黎市钟在 19 世纪上半叶已采用巴黎天文台子午线的平太阳时。外地的市钟、车站、港口授时可能采用不同标准。里昂档案记录，1889 年 12 月 17 日市议会决定次年 1 月 1 日将公共时钟改为巴黎时。布雷斯特市镇采用自己的地方时，车站和电报局另有巴黎时。具备地方钟证据的命例以民事出生登记为准。地方平时按市镇东经每度 240 秒换算，格林尼治平时等于当地记录时间减去经度对应的秒数。巴黎平时则统一减 561 秒。贝桑松天文台在 1885 年起陆续配置授时设备，1890 年改发巴黎时。该批两份较早的贝桑松材料保留两种钟表方案。[巴黎天文台时间史，第 3 页](https://syrte.obspm.fr/jsr/journees2005/pdf/s1_17_Debarbat.pdf#page=3) · [里昂市档案](https://www.archives-lyon.fr/arrive-a-lyon?page=298) · [布雷斯特及其他布列塔尼市镇](https://www.ahicf.com/post/la-bretagne-a-l-heure-du-train-1857-1891) · [贝桑松授时设备](https://inventaire-patrimoine.bourgognefranchecomte.fr/dossier/IM25001977) · [Baillaud 的市钟研究](https://journals.openedition.org/rhcf/pdf/416#page=5)

**1891 年统一。** 3 月 14 日签署的法律以巴黎平时为法国和阿尔及利亚的法定时间，见 3 月 15 日《共和国公报》第 73 期第 1233 页。IANA 在 3 月 16 日把巴黎时区的名称从 LMT 改为 PMT，两段数值均为 +00:09:21。旧段代表巴黎当地，不能推给全国。外地执行新法还涉及公报送达和地方市钟调整，本组把 3 月 14 至 20 日的外地交界记录单独核对。此跨度是筛选规则。[1891 年法律原件定位](https://gallica.bnf.fr/ark:/12148/bpt6k64415343/f1) · [1891 年 2 月参议院辩论，第 72 页](https://gallica.bnf.fr/ark:/12148/bpt6k6217603f/f2) · [1870 年公报施行规则](https://gallica.bnf.fr/ark:/12148/bpt6k6580187w/f1) · [IANA 的法国规则及来源批注](https://data.iana.org/time-zones/tzdb/europe)

**1911 年改时。** 3 月 9 日法律规定，法国和阿尔及利亚的法定时间为巴黎平时减去 9 分 21 秒。3 月 10 日至 11 日的午夜，邮政、电报和电话系统按新时制运行。IANA 将转换放在旧时钟到达 3 月 11 日 00:00 时，对应格林尼治平时 3 月 10 日 23:50:39。按这个规则，旧钟面 3 月 10 日 23:50:39 至 23:59:59 有两种换算结果。后续日期在法国夏令时施行后要按当年法定钟点转换。这里的历史格林尼治平时作为排盘程序的 UT 输入，秒级偏移属于时制算法，出生记录的精度另按原件判断。[1911 年法律，Légifrance](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000868660) · [公报原刊第 1882 页及邮电命令](https://gallica.bnf.fr/ark:/12148/bpt6k2022333z/f2) · [原件法文转录](https://mm.icann.org/pipermail/tz/2020-June/029101.html)

**历史疆界。** 1871 至 1918 年现今下莱茵、上莱茵和摩泽尔省主要地区属德国。贝尔福留在法国。本组对相关边界时期单列管辖核验，还检查了一战前线、萨伏依和尼斯划归法国以前的资料。两份入选文件均无按法国时制处理的德属阿尔萨斯或摩泽尔命例。IANA 的地理分区以 1970 年以后时钟一致为主要条件，早期个案仍需按当时所在地核验。[法国国家图书馆历史说明](https://catalogue.bnf.fr/ark:/12148/cb121148093) · [阿尔萨斯档案馆](https://archives.alsace.eu/informations-pratiques/preparer-sa-visite/precisions-historiques/) · [IANA 的历史覆盖说明](https://data.iana.org/time-zones/tzdb/theory.html#scope)

## 入选与排除

职业组的 66 人中，45 人按统一后的法定时间换算，21 人有统一以前的地方钟证据。187 人保留地方平时和巴黎平时两种计算结果，用于盘面对生时的敏感性分析。其中部分早期资料还需核实当地当年是否已采用平太阳时。另有 2 人出生在萨伏依管辖变动前，3 人出生在本项覆盖的法国本土以外。寿命组另有 10 人待核具体坐标，1 人待核一战期间该市镇的适用时制。

将原库坐标与独立行政地理表按市镇和省匹配，寿命档案在必要时也按 INSEE 市镇代码匹配。出生城市已有外证，但原库地理编号为零或坐标距政府所列市镇中心超过 10 公里时，本组改用该市镇中心作为排盘代表点。职业组有 5 处、寿命组有 25 处使用这一替换。每人均记录坐标来源，两种坐标的距离可在本地核对。10 公里是识别省会默认坐标等异常的阈值，出生地址精度仍为市镇级。对有确定时制的命例，换算结果须与原库 UT 相差至多 60 秒。有存录偏移量时还须检查其与钟点及 UT 的关系。[法国政府市镇 API](https://geo.api.gouv.fr/decoupage-administratif/communes) · [Le Puy 更名记录](https://www.insee.fr/fr/statistiques/8643952?geo=COM-43157) · [Sainte-Croix 更名法令](https://www.legifrance.gouv.fr/jorf/article_jo/JORFARTI000041654591)

## 学院当选档案

另批 88 份法兰西学院当选档案中，39 份出生时制和坐标可入选，其中 29 份按国家法定时、10 份按城市钟换算。其余 36 份保留地方平时与巴黎平时两个情景，13 份年代更早，还需查明当地当时采用真太阳时还是平太阳时。入选者中 32 份记为整点、5 份半点、2 份其他分钟，均为 Open Gauquelin 的 5 级记录。

学院组有两份布鲁塞尔出生记录。1892 年 5 月 1 日开始统一采用格林尼治平时，之前的布鲁塞尔市钟按当地平时计算，本次用 IANA 登记的 +00:17:30。原库两份 UT 与重算值相差不超过 30 秒。两份均核对布鲁塞尔城市参考点。法国旧市镇 Colombier-Châtelot 后并入 Saint-Maurice-Colombier，按 INSEE 的合并记录补上对应关系。[列日大学收藏的 1892 年改时说明](https://orbi.uliege.be/bitstream/2268/167172/1/La%20nouvelle%20heure%20officielle-instructions%20pour%20les%20observateurs.pdf) · [比利时皇家天文台](https://robinfo.oma.be/fr/astro-info/heure/) · [IANA 布鲁塞尔时制](https://data.iana.org/time-zones/tzdb/europe) · [INSEE 市镇变动记录](https://www.insee.fr/fr/metadonnees/historique-commune?debut=0&departement=25&modification=MF&p-debut=1980&p-fin=2010)

## 奥运田径首次出赛档案

法国夏季奥运田径首次出赛的新增档案共有 34 份，市镇和民用钟均有换算依据。32 份沿用法国全国规则，另两份按当地历史管辖处理。1906 年的里博维莱（Ribeauvillé）处于德意志帝国管辖，按 1893 年帝国法律采用中欧时，较格林尼治平时快一小时。瑟克兰（Seclin）在 1940 年 5 月底已受占领，6 月的出生记录依当地德军夏时换算，较格林尼治平时快两小时。两份的格林尼治时均与原库换算相符。34 人中 25 份记为整点、5 份半点、4 份其他分钟，均为原库 5 级。[德国联邦物理技术研究院所收法令影印，第 93 页原件](https://www.ptb.de/cms/fileadmin/internet/publikationen/masstaebe/Hefte_Komplett_PDF/mst12.pdf#page=40) · [瑟克兰市政府的现场回忆记录](https://ville-seclin.fr/actualites/1625-memoire-le-temoignage-d-octavie-duprez-2) · [法国北部当时张贴的改时令](https://www.ccra.fr/image/decouvrir/39-45/39-45_expositionccra.pdf#page=19) · [Poulle 的占领区时间研究](https://www.persee.fr/doc/bec_0373-6237_1999_num_157_2_450989?pageId=T1_495)

## 诺奖首次获奖档案

33 份候选中，法国本土 19 份有 11 份通过地点、钟时和原存格林尼治时的一致性检查。其中 6 份按有当地依据的旧时制换算，5 份按全国规则换算。10 份原始钟时记为整点，1 份半点，原库均标 5 级。其余 8 份法国记录中，7 份仍有地方平时与巴黎平时两种解释，1 份需区分地方视太阳时与平太阳时。美国、意大利和荷兰共 13 份留待各地时间史核验。

另有 1 份历史法属阿尔及利亚记录。两份原资料的坐标相距约 1 公里，却共同落在意大利同名市镇，距离正确的阿尔及利亚市镇约 856 公里。1911 年法律将当时当地民用钟定在格林尼治平时，原档所存格林尼治时与按法令换算的结果仍差一小时。逐人档记录了正确市镇、法律换算结果和原值，保留该条供独立订正。[法国 1911 年法令](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000868660) · [IANA 阿尔及利亚历次时制](https://data.iana.org/time-zones/tzdb/africa) · [安纳巴大学的城市沿革与位置](https://biblio.univ-annaba.dz/wp-content/uploads/2019/11/These-Matoug-Hichem.pdf#page=40) · [GeoNames 市镇坐标](https://www.geonames.org/2499054/commune-de-drean.html)

## 市镇史补录

波尔多在 1889 年 5 月 1 日采用巴黎平时，鲁昂自 1880 年起收到巴黎天文台传来的时号。按两地采用巴黎授时前的地方平时补录，并逐条核对原档格林尼治时及市镇位置，可在原表之外增收议会 3 份、学院 1 份、诺奖 2 份。计入补录后，三类事件分别有 69、40、13 份可以换算。不同事件可属于同一个人。里尔市议会 1899 年仍讨论过大广场钟相对车站提前五分钟的军方安排；这些记载未给出早年民用出生登记采用的基准。[Dastre 的同期记述](https://fr.wikisource.org/wiki/Questions_scientifiques_-_L%E2%80%99Heure_l%C3%A9gale/01) · [波尔多市镇钟史研究](https://www.persee.fr/doc/anami_0003-4398_2022_num_134_319_9129) · [Baillaud 的法国授时史研究](https://journals.openedition.org/rhcf/pdf/416#page=5) · [里尔市议会原件，第 31 页](https://archives.lille.fr/media/f7c367a2-ca0b-43f9-887b-0ac57c019afe.pdf#page=31)

## 复现历史钟时核验

以单独的 Python 环境从仓库根目录运行。前两个参数指本机已经重建的职业事件与寿命候选文件。`OUTPUT` 是仓库之外的新目录。程序按实际使用的字段及顺序核验两批输入，再对两份输出逐字节比对冻结的摘要。[职业事件构建器](../scripts/build_french_deputies.py) · [法国寿命档案构建器](../scripts/match_french_deaths.py) · [规约与来源锁](../data/protocols/french-birth-clocks.json)

```shell
python -m pip install tzdata==2025.3
python scripts/check_french_birth_clocks.py --career CAREER/elected.private.jsonl --deaths DEATHS/candidates-private.jsonl --output OUTPUT
python scripts/check_french_event_clocks.py --cohort academie --input AWARDS/academie-elections.private.jsonl --output ACADEMIE_OUTPUT
python scripts/check_french_event_clocks.py --cohort athletics --input AWARDS/athletics-first-games.private.jsonl --output ATHLETICS_OUTPUT
python scripts/check_french_event_clocks.py --cohort nobel --input AWARDS/nobel-first-awards.private.jsonl --output NOBEL_OUTPUT
python scripts/check_french_municipal_additions.py --input NOBEL_OUTPUT/nobel.private.jsonl --output NOBEL_ADDITIONS
```

各批次分别生成同名逐人文件和 `summary.json`，市镇补录生成 `municipal-additions.private.jsonl`。最后一条命令也接受议会和学院的原始换算文件。历史核验用 `ogid` 关联原档，记录核定的 UT 和市镇坐标。逐人文件只在本地生成。

随代码提供的独立地理快照仅含 34,969 个市镇的名称、代码、省份和中心坐标。档案提取自 data.gouv.fr / Etalab 的行政地理 API，原始行政名称和代码来自 INSEE 等，适用 Licence Ouverte 2.0；坐标数据库随法国官方几何数据按 ODbL 1.0 标明来源，其全国资料还含供应方列明的 OpenStreetMap 贡献者海外几何数据。快照取得日期为 2026 年 12 月 11 日。复用个人档案时同时遵守 Open Gauquelin 的 CC BY-SA 4.0 和相关原始档案条件。[行政字段来源及许可](https://www.data.gouv.fr/datasets/decoupage-administratif-1) · [几何数据及 ODbL 许可](https://www.data.gouv.fr/datasets/contours-administratifs) · [ODbL 1.0 原文](https://opendatacommons.org/licenses/odbl/1-0/) · [Open Gauquelin 许可](https://opengauquelin.org/about)
