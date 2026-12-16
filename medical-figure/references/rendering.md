# 绘图与复现

## 环境和工作位置

技能文件相对于 `SKILL.md` 解析。优先复用项目脚本，配色和版式按本次选择调整。正式绘图环境未定时，在项目目录使用 Python 3.10+ 和[依赖清单](../scripts/requirements.txt)。本机可从技能目录的上一级选择 `.venv/Scripts/python.exe`，其他机器使用已有兼容环境或在项目内建立虚拟环境。需要新环境时，选择该环境的解释器执行 `python -m pip install -r "<skill>/scripts/requirements.txt"`。保持源文件和原始研究工作簿不变。

以无需上传的本地脚本为默认路径。先检查工作表、表头与分组设计，再根据任务写 `plan.json`。计划由助手生成，用户不用手工配置。脚本只读入用户指定的数据文件，配置文件不执行任意代码。

```text
python "<skill>/scripts/figdata.py" "测量.xlsx" --sheet "终点" --unit "样本" --level "处理" --value "信号"
python "<skill>/scripts/render.py" "plan.json" --out "Figure_2_v01"
```

[figdata.py](../scripts/figdata.py) 可只带文件名做初筛，或同时给三个列名。支持 CSV、TSV、XLSX、XLSM。多表 Excel 指定准确表名，`--header` 从 1 计数。CSV 默认 UTF-8，可指定 `--encoding gb18030`。空白单元格按缺失处理，字符串 NA 仍保留，数值列需查清其含义。Excel 公式读取现有缓存，核对公式是否已算出，数字格式补出的编号前导零不能视为已保留。数据预处理另写可复跑脚本，记录所有筛选、转换、列重命名、去重和批次复合键。

## 交互预览

分组和纵向连续指标可放进同一份离线 HTML。用 Python 3.10+ 即可，无需实验数据、外部色板或项目脚本。由助手执行，选择新的输出文件名。

```text
python "<skill>/scripts/preview.py" "预览.html"
python "<skill>/scripts/preview.py" "组合.html" --panels groups:终点 longitudinal:随访 --groups 对照 低剂量 高剂量 --reference 对照
```

默认预览一张分组图。多图按顺序列出 `--panels`，可重复，冒号后的图名可省略。每个指标用单独的名称，终点与纵向图分开。点击页首图名逐图选型、选期刊和配色，切换保留各图选择。需要统一时，将本图的期刊和配色应用到全部，保留各图的图型和着色方式。分组图可切换散点、箱线叠点、均值 ± SD 和横向点图。纵向图用三个模拟时点演示个体轨迹、均值叠点和均值 ± SD。每种图型只生成一份示意图。

默认用四组模拟点。按显示顺序传入 2 至 4 个组名时，只有指定共同参照才演示显著性，限分组图。纵向图保留组色。用 `--title` 设置页标题。「保存全部方案」或「复制全部方案」保留各图选择。按 `panels` 中的名称和键逐图读取图型、版式、色板和着色方式，核对数据后再出图。

其他配对、纵向或组学设计按实际问题选图，用[预览工具](../scripts/preview.py)的 `write_preview` 传入对应的示意图。可复用[内置色板](../scripts/sketches.py)的 `group_palettes(groups, reference)`，或按需用 `figureforge_palettes` 读取额外色板。

**语义配色。** 先区分研究对象、对照、阈值与背景，再从色板选色。并列比较用同等醒目的颜色，阈值用细虚线，背景弱化。未指定对应关系的色表只表达偏好，用户明确指定的组色或顺序优先。预览用 `roles` 绑定原分组键和显示名，图例外置，分组着色沿用 `color_map`。

**显著性着色。** 适用时用 `significance_demo` 在同一张示意图上切换，标明模拟数据、比较对象与阈值。有多个比较时演示达到和未达阈值的情况。只有共同参照明确时才整组着色，交叉比较在对应括号上标注。方案只保留方式和色板。正式图按已核实的比较、检验、校正和阈值重新映射，不沿用模拟结论。优先展示与研究问题相关的效应及不确定性，保留预设比较，不按显著性筛选结果。

[期刊风格](../scripts/journal_styles.py)控制字号、分图字母、轴线和点形。每种图型只需标明适用的 SVG 元素角色，见预览工具开头。切换风格保持分组、配色映射和统计口径不变。用 `original_width_mm` 传入原版宽度，示例按统一比例显示，实际大小以导出为准。未列的期刊可按需查[投稿要求](submission.md)后单独适配。

页面离线运行，可对当前图固定一版对比。默认用示意数据。需逐项查看实测分布时，可给 `write_preview` 传入 `observed(分图键, 图型键)`，用已核对的观测生成独立 SVG。`observed_sketch` 支持非负分组数据和三个时点的完整配对记录。实测图注明数据范围，显著性演示切回模拟图。含实测图的网页只留在项目内，保存的方案不含测量值。

## 最小绘图计划

下例只演示字段。相对路径从计划文件所在目录解析。数字型分组和时间点在 `order` 中按读入后的文本填写。分组键不应使用病人姓名等直接标识。

```json
{
  "stem": "Figure_2",
  "width_mm": 89,
  "height_mm": 65,
  "columns": 1,
  "panels": [
    {
      "kind": "groups", "file": "测量.xlsx", "sheet": "终点",
      "unit": "样本", "level": "处理", "value": "信号",
      "order": ["对照", "EV"], "labels": {"对照": "Control", "EV": "EV"},
      "ylabel": "Signal intensity (a.u.)", "summary": "median"
    }
  ]
}
```

[render.py](../scripts/render.py) 将 `panels` 按行排序，默认至多两列，多面板按选定风格加字母，单图不加。`journal_style` 沿用选择记录的 `original`（默认）、`nature`、`cell`、`jev` 或 `plos`。可设置 `font`、`body_pt`、`letter_pt`、`tiff`、`dpi` 和内部记录 `note`。原版正文 6.5 pt、面板字母 8 pt，显式设定的字号优先。`tiff: true` 才输出压缩 TIFF，默认 600 dpi。PNG 是 300 dpi 预览。`dpi` 同时控制导出到矢量文件中的需栅格化图层。尺寸为完整画布尺寸，留白包含在内。文件名 `stem` 只用文字、数字、下划线或短横线。每个图件使用一个计划文件和新的输出目录。

表格面板共用 `file`，可加 `sheet`、`header`、`encoding`。所有面板都可加简短 `title` 和私有 `note`，注明本图的选取或分析依据。顶层 `group_colors` 按原分组名给各面板共用，面板内显式 `colors` 优先。

| kind | 必填项 | 选择与限制 |
| --- | --- | --- |
| `groups` | `unit, level, value, order, ylabel` | 独立单位散点。ID 不能跨组重复。`summary` 取 median、mean 或 none，默认中位数。`labels`、`colors` 按原分组名映射。`reference` 可设数值参考线。 |
| `paired` | 同上 | 仅已确认匹配。默认无汇总线。`positions` 用递增数值表示真实间隔。缺访触发检查，核实后设 `missing: "available"` 展示实有点且不跨缺口连线。时间点名称和 n 核对后再提交。 |
| `volcano` | `effect, adjusted_p, contrast, abs_log2_fc, q_cutoff` | 前两项为 log₂FC 和已校正 P 的列名。按绝对效应 ≥ 阈值且校正 P ≤ 阈值着色，必须与分析一致。`colors` 可指定 `higher`、`lower`、`other`、`threshold`。零值或无效值先核实，不能私加常数。`rasterize: true` 只栅格化点层。 |
| `heatmap` | `feature, samples, colorbar` | 特征名列、顺序明确的样本列名数组和色标文字。原样绘制已整理矩阵。`center: 0` 使用对称发散色标，省略则用顺序色标。无自动归一化、聚类或筛选。 |
| `forest` | `label, estimate, lo, hi, reference, xlabel` | 前四项是标签、估计、区间下界和上界列名。直接画真实区间。比值可设 `log: true` 与参考值 1。点在区间外需核对分析输出。 |
| `image` | `file` | 仅放置经确认的单帧 8 位 RGB 或灰度显示导出，保持比例。`um_per_pixel`、`scale_um` 成对填写，`bar_color` 选 white 或 black。须先读[图像核查](images.md)。 |

同一 ID × 条件有多行时默认报错。只有确认它们是可按同一口径汇总的技术读数，才用 `aggregate: "mean"` 或 `"median"`。有空测量值时默认报错，明确 `missing: "available"` 后按每个单元格的有效读数汇总并报告缺失。空键、非数值或无穷值仍需处理。若汇总规则要求每个样本齐备，先按该设计整理。重复标识不等同于配对证据。

## 复跑与定制

- 输出目录的图稿供查看，`audit.json` 和 `reproduce/` 留在本地。切换到输出目录后执行 `python reproduce/render.py reproduce/plan.json --out rerun`。复现参数记录原始来源的相对路径和 SHA-256，输入文件未复制。跨盘可能保留绝对路径。若跨机复跑，保留目录结构或更新私有路径，核对 `versions.txt`、Python 和字体。数据变化时先复核再建新版本。
- 记录从原始表生成绘图表的脚本和参数。自动保存的代码从计划中列明的文件起算，未自动包含上游分析。交付前在实际工作目录复跑，检查图稿、分组计数、面板方向和警告。输出非零时先查问题，不能把残留文件当作已验收版本。
- 组合布局、分组纵向模型、带风险表的生存曲线、富集分析、复杂图像拼版等可写专门脚本。可复用 [medplot.py](../scripts/medplot.py) 的 `style`、`canvas`、`mark_panel`、`unit_plot` 和 [render.py](../scripts/render.py) 的 `export`。将实际使用的本地模块连同项目脚本交付，勿留下仅本机可用的绝对导入路径。用 R 时沿用数据和分析代码，保留 R 脚本与包版本，按需使用 ggplot2、patchwork、svglite、cairo_pdf 或 ragg，另核查实际产物。
- 首次试跑用 `python "<skill>/scripts/example.py" "synthetic_test"`。示例含分组、多个访视、火山图、热图和四种输出。示例阈值与模拟数字不用于真实研究。
- 脚本或环境更新后，用 `python "<skill>/scripts/selftest.py"` 运行[合成数据自测](../scripts/selftest.py)。同一环境内比对四种格式的复跑结果。跨平台、字体和库版本变化可能导致文件内容差异，须再核实数据和版面。
