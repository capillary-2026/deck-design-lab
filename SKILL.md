---
name: deck-design-lab
description: Design, redesign or review professional PowerPoint decks in Chinese or English. Use for investor pitches, scientific talks, board briefings and operating reviews that need a clear story, readable visuals or editable charts with verifiable data. 适用于融资 BP、科研演示、董事会和经营汇报的设计与审阅。单纯提取、翻译或局部改字时保持原版。
metadata:
  version: "2.0.0"
---

# Deck Design Lab

Match the user's language, audience, deliverable, and disclosure limits. Use the available slide editor or presentation generator to create the requested file. The bundled Python tools validate plans and inspect or render existing decks. If only a review was requested, give slide-specific findings and leave the file intact.

## 把材料变成一条能讲清的主线

先确定听众需要理解或决定什么，再选择最能支持判断的证据。尊重用户已有的模板和资料范围，保留原稿。按时间、单位和分母回查来源。将研究目标、观察结果、推测和计划分开。缺乏可用结果时，可以说明将如何验证，避免把其他项目的结论移到本项目名下。

- 新稿和大改按[制作流程](references/production.md)规划。复杂项目可复制[虚构示例](examples/storyline_spec.json)到任务目录，用每页的标题、证据、限制和必需文字约束后续制作。只改几处时直接处理，不增加无关环节。
- 按[受众和证据类型](references/pages.md)确定优先级，从[24 种业务页型](references/layouts.md)中选构图。无模板时使用[三个场景的视觉参数](references/brand.tokens.json)作为起点。要看具体先例时，再按问题查[20 个公开案例](references/atlas.md)。
- 长稿先试排最难的图解页、数据页和决策页。审美方向尚未确定时，可以对同一内容试两种构图，保持数字和限定语一致。选用读者能更快找到证据、复述结论的版本。
- 连读标题，检查论证有无跳跃。每页围绕一个判断组织主图和文字，保留对理解结论有影响的限定条件。仅在需要比较时沿用相同的构图与尺度。

## 保留证据和编辑能力

将标题、正文、图题与数据标签保留为可编辑对象。优先使用原生表格和带内嵌数据的图表。保留原始科研图像的尺度、方向、坐标和误差范围。明确区分示意图、实际观测和统计结果。来源标明到页码、图表、工作表或稳定链接。对外版本检查备注、隐藏页、批注、裁切区、链接和嵌入数据。

## 交付前复查

从本目录执行适用的命令，将下列占位路径换成任务文件的实际路径。只处理可信输入，输出另存到新的工作目录。没有本机工具时，使用演示编辑器提供的检查或导出功能，说明仍未确认的项目。

```sh
python3 scripts/check_story.py plan.json
python3 scripts/check_story.py plan.json final.pptx
python3 scripts/inspect_deck.py final.pptx --json
python3 scripts/render_review.py final.pptx review-01
```

对照[交付检查表](references/review.md)核对内容、证据、视觉和可编辑性。先扫完整缩略图，再逐页检查换行、裁切、遮挡和图文关系。复算关键数字并复核图表数据源。改稿后重新导出、复查受影响的页面。交付时区分实际检查和未验证部分。
