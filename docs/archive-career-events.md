# 法兰西学术院选举与法国奥运田径首秀

这两组来源用于法国档案的历史事件核对。法兰西学术院有 88 名院士与出生档匹配，39 人通过历史钟时核查。法国田径有 34 名运动员通过两个成绩来源与出生钟时的核查。档案年龄题已退役。现行正式基准使用出生时辰明确、题面和答案可回到原始出处核对的赛事题。见[中国时辰赛事卷](china-time.md)。

| 事件 | 时间依据 | 身份与实际事件核验 |
| --- | --- | --- |
| 当选法兰西学术院院士 | 40 席历任名册链接中的选举日，精确到日 | 学术院个人传记开头的出生日期和市镇与出生档相符，传记的选举叙述和席位标题与名册日期相符，并有明确死亡记录。按选举日计算周岁。 |
| 首次代表法国实际参加夏季奥运会田径正式比赛 | 法国田径协会 2004 年成绩册按届次、项目列出表现，Olympedia 给出正式项目成绩和田径比赛起止日 | 姓名、出生日期、出生市镇与出生档相符，保留已故者。比对两份资料中最早出赛届次，跳过未出赛、表演项目和 1906 年届间运动会。仅当首届的田径比赛起止日对应同一周岁才登记该年龄。 |

法国田径协会是田径原始成绩汇编的发布者。Olympedia 由奥运史研究者编辑，提供运动员档案、比赛成绩和赛程，早期运动员汇总 CSV 用于寻找这些档案。参赛者个人档案中的未起跑标记 DNS 与实际有名次、退赛或确有出赛的记录逐项区分。[法兰西学术院席位检索](https://www.academie-francaise.fr/les-immortels/les-quarante-aujourdhui) · [法国田径协会历届奥运成绩册](https://www.athle.fr/pdf/JO_historique.pdf) · [Olympedia 编纂者](https://www.olympedia.org/static/about) · [出生档案导出](https://opengauquelin.org/download/)

两组事件各有一份性别证据旁表。院士以出生档明确的性别和学术院传记核对，出生档缺值时同时读取出生叙述和当选标题的法语性别词形。运动员使用 Olympedia 个人资料中的 Sex 字段。院士出生分钟与奥运选手出生分钟均来自原出生档，地方钟、夏令时、国界变动和坐标另按版本协议核实。[历史钟时规则](../data/protocols/french-event-birth-clocks.json)

## 从留存资料重建

公开仓库存放重建代码、来源链接、各批材料的 SHA-256 和人数。人物档案原页、出生时地、核对结果及第三方成绩表文本保存在仓外，其中法国田协 PDF 留存的是带物理页码和行号的文字提取件。逐人资料沿用各来源的使用条款。完整重建需要该次留存的输入快照。单凭现行网页重新抓取，页面样式、统计表和来源摘要都可能已有更新。[来源登记和文件摘要](../data/sources/archive-career-events.json)

Python 3.11 或更高版本需要安装 `requests`、`beautifulsoup4` 和 `lxml`。运行目录为公开仓库根目录；以下三个路径分别指向已有出生证据库、已有赛事来源目录和新的仓外输出目录。

```powershell
python scripts/rebuild_academie_athletics.py --global-deceased ..\mingli-paired-bench-local\migration\global-deceased --sources ..\mingli-paired-bench-local\migration\award-events --out ..\mingli-paired-bench-local\migration\career-events-rebuilt
```

脚本检查出生档导出、筛选索引、田协文字提取件、运动员汇总表、个人原页与席位名册的摘要，然后从原始输入匹配两组人物、计算事件年龄，生成性别旁表并核对四个产物。产物用于核对历史来源与研究统计。[重建入口](../scripts/rebuild_academie_athletics.py)
