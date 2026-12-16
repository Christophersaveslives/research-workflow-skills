# 投稿审查

## 先确认适用范围

按目标期刊、稿件类型、初投或修回或录用终稿、主图或补图逐项核对。收到编辑的专门指示或期刊模板时优先查其适用范围。查当前官方作者指南和图稿入口，记录链接、核查日期和具体条款。来源冲突时列出差异并说明采用理由。选择参考风格不指定投稿对象。示例中的点形、网格和边框是设计选择。无法核实或没有期刊名时交付工作稿，并明确未核实的规格。

| 场景 | 核对起点 |
| --- | --- |
| Journal of Extracellular Vesicles | [Wiley 期刊作者指南](https://isevjournals.onlinelibrary.wiley.com/hub/journal/20013078/homepage/author-guidelines)。本次查到图像 300 dpi，单图小于 1 MB 且少于 40 MP，全稿小于 10 MB，并核对审稿 PDF 的清晰度。另查文章类型及附件要求。EV 报告内容另核对 [MISEV2023](https://isevjournals.onlinelibrary.wiley.com/doi/10.1002/jev2.12404)。 |
| Nature 正刊 | 区分[初投](https://www.nature.com/nature/for-authors/initial-submission)与[终稿](https://www.nature.com/nature/for-authors/final-submission)。按[正刊排版指南](https://research-figure-guide.nature.com/figures/building-and-exporting-figure-panels/)，主图终稿常规宽 89 或 183 mm，高不超过 170 mm。依据[字体与图像规范](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/)，正文通常 5–7 pt，分图字母小写、正体、加粗 8 pt。Extended Data 独立核对格式和大小。 |
| 其他 Nature 系列期刊 | 先查具体刊物。[系列刊终稿通用指南](https://www.nature.com/documents/NRJs-guide-to-preparing-final-artwork.pdf)中原创研究与综述的参考宽度为 88 或 180 mm，高度受图注长度影响。50 MB 为尽量控制的目标，实际限制看投稿系统。 |
| Cell Press | 先查[官方图稿入口](https://www.cell.com/information-for-authors/figure-guidelines)及具体刊物。这次未能直接核实官方页，参考[二手整理](https://scifig.org/journal-figure-requirements/cell-press)制作风格示例，不能据此判定合规。 |
| PLOS Biology | 按[图件指南](https://journals.plos.org/plosbiology/s/figures)核对字体（Arial、Times 或 Symbol，8–12 pt）、图内标题限制、TIFF 或 EPS、像素与大小。工作稿格式不代表投稿格式。 |
| 其他医学期刊 | 查该刊 Instructions for Authors、Artwork Guidelines 或编辑来信，分别确认线条图、照片、混合图和补充材料的格式与分辨率。参考 [ICMJE](https://www.icmje.org/recommendations/browse/manuscript-preparation/preparing-for-submission.html) 核查独立图注与符号说明。 |

2026-12-16 核查了 Nature 正刊、JEV 和 PLOS Biology 的图件条款。投稿时重新确认。

## 文件级检查

```text
python "<skill>/scripts/audit.py" "Fig2.pdf" "Fig2.svg" --width-mm 183 --height-mm 138
python "<skill>/scripts/audit.py" "Fig2.tiff" --width-mm 183 --height-mm 138 --min-dpi 600
```

上面的数字是示例。使用期刊及本稿确定的实际参数。主图整页宽度与单个子图的放置宽度分开。成稿字号 = 文件字号 × 放置宽度 / 文件宽度。若将单面板缩放拼版，须再次测量最终 PDF。

- [audit.py](../scripts/audit.py) 可读回单页 PDF、SVG、PNG、TIFF、JPEG。记录画布、文件大小、PDF 可提取文字和字体嵌入、估计字形尺寸及页外字符、SVG 文字元素、位图原生像素与分辨率元数据。只有确实无需文本的面板使用 `--no-text`。多页 PDF 应先定位图页，禁止把整篇论文当成一张图。
- PDF 字形尺寸是估计值。特殊字体、数学上下标、变换或裁剪框不同需要人工确认。程序不会自动判断字体角色、误差线含义、色盲可读性、图像合规、研究有效性或期刊接受情况。检查 `issues`、`review`、`rendering_warnings` 及 `manual_review`。不以进程退出码代替视觉检查。
- 在最终尺寸和放大视图检查实际 PDF 与预览。看组序、字体替代、中文缺字、坐标单位、越界点、图例与数据重叠、分图字母位置、灰度可区分性。检查比例尺与色条。线图优先可编辑矢量。图像面板回查[原图清单](images.md)。分辨率同时看实际放置和原始像素，勿仅改文件标签。
- 单独核查期刊要求的颜色模式、是否接受透明通道、文件命名、单图大小、补充资料、未裁剪原图和源数据。默认 TIFF 可能含 alpha 通道。若期刊明确要求 RGB 或 CMYK，核实转换后文件再交付。图的统计值和数据来源必须可复算，公开附件另做去标识与授权检查。

## 报告问题

简要列出“位置、实测情况、适用依据、影响、修复结果”。会改变数据、比较方向、样本量或真实性的问题优先。其次处理尺寸、字体、低分辨率和标签遮挡。将个人美学偏好与硬性要求分开。未检查的内容标为未核实，缺少原始材料时说明具体需要哪一项。
