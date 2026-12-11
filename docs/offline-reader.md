# 离线阅读试卷

在本地生成试卷后，可以把每份卷导出为一个中文 HTML 文件。每个命盘可以独立展开。八字卷显示四柱和大运，紫微卷显示五行局、十二宫、星曜与大限；题干和选项沿用实际作答包的显示顺序。双击文件即可阅读，无需启动服务或联网。

```console
python scripts/render_paper.py --paper ../local/run-bazi --out ../local/八字试卷.html
python scripts/render_paper.py --collection ../local/release --out ../local/试卷阅读
```

单卷模式的输入目录应含 `form.json` 和 `packets/`。合集模式从指定目录下的各套试卷生成独立页面和 `试卷目录.html`。输出文件或合集目录应为新路径，原有内容不覆盖。阅读器使用 Python 标准库，核对卷面摘要、每盘数据摘要和题号顺序，只读取卷面文件及该卷登记的作答包，不需要参考答案或收件记录。

真实赛题及人物信息会随试卷进入 HTML。请将真实 HTML 保存在个人的本地数据目录；公开仓库所附示范题均为虚构。
