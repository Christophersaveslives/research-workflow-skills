# 科研工作流技能

三个可独立使用的 Codex 技能，分别用于医学研究设计、文档修订和跨对话交接。可以只安装其中一个。

## 选用与调用

三个技能都需要显式调用。在 Codex 对话中输入技能名（以 `$` 开头），再写下任务。下面每条示例都可以单独发送。

| 技能 | 适用场景 | 调用示例 |
| --- | --- | --- |
| [医学科研助手](medical-research-assistant/SKILL.md) | 建立或接续医学课题，评估实验设计、执行条件和证据能支持的结论 | `$medical-research-assistant 现有样本只够做两组比较。请结合研究方案，评估哪项比较最能回答主要问题。` |
| [修订助手](revision-assistant/SKILL.md) | 精简文档或技能、重组章节，保留关键参数和原意 | `$revision-assistant 请精简方案中的“研究终点”一节，保留分组和指标，先给我看替换稿。` |
| [项目交接](project-handoff/SKILL.md) | 换对话前保存进展和下一步，或在新对话中从已有记录继续 | `$project-handoff 请保存本轮进展、关键文件位置和下一步，给我一条新对话开场词。` |

## 安装

在 Codex 对话中发送以下请求。按需保留要安装的目录名：

```text
$skill-installer 请从 https://github.com/Christophersaveslives/research-workflow-skills 安装以下三个技能目录：
medical-research-assistant
revision-assistant
project-handoff
```

也可以下载本仓库，将所需技能的整个目录复制到用户主目录的 `.agents/skills/` 下。例如，安装后的文件路径应为 `~/.agents/skills/project-handoff/SKILL.md`。如果技能尚未出现在列表中，重启 Codex 后再试。[Codex 官方技能文档](https://developers.openai.com/codex/skills/)
