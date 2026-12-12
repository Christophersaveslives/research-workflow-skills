# 科研工作流技能

三个可独立使用的 Codex 技能，分别用于医学课题推进与接续、文档修订，以及没有主文档的非科研长期项目交接。可以只安装其中一个。

## 选用与调用

三个技能都需要显式调用。在 Codex 对话中输入技能名（以 `$` 开头），再写下任务。下面每条示例都可以单独发送。

| 技能 | 适用场景 | 调用示例 |
| --- | --- | --- |
| [医学科研助手](medical-research-assistant/SKILL.md) | 设计、推进或交接医学课题，以研究方案作为接续入口 | `$medical-research-assistant 现有样本只够做两组比较。请结合研究方案，评估哪项比较最能回答主要问题。` |
| [修订助手](revision-assistant/SKILL.md) | 精简文档或技能中的防御性表述和重复内容，保留原意、必要限制和执行条件 | `$revision-assistant 请精简方案中的“研究终点”一节，保留分组和指标，先给我看替换稿。` |
| [项目交接](project-handoff/SKILL.md) | 为没有主文档的非科研长期项目保存交接记录或接续工作 | `$project-handoff 这个展览筹备项目只有分散的文件。请保存当前进度和下一步，给我一条新对话开场词。` |

## 换对话时从哪里接手

- **医学课题**直接从工作版研究方案接续，无需另装项目交接技能。关键设计和依据留在正文，操作与数据留在原记录，已有独立文件的成果用链接引用。进展段只保留当前状态、未决事项和下一步，用新状态替换旧状态。
- **其他长期项目**已有持续维护的主文档时，直接从该文档接续。只有分散材料、静态说明或既有交接记录时，使用 `$project-handoff`。

例如，同一课题可以这样交接。请将示例文件名换成实际路径或链接。

1. 结束当前对话前，发送 `$medical-research-assistant 请更新工作版研究方案，保留接下来需要核对的事项，给我一条新对话开场词。`
2. 在新对话中粘贴开场词，例如 `$medical-research-assistant 请读取研究方案.md，核对当前进展后给我看下一步的分析草稿。`

## 安装

在 Codex 对话中发送以下请求。按需保留要安装的目录名：

```text
$skill-installer 请从 https://github.com/Christophersaveslives/research-workflow-skills 安装以下技能目录
medical-research-assistant
revision-assistant
project-handoff
```

也可以下载本仓库，将所需技能的整个目录复制到用户主目录的 `.agents/skills/` 下。例如，安装后的文件路径应为 `~/.agents/skills/project-handoff/SKILL.md`。如果技能尚未出现在列表中，重启 Codex 后再试。[Codex 官方技能文档](https://developers.openai.com/codex/skills/)
