# 法国出生档案的唐四柱与玛雅历日复算

旧版 305 人档案的两种历日盘面保留作历史计算记录。法国档案年龄题已退出正式基准。现行正式基准使用出生时辰明确、题面和答案可回到原始出处核对的赛事题。见[中国时辰赛事卷](china-time.md)。

**唐四柱。** 按[原有唐四柱协议及独立算例](../data/protocols/dangsaju.json)排年、月、日、时四星。先核对出生地民用钟时、历史时差和核定世界时。采用夏令时的 88 份 WEST、1 份 CEST 各减一小时，其中 2 人退回前一个日期。巴黎平时、市镇平时及实行标准时的记录均用原钟面。以所得当地标准时的公历日期换算韩国阴历，正月初一更换生年地支，闰月沿用同名月序。午夜换阴历日，23 时进入子时。因此，9 份 23 时段的记录已用子时，仍属当日。程序使用 `korean-lunar-calendar==0.3.1`。这种跨地区用法保留出生地钟日，不将法国、比利时时刻折算至韩国，也不另算真太阳时。[韩国学中央研究院唐四柱条目](https://encykorea.aks.ac.kr/Article/E0013895)

**玛雅历日。** 按[六个文献日期已核对的算法](maya-calendar.md)取出生地登记的民用日期，不扣夏令时；在该日期内给出同一组 1–13 数及双语日名。尤卡坦玛雅语与基切语表示同一天。危地马拉部分社区有日落换日的做法，这里按事先登记的民用日换算，没有把出生地日期当作相关社区的仪式日期。两种新增盘面都是协议迁移，未给人物附加国别、族群信仰或人生断语。

## 本地复算

安装 `korean-lunar-calendar==0.3.1` 后，从仓库根目录读取仓外留存的 v1.1 档案。两个盘种的输出均保存于新目录的 `private/charts/`，每条记录写入原档编号和所算盘面。`summary.json` 保存时制统计、复算所用来源和输出指纹。

```powershell
python scripts/build_archive_dangsaju_maya.py --archive ../mingli-paired-bench-local/archive-integers-v1.1 --out ../mingli-paired-bench-local/archive-calendar-audit
```

[历史材料范围与文件指纹](../data/protocols/archive-dangsaju-maya-v1.1.json)
