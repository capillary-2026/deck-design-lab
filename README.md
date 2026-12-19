# Deck Design Lab

**用 AI 制作和审阅专业 PowerPoint。** 适用于融资路演、科研汇报、董事会和经营复盘，支持中文与英文任务。

A portable Agent Skill for planning, designing and reviewing PowerPoint presentations. Pair it with a slide editor or a presentation-capable agent. The included Python tools check evidence plans, native tables and chart data, then render slides for visual review.

[下载 ZIP](https://github.com/capillary-2026/deck-design-lab/archive/refs/heads/main.zip) · [使用入口](SKILL.md) · [24 种页型](references/layouts.md) · [20 个案例](references/atlas.md) · [虚构示例](examples/storyline_spec.json)

## 怎样使用

**下载使用**　解压 ZIP，将目录改名为 `deck-design-lab`。将整个目录放到支持 `SKILL.md` 的客户端所使用的技能目录，保留所有子目录。使用支持本地文件的助手时，也可直接指定它读取目录中的 `SKILL.md` 和相关参考资料。

**使用 Git**　以下示例适用于扫描 `~/.agents/skills` 的客户端。若已存在同名目录，请先检查版本和本地修改。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/capillary-2026/deck-design-lab.git "$HOME/.agents/skills/deck-design-lab"
```

**试用提示词**

> 使用 deck-design-lab，根据 examples/storyline_spec.json 的模拟数据做三页经营复盘，分别讲背景、交付率变化和待批准的试点。保留可编辑图表与表格，交付 PPTX 和逐页预览。不要把观察到的变化归因于试点。

> Use deck-design-lab to review the attached investor deck. Identify the three slides where the evidence least supports the headline. Suggest more accurate headlines and clearer visuals. Leave the original file unchanged.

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

在包含 `SKILL.md` 的目录运行。下列两个命令只需要 Python 3.9 或更新版本的标准库，不需要 API 密钥。

```sh
python3 scripts/check_story.py examples/storyline_spec.json
python3 -m unittest discover -s tests -v
```

检查自己的文件时，用实际路径替换下列文件名。若使用上面的三页示例，第 2 页应有原生图表，第 3 页应有原生表格。

```sh
python3 scripts/inspect_deck.py draft.pptx --chart 2 --table 3
python3 scripts/check_story.py plan.json draft.pptx
python3 scripts/render_review.py draft.pptx review-01
```

最后一条需要 LibreOffice 和 Poppler 的 `pdftoppm`。选择新输出目录，打开生成的 `review-01/index.html` 即可浏览。中文排版请核对目标设备字体。Windows 可按环境将 `python3` 替换为 `py -3`。

## 使用范围

- 只处理可信的本地文件。随附脚本不向外部服务上传文稿。使用云端助手或第三方渲染工具时，按自己的资料权限选择输入。
- 逐数核对适用于每页一个分类图、连续数据区域和带来源说明的嵌入工作表。外链、多图、散点、复杂公式和合并单元格需另行检查。
- 脚本通过表示声明的检查项通过。视觉效果、来源可靠性和结论是否超出证据仍需人工判断。
- 示例使用虚构数据。案例索引仅链接第三方原文，原文和图像权利属于其各自权利人。
