---
name: deck-design-lab
description: Design, redesign or review professional PowerPoint decks in Chinese or English. Use for investor pitches, scientific talks, board briefings and operating reviews that need a clear story, readable visuals or editable charts with verifiable data. Use for art direction, consistent branding, anonymous slide comparisons and requested multi-model collaboration. 适用于融资 BP、科研演示、医药平台投资人材料、董事会和经营汇报，支持将口语化 PPT 修订为正式科学中文、交叉核对多项研究及保留用户改稿。
metadata:
  version: "2.4.0"
---

# Deck Design Lab

Match the user's language, audience, deliverable, and disclosure limits. Use the available slide editor or presentation generator to create the requested file. The bundled Python tools validate plans and inspect or render existing decks. If only a review was requested, give slide-specific findings and leave the file intact.

## 把材料变成一条能讲清的主线

先确定听众需要理解或决定什么，再选择最能支持判断的证据。尊重用户已有的模板和资料范围，保留原稿。按时间、单位和分母回查来源。将研究目标、观察结果、推测和计划分开。缺乏可用结果时，可以说明将如何验证，避免把其他项目的结论移到本项目名下。

- 新稿和大改按[制作流程](references/production.md)规划。复杂项目可复制[虚构示例](examples/storyline_spec.json)到任务目录，用每页的标题、证据、限制和必需文字约束后续制作。只改几处时直接处理，不增加无关环节。
- 按[受众和证据类型](references/pages.md)确定优先级，从[24 种业务页型](references/layouts.md)中选构图。无模板时使用[三个场景的视觉参数](references/brand.tokens.json)作为起点。要看具体先例时，再按问题查[20 个公开案例](references/atlas.md)。
- 长稿先试排最难的图解页、数据页和决策页。审美方向尚未确定时，可以对同一内容试两种构图，保持数字和限定语一致。选用读者能更快找到证据、复述结论的版本。
- 连读标题，检查论证有无跳跃。每页围绕一个判断组织主图和文字，保留对理解结论有影响的限定条件。仅在需要比较时沿用相同的构图与尺度。

## 医药投资人演示与正式科学修订

技术平台新稿或科学审阅先读[制作与修订方法](references/scientific-investor.md)。由原始记录复核每项主张，把设计原理、体外活性、动物暴露和药效、人体观察、跨分子复用分别论证。主文回答投资判断，附录保留原图和复算依据。按需使用[虚构示例](examples/scientific_investor.json)。

只改措辞时从用户最新修订稿开始，比较上版以识别主动删除和改写，保留页面顺序、构图、数据及编辑能力。用明确的研究对象、时间点和指标改写口语问句。同步检查图注、表头和讲者备注。按[版本核对说明](references/scientific-investor.md#改稿验收)运行 `python3 scripts/check_revision.py user.pptx final.pptx`，逐项核实差异。

## 品牌统一与艺术指导

整份文件默认一个主字体家族，必要时最多另用两个辅助家族。每页默认一种字体、一种文字颜色，涵盖标题、正文、页脚、图表和表格。统一同级字号、字重、行距、段距、页边距及图文对齐。先靠字重、字号和留白区分主次。必要例外记录到页码和对象。品牌标志保持原色，图形填色独立于文字颜色。

寻济生物项目先读[品牌与排版指引](references/quaerite-vi.md)，按官方原稿选择标志。无指定模板的新制寻济科研及投资人材料优先设置 `"profile": "r2-warm"`。明确要求品牌统一版及其他常规材料选 `"profile": "unified"`，参考[获选构图与品牌统一](references/art-direction.md)。用户最新要求、指定模板和修改范围优先。其他机构只沿用通用排版原则，勿套用寻济标志或专属色板。

## 多模型联合复核

用户要求分工时，Kimi 主导首尾、品牌和管线，DeepSeek 主导主张、进展和机制，Gemini 主导研究数据、试验与竞争对照。主持人负责叙事、证据、统一制作和验收。要求盲评时改为三家独立设计同一套内容，不预分优势页面。用[本地设计任务单](scripts/design_round.py)按[虚构九页底稿](examples/design_round.json)的格式准备材料。

协作前先读[分工、反例与验收](references/joint-review.md)。按任务选择角色，先独立提交，再由主持人复核、返修和合并。可以使用本地分工工具，见[轮次示例](examples/review_round.json)。仅分发经授权的必要内容。用已收到的反馈和可复现的证据判断，未完成的审阅需明确标出。普通制稿不自动发起外部协作。

图例需要与原工作表匹配时设置 series_names。仅在同一时点每组均须达到同一个比例门槛时设置 rate_gate，示例见[比例与结论检查](examples/review_gate.json)。不要先对百分比取整。达到评审条件、获得批准和确认因果是三个独立判断。

## 保留证据和编辑能力

将标题、正文、图题与数据标签保留为可编辑对象。优先使用原生表格和带内嵌数据的图表。保留原始科研图像的尺度、方向、坐标和误差范围。明确区分示意图、实际观测和统计结果。来源标明到页码、图表、工作表或稳定链接。对外版本检查备注、隐藏页、批注、裁切区、链接和嵌入数据。

## 交付前复查

从本目录执行适用的命令，将下列占位路径换成任务文件的实际路径。只处理可信输入，输出另存到新的工作目录。没有本机工具时，使用演示编辑器提供的检查或导出功能，说明仍未确认的项目。

```sh
python3 scripts/check_story.py plan.json
python3 scripts/check_story.py plan.json final.pptx
python3 scripts/inspect_deck.py final.pptx --json
python3 scripts/render_review.py final.pptx review-01
python3 scripts/check_typography.py review-01/final.pdf --unified
```

R2 暖米色稿将 `--unified` 换成 `--r2-warm`，通用稿去掉该参数。排版检查依赖 Poppler 的 pdftohtml，识别不了的页面须人工复核。对照[交付检查表](references/review.md)核对内容、证据、视觉和可编辑性。先扫完整缩略图，再逐页检查换行、裁切、遮挡和图文关系。复算关键数字并复核图表数据源。改稿后重新导出、复查受影响的页面。交付时区分实际检查和未验证部分。
