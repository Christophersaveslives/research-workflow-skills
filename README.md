# 科研工作流技能

四个可独立安装的 Codex 技能，分别用于医学课题推进与接续、文档修订、项目交接和医学论文绘图。

## 选用与调用

四个技能都需要你明确调用。在 Codex 对话中输入以 `# 科研工作流技能

四个可独立安装的 Codex 技能，分别用于医学课题推进与接续、文档修订、项目交接和医学论文绘图。

## 选用与调用

 开头的技能名，再写下任务。例如，要使用医学论文绘图技能，请在请求中写明 `$medical-figure`。下面每条示例都可以单独发送。

| 技能 | 适用场景 | 调用示例 |
| --- | --- | --- |
| [医学科研助手](medical-research-assistant/SKILL.md) | 设计、推进或交接医学课题，以研究方案作为接续入口 | `$medical-research-assistant 现有样本只够做两组比较。请结合研究方案，评估哪项比较最能回答主要问题。` |
| [修订助手](revision-assistant/SKILL.md) | 精简文档或技能中的防御性表述和重复内容，保留原意、必要限制和执行条件 | `$revision-assistant 请精简方案中的“研究终点”一节，保留分组和指标，先给我看替换稿。` |
| [项目交接](project-handoff/SKILL.md) | 为没有主文档的非科研长期项目保存交接记录或接续工作 | `$project-handoff 这个展览筹备项目只有分散的文件。请保存当前进度和下一步，给我一条新对话开场词。` |
| [医学论文绘图](medical-figure/SKILL.md) | 为动物实验、细胞实验和组学研究选图、绘图，核对投稿规格 | `$medical-figure 请先核对实验单位，把终点比较和纵向变化放在同一页预览。我逐图选好样式后，再用完整数据出图并提供复现代码。` |

## 医学论文绘图

用 Python 3.10 或更高版本在仓库根目录运行以下任一命令，再用浏览器打开生成的 HTML 文件。第一条生成单张分组图，第二条把终点比较和纵向变化放在同一页。两种示例均使用模拟数据，只需 Python 标准库，无需 FigureForge 或项目脚本。

```sh
python medical-figure/scripts/preview.py preview.html
python medical-figure/scripts/preview.py figures.html --panels groups:终点比较 longitudinal:纵向变化
```

点击页首图名切换指标。每张图独立保留图型、期刊风格和配色。分组图有 4 种图型，纵向图有 3 种，均可选 5 种版式和 16 套配色。需要统一风格时，点击「将期刊和配色应用到全部」，各图的图型和着色方式保持不变。选好后可用「复制全部方案」发回对话，或用「保存全部方案」下载文件，日后重新打开。

预览实测数据时，助手会根据项目表格整理分组、指标和配对关系，再接入[交互预览](medical-figure/references/rendering.md#交互预览)。含实测图的网页留在项目内。显著性着色演示使用单独的模拟数据，正式图只采用已核实的统计结果。

正式绘图需安装[绘图依赖](medical-figure/scripts/requirements.txt)。默认交付 PDF、SVG、PNG 预览和可复现代码。投稿时另行核对目标期刊的要求。

## 换对话时从哪里接手

- **医学课题**直接从工作版研究方案接续，无需另装项目交接技能。关键设计和依据留在正文，操作与数据留在原记录，已有独立文件的成果用链接引用。进展段只保留当前状态、未决事项和下一步，用新状态替换旧状态。
- **其他长期项目**已有持续维护的主文档时，直接从该文档接续。只有分散材料、静态说明或既有交接记录时，使用 `$project-handoff`。

例如，同一课题可以这样交接。请将示例文件名换成实际路径或链接。

1. 结束当前对话前，发送 `$medical-research-assistant 请更新工作版研究方案，保留接下来需要核对的事项，给我一条新对话开场词。`
2. 在新对话中粘贴开场词，例如 `$medical-research-assistant 请读取研究方案.md，核对当前进展后给我看下一步的分析草稿。`

## 安装

在 Codex 对话中发送以下请求，按需保留要安装的目录名。

```text
$skill-installer 请从 https://github.com/Christophersaveslives/research-workflow-skills 安装以下技能目录
medical-research-assistant
revision-assistant
project-handoff
medical-figure
```

也可以下载本仓库，将所需技能的整个目录复制到用户主目录的 `.agents/skills/` 下。例如，安装后的文件路径应为 `~/.agents/skills/project-handoff/SKILL.md`。如果技能尚未出现在列表中，重启 Codex 后再试。[Codex 官方技能文档](https://developers.openai.com/codex/skills/)
