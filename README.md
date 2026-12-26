# Deck Design Lab 2.4.0

[制作指引](references/quaerite-vi.md)收录正式标志、标准色、净空、排版和验收规则。每页默认一种字体、一种文字色，全稿一种主字体，必要时最多加两种辅助字体。项目品牌资产仅限授权使用。

**用 AI 制作和审阅专业 PowerPoint。** 适用于融资路演、科研汇报、董事会和经营复盘，支持中文与英文任务。

A portable Agent Skill for planning, designing and reviewing PowerPoint presentations. Pair it with a slide editor or a presentation-capable agent. The included Python tools check evidence plans, native tables and chart data, then render slides for visual review.

[联合复核](references/joint-review.md) · [使用入口](SKILL.md) · [24 种页型](references/layouts.md) · [20 个案例](references/atlas.md) · [虚构示例](examples/storyline_spec.json)

## 怎样使用

**使用独立安装包**　解压后保留完整的 `deck-design-lab` 目录，将它放入客户端使用的技能目录。也可以让能够读取本地文件的助手直接使用本目录的 `SKILL.md`。

**使用 GitHub 仓库**　克隆公开仓库或下载 ZIP，在仓库根目录执行以下命令。示例适用于扫描 `~/.agents/skills` 的客户端。如有旧版，请先核对版本并保存本地修改。以下命令不会覆盖已有目录。

```sh
git clone https://github.com/capillary-2026/deck-design-lab.git
mkdir -p "$HOME/.agents/skills"
test ! -e "$HOME/.agents/skills/deck-design-lab" && cp -R deck-design-lab "$HOME/.agents/skills/"
```

**试用提示词**

> 使用 deck-design-lab，根据 examples/storyline_spec.json 的模拟数据做三页经营复盘，分别讲背景、交付率变化和待批准的试点。保留可编辑图表与表格，交付 PPTX 和逐页预览。不要把观察到的变化归因于试点。

> Use deck-design-lab to review the attached investor deck. Identify the three slides where the evidence least supports the headline. Suggest more accurate headlines and clearer visuals. Leave the original file unchanged.

## 科学型投资人材料及文字修订

[完整工作方法](references/scientific-investor.md)覆盖原始资料追溯、跨试验比较、投资人审阅、图文融合、正式中文及改稿验收。以下示例完全虚构。第三、四条命令分别使用实际改稿及导出的 PDF。

```sh
python3 scripts/check_story.py examples/scientific_investor.json
python3 scripts/design_round.py plan examples/scientific_investor.json
python3 scripts/check_revision.py user.pptx final.pptx
python3 scripts/check_typography.py final.pdf --r2-warm
```

> 使用 deck-design-lab 制作一份医药平台投资人介绍。采用 R2 暖米色方案，用原始图表解释不同研究怎样相互印证，列出尚待验证的结论。

> 使用 deck-design-lab 将我修改后的 PPT 调整为正式科学中文。保留我对封面和来源的删改，检查正文、图注和备注，核对前后数值并逐页审阅导出稿。

## 品牌统一与按页分工

[统一版艺术指导](references/art-direction.md)将九类评审偏好落实到构图、字体、颜色和验收。新制寻济科研及投资人演示优先选 `"profile": "r2-warm"`，白底品牌统一版仍使用 `"profile": "unified"`。保留模板时使用 `--template`。不选此配置的既有底稿继续沿用原设置。

[分工指南](references/joint-review.md)说明如何让 Kimi 负责首尾与管线、DeepSeek 负责主张与机制、Gemini 负责数据与竞争证据。主持人统一制作和终审。也可让三家独立完成相同内容的匿名评选。角色是建议，工具不联网。

```sh
python3 scripts/design_round.py plan examples/design_round.json
python3 scripts/design_round.py init examples/design_round.json ../design-split
python3 scripts/design_round.py init examples/design_round.json ../design-blind --blind
python3 scripts/design_round.py check examples/design_round.json ../design-split
```

最后一条在未回收任务时应返回 1。填完 decisions.json 后复测。核对记录与核对演示成品分别进行。

## 多人或多模型协作

用户明确要求协作时，主持人可使用[虚构题面](examples/review_round.json)生成角色任务单。不同角色独立作答，主持人负责复核并统一出稿。任务单和验收记录均留在本地。脚本不会调用外部服务，也不会把尚未回收的任务记为完成。

```sh
python3 scripts/review_round.py init examples/review_round.json ../review-R1
python3 scripts/review_round.py check ../review-R1
```

刚生成的四项任务均为待处理，第二条命令会返回 1。主持人依据[联合复核说明](references/joint-review.md)填写 decisions.json，再运行检查。

## 包含什么

| 任务 | 内容 |
|---|---|
| 确定主线 | [制作流程](references/production.md)记录每页要回答的问题、证据和限定条件 |
| 选择版式 | [页型指南](references/layouts.md)覆盖机理图、分阶段管线、研究终点、方案比较和决策页等场景 |
| 统一视觉 | [场景参数](references/brand.tokens.json)提供路演、科研、管理层预读三套可调整的配色及字号设置 |
| 检查可编辑性 | [对象检查](scripts/inspect_deck.py)识别原生图表、表格、内嵌 Excel 和隐藏页 |
| 核对数据 | [底稿核对](scripts/check_story.py)比较标题、指定文字、表格单元格、分类、图表缓存与工作簿数值 |
| 目视复查 | [本地渲染](scripts/render_review.py)生成 PDF、逐页 PNG 和浏览页，配合[复核清单](references/review.md)检查 |

页型是构图与证据选择指南。生成或修改 PPTX 需要配合具备演示文稿编辑能力的助手或工具。脚本可独立用于已有文稿。

## 本地测试

在包含 `SKILL.md` 的目录运行。下列命令只需要 Python 3.9 或更新版本的标准库，不需要 API 密钥。

```sh
python3 scripts/check_story.py examples/storyline_spec.json
python3 scripts/check_story.py examples/review_gate.json
python3 -m unittest discover -s tests -v
```

检查自己的文件时，用实际路径替换下列文件名。若使用上面的三页示例，第 2 页应有原生图表，第 3 页应有原生表格。

```sh
python3 scripts/inspect_deck.py draft.pptx --chart 2 --table 3
python3 scripts/check_story.py plan.json draft.pptx
python3 scripts/render_review.py draft.pptx review-01
```

最后一条需要 LibreOffice 和 Poppler 的 `pdftoppm`。选择新输出目录，打开生成的 `review-01/index.html` 即可浏览。中文排版请核对目标设备字体。Windows 可按环境将 `python3` 替换为 `py -3`。

## 2.2.0 合并说明

保留 2.0.0 的表格、字段校验和客户端配置，合并 2.1 的独立复核、图例名称、数据点索引及逐组比例核对。原来没有声明 series_names 或 rate_gate 的底稿仍可使用。新增本地任务单与验收检查，统一测试命令会同时运行两版原有用例和合并测试。

## 使用范围

- 只处理可信的本地文件。随附脚本不向外部服务上传文稿。使用云端助手或第三方渲染工具时，按自己的资料权限选择输入。
- 逐数核对适用于每页一个分类图、连续数据区域和带来源说明的嵌入工作表。外链、多图、散点、复杂公式和合并单元格需另行检查。
- 脚本通过表示声明的检查项通过。视觉效果、来源可靠性和结论是否超出证据仍需人工判断。
- 示例使用虚构数据。案例索引仅链接第三方原文，原文和图像权利属于其各自权利人。
