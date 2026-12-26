# HCIP-Datacom 30 天学习手册

一本面向零基础读者的 HCIP-Datacom 学习手册，以可重排版的 EPUB 3 电子书形式发布。全书约 28.7 万汉字，共 39 篇正文文档。

当前版本：**v1.0.0**

## 下载

- [下载最新版 EPUB](https://github.com/Llesue/learn-hcip/releases/latest/download/hcip-datacom-study-guide.epub)
- 历史版本与更新说明见 [Releases](https://github.com/Llesue/learn-hcip/releases)。

## 内容简介

- **30 天主线**：4 周基础知识 + 冲刺阶段，Day 1–30 逐日推进，Day 29 为综合大实验，Day 30 为总复盘。
- **每周周测**：Day 7 / 14 / 21 / 28 各一套 10 题周测（7 单选 + 3 多选），附知识地图、易错点速查、典型题拆解与逐项解析。
- **加餐**：加餐 A（HCIA 补漏五讲：VRRP、IPSG+DAI、QoS、AAA、iStack/CSS）与加餐 B（补丁课七讲：URPF、端口安全、NTP、GRE、BFD、GR/NSF/NSR、企业网络方案名词）。
- **附录**：术语总表、易混对比、命令速查、高频易错点与复习路线、考前速览。
- **零基础写法**：缩写首次出现给出英文全称与中文译名；协议和机制从「为什么需要它」讲起；每天都配实验、命令解释、易错点对照与自测题。
- **阅读体验**：可重排版，支持浅色 / 深色模式；手机窄屏下表格转为带字段标签的卡片；代码块保留对齐并支持横向滚动；自测题解析提供「返回第 N 题」链接，每章末尾可返回目录。

## 仓库结构

```
src/
  00-front/
    preface.md                前言：如何使用这本手册
    month-map.md              全月地图与 30 天一览
  week-1/                     Day 1–7   基础强化
  week-2/                     Day 8–14  OSPF 与 IS-IS
  week-3/                     Day 15–21 BGP 与路由控制
  week-4/                     Day 22–28 广域与进阶
  sprint/                     Day 29–30 综合大实验、总复盘与下一步
  bonus/                      加餐 A、加餐 B
  appendix/                   附录 A–E
  assets/                     封面与 SVG 插图
build/
  build.py                    从 Markdown 生成 EPUB 3
  validate.py                 结构、链接、隐私与字数校验
  style.css                   EPUB 样式（浅色 / 深色）
  cover.html                  封面设计源文件
scripts/
  build-remote.sh             可选：在远端主机构建并取回产物
requirements.txt              Python 依赖
dist/                         构建产物目录（不入库）
```

## 本地构建

依赖 Python 3.10+ 与 [Python-Markdown](https://python-markdown.github.io/) 3.x：

```bash
python3 -m pip install -r requirements.txt
python3 build/build.py
python3 build/validate.py
```

构建产物位于 `dist/hcip-datacom-study-guide.epub`。

可选：使用官方 [EPUBCheck](https://github.com/w3c/epubcheck) 做进一步校验：

```bash
epubcheck dist/hcip-datacom-study-guide.epub
```

如需在另一台主机上构建，可通过环境变量指定 SSH 主机与 Python 解释器：

```bash
REMOTE=build-host PYTHON=python3 ./scripts/build-remote.sh
```

## 内容约定

- 读者设定为**零基础**：缩写首次出现给出英文全称、中文译名和白话解释，重要机制先讲「为什么需要它」。
- 每个学习日包含：要解决的问题、历史来历、术语逐个讲、核心机制、实验与命令、考点与必背、易错点、自测题与解析。
- 自测题只出选择题（每题 4 个选项），答案与解析放在本章末尾。
- 考点按 **★★★ 必须背 / ★★ 会用 / ★ 了解** 标注。
- 书中拓扑、地址、AS 号与业务场景均为虚构示例：私网使用 RFC 1918 地址段，模拟公网使用 RFC 5737 文档地址段，IPv6 使用 `2001:db8::/32`，AS 号使用私有或示例号，示例公司为「远航贸易」。
- 命令以华为 VRP 为准；不同软件版本可能存在差异，书中会注明「以设备版本为准」或用 `?` 查看当前视图支持的命令。
- 书稿不含任何真实网络地址、内网主机、账号或个人信息。

## 反馈

欢迎通过 Issue 反馈勘误、内容建议或阅读器兼容性问题；提交 PR 前请先运行 `python3 build/build.py && python3 build/validate.py`。
