# 香港比赛六例的东南亚历法对照

香港青年术数家协会三届比赛的六个命例各有五道经历题。爪哇 Weton、巴厘 Pawukon 和缅甸 Mahabote 各生成六份题卷，共用 30 道题和主办方答案。三组都从同一份无盘卷面生成，只替换 `chart` 字段。精确出生月日、时分、地点、换日计算和评分键单独保管。命例来源与筛选过程见[香港本命盘对照](natal-migration.md)。

| 方法 | 本组提供的盘面 | 出生地换日 | 六例覆盖 |
| --- | --- | --- | --- |
| 爪哇 Weton | 七日星期、五日市集日 Pasaran、两者点数之和 Neptu | 从日落起采用下一个民用日期的日名 | 六例可排，三例移至次日，共五种盘面 |
| 巴厘 Pawukon | Saptawara 七日名、Pancawara 五日名、210 日周期内的 Wuku 周名 | 日出前沿用前一个民用日期的日名 | 六例可排，一例移至前日，共六种盘面 |
| 缅甸 Mahabote | 第一至第七宫的星曜顺序、出生星期的主星及所在宫 | 采用所引七宫教材的民用星期和 4 月 16 日换年规则，周三中午过后采用 Rahu | 六例可排，共五种盘面。六例均未触及周三正午或换年分歧 |

将爪哇和巴厘的日界用于香港命例时，本组按出生地的历史钟点和香港地域四个角点计算日出、日落，采用海平面无遮挡地平线和标准折射。六例中，出生钟点距最近角点日出至少 69.61 分钟，距最近角点日落至少 89.75 分钟。原记录时分按前后 30 秒取值，均可确定使用哪一个日期。只知道出生日期、缺少时分的新命例，应保留换日前后两个可能盘面。Mahabote 的固定换年日限于本次所选教材变体。各组成绩均以同一 30 道原题为分母，重合盘面仍保留为不同人的不同题卷。

## 历例校验

- **Weton。** 日惹王宫记载 1633 年 7 月 8 日为 Jumat Legi，以此确定五日循环的起点。印尼国务秘书处记载 1945 年 8 月 17 日也是 Jumat Legi，气象、气候和地球物理局年历另列 2024 年 1 月 2 日为 Selasa Pon。星期和市集日的点数按公开研究所列规则计算。[日惹王宫历法说明](https://www.kratonjogja.id/en/ragam/21-kalender-jawa-sultan-agungan/) · [国家独立日记载](https://setneg.go.id/baca/index/membuka_catatan_sejarah_detik_detik_proklamasi_17_agustus_1945) · [BMKG 年历](https://content.bmkg.go.id/wp-content/uploads/Almanak-2024_compressed.pdf#page=17) · [日落换日](https://www.kratonjogja.id/hajad-dalem/13-memperingati-lailatul-qadar-dengan-malem-selikuran/) · [Neptu 点数表](https://jurnal.staialhidayahbogor.ac.id/index.php/am/article/download/1597/860/3923)
- **Pawukon。** 登巴萨市政府给出 2024 年 9 月 25 日 Galungan 和 10 月 5 日 Kuningan，印尼宗教部另列 2025 年 5 月 3 日 Kuningan。SENARI 2014 年论文举例，8 月 17 日凌晨 1 时 05 分沿用前一日的 Saniscara、Paing、Menail。四个历例同时核对七日名、五日名和周名。[登巴萨节期公告](https://denpasarkota.go.id/berita/walikota-jaya-negara-dan-wawali-arya-wibawa-ucapkan-selamat-hari-suci-galungan-dan-kuningan) · [印尼宗教部节期公告](https://bimashindu.kemenag.go.id/berita-pusat/makna-mendalam-hari-suci-kuningan-bagi-umat-hindu-dan-jadwal-2025-74LiK) · [SENARI 会议论文](https://repository.bbg.ac.id/bitstream/402/1/SENARI-2014.pdf#page=115)
- **Mahabote。** 两份独立教材分别给出 1997 年 1 月 1 日和 1985 年 2 月 20 日的七宫排法，均可复算出整套宫序。第一例还核对出生主星落第七宫。第二份教材随后另举假定的周四生人，故该项只核对七宫排法。测试钟点 10 时用于选择上午分支。[Sage Asita 教材](https://www.sageasita.com/mahabote-part-one.html) · [Dirah 教材](https://www.dirah.org/mahabote.htm)

这九个历例用于检查排盘。模型答原赛事经历题时，按主办方公布的答案逐题计分。

## 本地复现

先按[公开母包的重建步骤](natal-migration.md)构建香港六例，以下 `OUTPUT` 指该步骤生成的目录，`SOUTHEAST_OUTPUT` 指仓库外一个尚未创建的目录。历例校验可单独运行。

```shell
python -m pip install -e . astronomy-engine==2.1.19
python -m mingli_paired.southeast_calendars validate
python -m mingli_paired.southeast_calendars prepare-hkg --root OUTPUT --out SOUTHEAST_OUTPUT
```

构建器逐例校验无盘题面、题序、出生字段、原始来源和历史时区。输出含 18 份独立卷面、六例换日记录及题包 SHA-256 清单。分别从公开重建母包和历史母包生成时，上述 20 个文件逐字节相同。题包清单 SHA-256 为 `28e9e8c2cc3ad6ee6781280224df0eaccd980488db64977ec9de148f0c90c2d9`。[历例、来源与摘要](../data/protocols/southeast-calendars.json) · [排盘代码](../src/mingli_paired/southeast_calendars.py)
