# 为什么没有采用 Celebrity50 名人卷

**50 人里有 44 人的出生时间写成中午 12 点，涉及 428 道题。** 这 44 人中包括马云、鲁迅和屠呦呦。公开文件把全部 50 人的 `approximate` 都标为 `false`，却没有给出逐人的出生登记、访谈出处或档案号。按分钟排盘前，需要先有可以核对的时间记录。

本次核对的 [BaziQA 文件](https://github.com/ChenJiangxi/BaziQA/blob/b03b5f2a0e6d243ac5bc8768febef386d05e11ef/data/celebrity50_zh.json)和 [BaZi-Persona 文件](https://github.com/MirrorAI-Lab/BaZi-Persona/blob/4bf07be659226d7be4f8270a11cd942e5d4de0a9/Celebrity50_zh.json)解析成 JSON 后内容相同。两处发布只能算一份资料。[原论文](https://arxiv.org/pdf/2510.23337#page=3)第 3 页介绍了从传记到选择题的编制过程，488 题来自 50 人，研究者使用 Qwen 整理传记和生成问题，再做数据清理与人工核验。

## 出生地在中国的三人

三人合计 28 题，题库都把出生时间写成 12:00。公开资料支持三人的生日和出生地，没有一份能支持正午这个时间。

| 人物 | 题数 | 生日及出生地 | 能核实到什么程度 |
| --- | ---: | --- | --- |
| 马云 | 9 | 1964 年 9 月 10 日，杭州 | [人民网刊载的自述](https://edu.people.com.cn/n/2014/0924/c1053-25727808.html)写了日期和地点，没有写时辰。 |
| 鲁迅 | 9 | 1881 年 9 月 25 日，绍兴 | [中国作家网的生平简表](https://www.chinawriter.com.cn/n1/2021/0904/c440984-32217462.html)列出公历、农历和出生地，没有写时辰。 |
| 屠呦呦 | 10 | 1930 年 12 月 30 日，宁波 | [《光明日报》寻访报道](https://news.sciencenet.cn/htmlnews/2015/12/334953.shtm)和[《屠呦呦传》节选](https://culture.people.com.cn/n/2015/1209/c87423-27903433.html)都写到黎明出生，与题库的中午冲突。 |

“黎明”只给出了大致时段，不能据此指定某个分钟或直接换成一个地支时辰。这 28 题全部保留在原来源里，未用于正式排盘。

## 其他八人的出生时刻

下表用当地钟表时间比较，列出全部六位没有填中午十二点的人，再举两位填了十二点的人说明差异。加上上表三人，本次对照了 11 人的外部资料。其余 39 人只核对了题库字段。

| 人物 | 题库时间 | 找到的记录 |
| --- | ---: | --- |
| 查尔斯三世 | 21:14 | [英国王室](https://www.royal.uk/100-coronation-facts)公布的时间相同。 |
| 哈里王子 | 16:20 | [英国王室](https://www.royal.uk/sussex)公布的时间相同。 |
| 唐纳德·特朗普 | 10:54 | [ABC 对所公开出生文件的报道](https://abcnews.go.com/Politics/donald-trump-embracesbirther/story?id=13240431)记载相同时刻。 |
| 比尔·克林顿 | 08:51 | [NCGR 刊物的资料说明](https://ncgrastrology.org/wp-content/uploads/publications/geocosmic-journal-archive/2013_NCGR_Journal_2013.pdf#page=66)追溯到母亲口述。 |
| 奥普拉·温弗瑞 | 04:30 | [Astro-Databank 的来源说明](https://www.astro.com/adbvip/adbvip_01_29.htm?nho2=101btyp%3Dacl)记有口述和不同说法。 |
| 若望保禄二世 | 17:30 | [故居博物馆](https://domjp2.pl/aktualnosc/103-rocznica-urodzin-jana-pawla-ii)只说明下午五点后出生，不能由此确认具体分钟。 |
| 埃马纽埃尔·马克龙 | 12:00 | [亚眠市出生登记第 5148 号的公开转录](https://gw.geneanet.org/wikifrat?lang=fr&n=macron&p=emmanuel)写的是 10:40，可参看[登记摘录与出处](https://kb.astroway.info/fr/people/emmanuel-macron)。 |
| 摩纳哥亲王阿尔贝二世 | 12:00 | [1958 年《世界报》刊载的亲王公告](https://www.lemonde.fr/archives/article/1958/03/15/l-enfant-se-prenomme-albert-alexandre-louis-pierre_2291612_1819218.html)明确写明 10:47。[另两份资料的记录](https://www.astro.com/adbvip/adbvip_03_14.htm?lang=e&nho2=2&nhor=108)为 10:48 或 10:50，均在上午十点多。 |

后两例即使不做时区转换，按当地钟点排盘，上午十点多在巳时，正午在午时。这样的差别足以改变输入。仅凭生日、出生城市和一个整点，无法判断这个整点是否来自原始登记。

## 题数如何复核

下载任一版本的 JSON 后运行下面的代码。它只查文件中的记录分布。

```python
import json
from pathlib import Path

people = json.loads(Path("celebrity50_zh.json").read_text(encoding="utf-8-sig"))
noon = [p for p in people if (p["profile"]["birth"]["hour"], p["profile"]["birth"]["minute"]) == (12, 0)]
cn = [p for p in people if p["profile"]["birth"]["place"].endswith(", China")]
print(len(people), sum(len(p["questions"]) for p in people))  # 50 488
print(len(cn), sum(len(p["questions"]) for p in cn))          # 3 28
print(len(noon), sum(len(p["questions"]) for p in noon))      # 44 428
print(sum(p["profile"]["birth"]["approximate"] is False for p in people))  # 50
```

即使能确定时辰，模型也可能凭出生资料认出人物，再从记忆中的公开传记还原答案。因此这 488 题没有计入[命理实测卷](china-time.md)。

[返回首页](../README.md)
