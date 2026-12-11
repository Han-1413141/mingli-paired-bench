# 香港比赛命例的本命盘对照

本组收录香港青年术数家协会三届比赛的六个命例，共 30 道原题。西洋本命占星、印度本命占星、八字、紫微斗数和无盘对照各答同样的 30 题。每例的五道题在同一份答卷中，选项保持原序。六例均有主办方公布的题目和答案。此处的出生资料指赛事材料所载，未取得独立出生登记。

| 赛事 | 命例 | 每组题目 | 主办方题面 |
|---|---|---|---|
| 2013 | C011、C012 | Q045–Q054 | [第四届比赛](https://hkjfma.org/?p=412) |
| 2023 | C086、C092 | Q396–Q400、Q426–Q430 | [第十四届比赛](https://hkjfma.org/?p=10091) |
| 2026 | C110、C111 | Q516–Q525 | [第十七届比赛及题图](https://hkjfma.org/?p=13618) |

本组从可核对的香港命例中选取，未抽样覆盖全部赛题。2016 年原百题中的 C029 也进入候选。原帖所载夏令钟点换成标准时后恰逢两个时辰交界，按下述规则剔除。另查过原百题的 C026，转载题面中文写整小时，英文写成相同的整点，按前后半小时复算，上升点偏移可达 10.36°，整宫分配发生变化。最终六例与原百题无交集。[2016 年协会论坛题目快照](https://web.archive.org/web/20190923160006/http://www.forum.hkjfma.org/discuz/forum.php?mod=viewthread&tid=33126&extra=page%3D1) · [2015 年转载题面](http://www.feiyuntiegui.com/?id=2488)

## 出生钟点与两种本命盘

原题明确写出香港和钟表时分。构建器以固定版本的 IANA 时区数据换算 UTC，核对原库的偏移、夏令时标记和天文台的历史日期表。香港只精确到城市，名义坐标采用香港天文台总部 WGS84 北纬 22°18′7.3″、东经 114°10′27.6″。每例按原分钟前后 30 秒、香港地域经纬度界限的四个角点重算。在这八种组合中，六例上升点相对名义位置的最大偏移分别落在 0.49° 到 0.61° 之间，上升星座、行星星座和宫位、月宿和宿足均一致。30 秒表示印刷时间的分钟分辨率，出生记录本身的误差未知。[香港夏令时表](https://www.hko.gov.hk/en/gts/time/Summertime.htm) · [天文台天文计算位置](https://www.weather.gov.hk/en/gts/astronomy/astro_portal.html) · [香港地域界限](https://www.landsd.gov.hk/en/resources/mapping-information/hk-geographic-data.html)

六例中有两例原文记在半点。另以记录时间前后 15 分钟按一分钟取样，并在同一香港参考点和四个地域角点复算。C012 上升经度最多偏移 3.80°，印度盘会改变上升星座、十二宫的星座及宫主和全部九曜的落宫；月宿及宿足保持一致。C092 上升经度最多偏移 3.72°，两种本命盘的星座、落宫、月宿及宿足均保持一致。两例的标准时均落在原来的中国时辰内，C012 的西洋整宫盘亦保持原分宫。这项扩宽时间范围的检查用于解释模型成绩，不改变已冻结题单。

西洋组采用热带黄道和整宫制，给出太阳、月亮、水星至冥王星的地心视黄经、星座和宫位，另列上升点、十二宫及传统七曜宫主。印度组给出 D1 本命盘，以 Lahiri 岁差将真春分点黄经换算到恒星黄道，采用整宫制。九曜包括日月、五大行星、月球平均升交点罗睺和相对的计都，另列月亮的 27 宿及每宿四足。黄经均按从白羊座起算的度数输出。两组只提供本命结构，未附西洋推运表、印度分盘或 Vimshottari 大运表。

计算出生地上升点时使用当地视恒星时、地理纬度和当日真黄赤交角。Lahiri 岁差以 Swiss Ephemeris 2.10 的 J2000 平黄道值 23.8570923254552° 为锚，使用 ERFA 的 IAU 2006 总岁差及章动。此处给出数值实现版本，以便区分不同版本和变体。[Astronomy Engine](https://github.com/cosinekitty/astronomy) · [ERFA](https://github.com/liberfa/erfa) · [Lahiri 定义和历史校正](https://www.astro.com/swisseph/swisseph.htm)

最初冻结的八字和紫微题包直接读取既有命例库中经摘要验证的结构化盘，使用原库的本地民用钟点，在明确实行夏令时时减去一小时。原库采用 mingli-agent-cli 0.4.0 和 ziwei-cli 0.1.0，八字采用 sect 1。香港与时区标准经线的经度差只参与西洋、印度上升点计算。五组共同获得出生公历年、性别、开赛年、原题及选项和已审核的赛前事实。具体出生月日、时分、地区、来源链接和评分键均保存在模型题包之外。

## 星历许可和独立核验

构建器使用 MIT 许可的 Astronomy Engine 2.1.19、BSD 许可的 PyERFA 2.0.1.5 和 tzdata 2025.2。在这条计算路径上不需要下载或分发星历文件。备选方案中，Skyfield 使用 MIT 许可，计算行星位置通常需另备 JPL 星历核。Astropy 使用 BSD 三条款许可，其内建星历和 JPL 星历可按所需精度选择。[Astronomy Engine 许可与精度](https://github.com/cosinekitty/astronomy) · [PyERFA 许可](https://github.com/liberfa/pyerfa/blob/main/LICENSE.rst) · [Skyfield](https://rhodesmill.org/skyfield/) · [Astropy 许可](https://docs.astropy.org/en/stable/license.html) · [Astropy 星历](https://docs.astropy.org/en/stable/coordinates/solarsystem.html)

六个命例的 12 张占星盘另用本机 pyswisseph 2.10.3.2 的 Moshier 模式独立复算。使用相同 UTC、纬度、经度、整宫制、Lahiri 模式和平均交点，逐项核对所有输出星体、上升点、十二宫及印度月宿和宿足。所有离散结果一致。角度最大差 0.00429°，上升点最大差 0.000038°。这一对照检验的是排盘数值。Swiss Ephemeris 的 AGPL 和商业许可另行适用，公开仓库只提供自编构建器、合成对照数值和协议。实际赛题正文、原图、答案、软件包和星历均未随该模块分发。[Swiss Ephemeris 许可](https://www.astro.com/swisseph/swisseph.htm) · [Python 接口](https://pypi.org/project/pyswisseph/)

## 本地复现与评分

默认使用[公开重建协议 v2](../data/protocols/natal-migration-public-v2.json)。它沿用[第一版的选题与天文规则](../data/protocols/natal-migration.json)，按给定盘面登记八字、紫微的实际引擎。香港六例与 30 道题的位置和顺序固定。模型只接收指定轨道的一例卷面，主办方单独保存时间审核记录和评分键。

从仓库根目录运行以下命令。UPSTREAM 是指定 BaziQA 版本的本地副本，ROOT 和 OUTPUT 是仓库之外的新目录。此前已重建本地题库或已安装依赖时可跳过对应步骤。使用 Python 3.11 和 Node.js。

```shell
python -m pip install -e ".[charts]" astronomy-engine==2.1.19 pyerfa==2.0.1.5 tzdata==2025.2 korean-lunar-calendar==0.3.1
npm ci --ignore-scripts --no-audit
python -m mingli_paired.build --source UPSTREAM --output ROOT
python -m mingli_paired.charts --cases ROOT/cases.jsonl --output ROOT/charts --node-dir .
python -m mingli_paired.natal_migration --root ROOT --output OUTPUT
python -m mingli_paired.dangsaju --root ROOT --matched-pack OUTPUT --output KOREAN_OUTPUT
python -m mingli_paired.maya_calendar prepare-hkg --root OUTPUT --out MAYA_OUTPUT
python -m unittest discover -s tests -p test_natal_migration.py
```

默认开源排盘使用 lunar-python 1.4.8 与 iztro 2.6.5。持有原参考引擎的主办方可在排盘步骤加 `--engine mingli-cli`，也可将已建的参考盘目录以 `--chart-root` 传给 `natal_migration`。构建器检查命例和题目来源、无盘卷面、题序、六例八字与紫微的实际内容摘要。更改索引中的引擎名不能把开源盘登记为历史参考盘。

## 历史题包与新建题包

原登记和原交接件保持原字节，标识列在 v2 协议的 `frozen_step_reference`。旧私有文字曾把紫微称为 Iztro。逐一比对六份实际卷面，均与 mingli-agent-cli 0.4.0 调用 ziwei-cli 0.1.0 所产盘面完全相同。六份八字卷面与两套实现均相同。解释旧包的作答时，按实际投送的参考盘登记。新开源重建不继承旧包成绩。

| 构建或材料 | SHA-256 |
| --- | --- |
| 首次冻结的私有协议 | `ea5f81f2b2f35b2a16af0965e1907e332b8766ec5a03f37284be5dd69dff35f2` |
| 首次冻结的五轨交接件 | `0f3bd06c2af2a5dae664f1ce7519f35d85143a21faf03a5e41dad5b431a76fce` |
| 第一版公开协议 | `7ccf7f7898ad5cb27eb6c9618646c94adf769ddbf65c68179b57b0da55e1a9ca` |
| v2 开源引擎交接件 | `223e1f6eca2d145192ad657fdfb08c1c30b892a48ea92264afc0e0830be33df5` |
| v2 参考引擎交接件 | `5152644c483de2fab06503a0ec7a34b9c55935d6445da71519fc8602656fc10b` |

v2 公开构建已从上游重建题库重新执行。对比原卷的 30 份五轨文件，开源组合的西洋、印度、八字、无盘共 24 份相同，紫微六份有差异。v2 参考引擎的 30 份均与旧卷逐字节相同，两种重建的评分键均未变化。韩国唐四柱与玛雅历法按各自登记的无盘材料接入 v2 开源包，两组各六份香港答题包均与其历史卷面相同。新交接件记录协议版本、上游提交、实际引擎、共享题面与盘面摘要，程序保持 `natal-migration/1` 的卷面格式供既有读取器使用。

每题与同一官方单选键核对。Q522 依赖上一问，两题按原顺序置于同一答卷。比较以同一题各轨的配对得分为基础，同例五题共享出生资料并可能相互提示，统计时应保留命例分组。各组的独立命例数为六，题数为 30。赛题与官方答案曾公开，来源可供赛后核验。
