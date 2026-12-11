# 来源、权利与比较范围

香港主卷来自香港青年術數家協會「全球算命師大賽」。BaziQA 整理了历年题目，我们据此组成同题试卷，核对赛事人类成绩、保存模型作答，并按原规则和逐题命中两种口径给分。[原始数据目录](../data/raw/README.md)列出了可直接下载的数据、第三方原件位置、项目转录和本次实验记录。完整香港赛事题文与个人命盘按固定上游版本在本地重建。

## 从赛事到本地试卷

| 材料 | 谁完成了什么 | 核对依据 |
| --- | --- | --- |
| 历届赛事 | 香港青年術數家協會主办，各届命题者提供命例和试题。协会公布参考答案及获奖成绩，原页可见命题者署名。 | [首届赛事原页](https://hkjfma.org/?p=109)、[2011 年原页](https://hkjfma.org/?p=124)、[2012 年原页](https://hkjfma.org/?p=131) |
| BaziQA v1 | Jiangxi Chen 和 Qian Liu 的论文使用 2021–2025 年的 200 题，研究基于盘面的选择题作答和结构化推理协议。 | [原论文](https://doi.org/10.48550/arXiv.2602.12889)、[v1.0.0 固定版本](https://github.com/ChenJiangxi/BaziQA/tree/8ea8222f8bd8ef8a6f1a5fb012344935a66e7686)、[200 题实验报告](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/benchmark_report.md) |
| BaziQA v2.3.0 | BaziQA 项目整理历届材料、转写和勘误，提供排盘、计分工具及已发表模型作答。2026 年 12 月 10 日的技术报告使用 2010–2026 年共 117 个命例、555 题，12 个条件各做三轮。 | [逐年来源](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/sources/README.md)、[技术报告](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/results/v2.3.0/technical_report.md) |
| 本项目 | 用赛事年份、命例序号和题号标识同一题，定义比较子集，按指定条件准备输入、记录作答状态、计分并汇总。在人类对照中分别保留答对题数和当届赛事计分。 | [来源版本](../data/sources/upstream.json)、[年度文件 Git 对象清单](../data/indices/source_lock.json) |

题库标签 [v2.3.0](https://github.com/ChenJiangxi/BaziQA/tree/c62ca451ef53e1e2599f515864625e6df532c698) 对应 `c62ca451ef53e1e2599f515864625e6df532c698`。在后来的[报告提交](https://github.com/ChenJiangxi/BaziQA/tree/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174)，17 个年度题目 JSON 的 Git 对象逐一相同。获取技术报告和作者作答时请使用后一个提交。早期论文的 200 题成绩应与 v1 数据对应。

## 四届百题的证据

2011、2012、2015 和 2016 年四届完整试卷合计 20 个命例、100 题。2011、2012 年题目和答案见上表协会原页。2015 年题面采用上游据[转载文字](http://www.feiyuntiegui.com/?id=2488)所作的转写，答案来自[协会论坛存档](https://web.archive.org/web/20191020082554/http://forum.hkjfma.org/discuz/forum.php?mod=viewthread&tid=32957&extra=page%3D1)。2016 年[题面](https://web.archive.org/web/20190923160006/http://www.forum.hkjfma.org/discuz/forum.php?mod=viewthread&tid=33126&extra=page%3D1)和[答案](https://web.archive.org/web/20191022213457/http://www.forum.hkjfma.org/discuz/forum.php?mod=viewthread&tid=33155)均由上游追溯至协会论坛。旧论坛资料按上游归档登记，逐题出处与命题者署名可在固定版本中查看。

四届冠军原始成绩依次为 8/15、8/15、15/35 和 23/35，合计 54/100。2012 年有并列冠军，同一届只计一次。按各届赛制，2015、2016 年都要剔除最高和最低得分的命例，因此四届赛事分合计为 45/80。比赛记录通常只给总分或分盘分数，不能由这些数字恢复冠军逐题选项。参见协会得奖记录的固定存档 [2011](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2011_winners_hkjfma.txt)、[2012](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2012_winners_hkjfma.txt)、[2015](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2015_winners_forum_tid32958.txt)、[2016](https://github.com/ChenJiangxi/BaziQA/blob/c62ca451ef53e1e2599f515864625e6df532c698/sources/pages/2016_winners_hkjfma.txt)。

赛事参考答案是本实验的评分依据。历史试题与答案已公开，模型接触过材料的程度未知。本项目没有对命例当事人的经历作独立调查，也没有前瞻性验证现实事件预测。比较模型时，应列出共同覆盖的试卷、输入盘面、工具权限、模型版本、推理档位、重复次数及失败处理。同一命例的多道题共享背景，统计不确定性应考虑命例内的关联。

## 同领域工作的关系

| 工作 | 比较时要区分的内容 |
| --- | --- |
| [DestinyLinker/MingLi-Bench](https://github.com/DestinyLinker/MingLi-Bench/blob/b7433280fd86d7a7c27debbc47d0303c218f0bfd/README.md) | 整理 2022–2025 年同一赛事 160 题，可选附八字、紫微盘。它有自己的评测实现，与 BaziQA 在题源上重叠。 |
| [chenmisss/mingli-benchmark](https://github.com/chenmisss/mingli-benchmark/blob/baedb3d12db1d2081065efb708ff98e05bc561cb/README.md) 与 [LookFate](https://github.com/look-fate/fate_benchmark/blob/f6022a490b3d1806689463f57c4195252be794cb/README.md) | 两者均明确引用 BaziQA。前者比较提示方法并按命例处理统计，后者提供评测数据。这些研究扩大了对照方式，题源数量不能按仓库数累加。 |
| [BaZi-Based Character Simulation Benchmark](https://doi.org/10.48550/arXiv.2510.23337) 与[作者仓库](https://github.com/MirrorAI-Lab/BaZi-Persona/tree/4bf07be659226d7be4f8270a11cd942e5d4de0a9) | Siyuan Zheng 等研究角色模拟，发布 Celebrity50，另有赛事案例测试。名人问答与本项目赛事主卷是不同任务，本项目不含名人数据。 |
| [Deterministic Bazi Calendar Rules Benchmark](https://github.com/imly-sudo/bazi-llm-benchmark/blob/c200f78ed53c96868cf21550fc84f663940b9f26/README.md) | 用历法规则考查节气边界、真太阳时等排盘计算。结果衡量给定规则的执行准确度，和历史赛事问答分开报告。 |

## 再发布与隐私

[BaziQA 的许可原文及附注](https://github.com/ChenJiangxi/BaziQA/blob/f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174/LICENSE)将整理者的转写、元数据和代码列入 MIT，同时注明试题出自主办方与各位命题者，按题署名供研究。本次查阅的赛事页面没有载明向第三方开放整卷再发布的授权，也未核实各命例当事人同意再次公开其资料。题目在上游可查，不会随本仓库的许可证获得新的授权。

香港赛题用稳定题号公开参考选项、模型选择和可核实的真人成绩。部分上游编号本身含生辰或地名，公开表用题号代替这些编号。完整生辰、能识别当事人的自由叙述和未去除认证信息的请求保存在本地。其他来源独立处理，例如伦敦期刊沿用馆藏方注明的非商业许可。[各批次原件与转录的范围](../data/raw/README.md) · [香港个人资料私隐专员公署关于公开资料的说明](https://www.pcpd.org.hk/english/resources_centre/publications/files/GN_public_domain_e.pdf)

## 报告方法的参考

[Datasheets for Datasets](https://doi.org/10.1145/3458723) 和 [Hugging Face Dataset Cards](https://huggingface.co/docs/hub/datasets-cards)提供了说明数据组成、来源、用途、分发和限制的框架。[HELM](https://doi.org/10.48550/arXiv.2211.09110)要求在共同场景和条件下比较系统。[加拿大人工智能安全研究所等的评测披露说明](https://ised-isde.canada.ca/site/ised/en/canadian-artificial-intelligence-safety-institute/what-information-should-ai-evaluators-share)强调同时报告意图、系统配置、评分口径与不确定性，并可限制敏感细节的披露。这些文献用于说明报告方法，各机构均未参与本项目评审。
