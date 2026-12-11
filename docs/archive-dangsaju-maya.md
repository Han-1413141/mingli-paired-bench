# 法国档案卷的唐四柱与玛雅历日

[千题卷 v1.1](thousand-archive-v1.1.md) 的 305 道档案题各有一份韩国唐四柱和一份玛雅历日材料。两组都覆盖 305 人，其中 304 人生于法国，1 人生于比利时。题号、次序、题干、原有共同资料和整数作答格式均保持不变。去掉盘面后，两组各 305 行与无盘卷、西洋、印度、八字、紫微五组逐行相同。[覆盖数与各卷 SHA-256](../data/protocols/archive-dangsaju-maya-v1.1.json)

**唐四柱。** 按[原有唐四柱协议及独立算例](../data/protocols/dangsaju.json)排年、月、日、时四星。先核对出生地民用钟时、历史时差和核定世界时。采用夏令时的 88 份 WEST、1 份 CEST 各减一小时，其中 2 人退回前一个日期。巴黎平时、市镇平时及实行标准时的记录均用原钟面。以所得当地标准时的公历日期换算韩国阴历，正月初一更换生年地支，闰月沿用同名月序。午夜换阴历日，23 时进入子时。因此，9 份 23 时段的记录已用子时，仍属当日。程序使用 `korean-lunar-calendar==0.3.1`。这种跨地区用法保留出生地钟日，不将法国、比利时时刻折算至韩国，也不另算真太阳时。[韩国学中央研究院唐四柱条目](https://encykorea.aks.ac.kr/Article/E0013895)

**玛雅历日。** 按[六个文献日期已核对的算法](maya-calendar.md)取出生地登记的民用日期，不扣夏令时；在该日期内给出同一组 1–13 数及双语日名。尤卡坦玛雅语与基切语表示同一天。危地马拉部分社区有日落换日的做法，这里按事先登记的民用日换算，没有把出生地日期当作相关社区的仪式日期。两种新增盘面都是协议迁移，未给人物附加国别、族群信仰或人生断语。

本次只扩展作答时可见的盘面，没有新增人物、题键、真人成绩或模型答卷。计分继续使用同一批原卷裁判文件。档案来源等级、题包使用范围和公开仓库的分发范围沿用[母卷说明](thousand-archive-v1.1.md)。

## 本地重建

在仓库根目录使用 v1.1 的档案卷和千题卷，输出到仓库外的空闲新路径。

```powershell
python -m pip install -e . "korean-lunar-calendar==0.3.1"
python scripts/build_archive_dangsaju_maya.py --archive ../mingli-paired-bench-local/archive-integers-v1.1 --exam ../mingli-paired-bench-local/thousand-exam-v1.1 --out ../mingli-paired-bench-local/archive-dangsaju-maya-v1.1
```

两份受试卷分别保存在 `participant/dangsaju/questions.jsonl` 和 `participant/maya_calendar/questions.jsonl`。程序对照已登记的无盘题面、出生核验文件和千题卷摘要，并读回写出的每一行核验。输出目录的 `summary.json` 保存来源、覆盖数、时制统计和两份题卷的摘要。公开仓库只放重建代码及汇总，不含档案人物盘面、原题、生辰或裁判答案。
