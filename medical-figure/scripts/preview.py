"""Offline style picker. The built-in command uses synthetic data only.

Run "python preview.py preview.html" for a standalone synthetic group picker.
Use --panels groups longitudinal for two independently selectable panels.
For other designs, supply one sketch per chart using the following interface.

write_preview(path, stem="Fig1", title="…", subtitle="…",
    charts={"dots": ("散点图", "图中符号的含义"), ...},
    palettes={"p1": ("配色名称", ["#436573", ...]), ...}, render=sketch)

sketch(chart_key) returns one self-contained schematic SVG (str or bytes).
Mark fills with data-series="0", "1", ... in palette order. For strokes, add
data-paint="stroke". Mark axes, tick marks, axis titles and points with
data-role="axis", "tick", "axis-label" and "marker" respectively. Optional
hidden "guide" or "frame" groups can be shown by a style. Use local SVG only.
For role-based colors, provide roles={group_key: display_label, ...} in sketch
order and use a {group_key: hex} mapping instead of a list in each palette.
Optional panels list contains {key, title, charts: [chart_key, ...], significance: bool}.
For a local measured-data draft, observed(panel_key, chart_key) may supply an
alternative SVG for each panel. Simulations always use the synthetic SVG instead.
Optional significance_demo holds synthetic legend items, palette slots and a caption.
Use data-sim="only" display="none" for comparison annotations and data-sim="hide"
for elements exclusive to the default view. Never supply real statistics here.
"""
import json
from math import isfinite
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from journal_styles import STYLES


def figureforge_palettes(path, series, *, picks=None):
    """Read local swatches without running JS. Optional picks map palette IDs to named accents."""
    if type(series) is not int or series < 1:
        raise ValueError("Provide a positive series count")
    raw = Path(path).read_text(encoding="utf-8-sig")
    palettes = {}
    entries = re.findall(r'^\s*(\w+):\s*\{\s*name:\s*"([^"]+)"(.*?)defaultSequence:\s*\[([^]]*)\]',
                         raw, flags=re.M | re.S)
    for key, name, attributes, seq in entries:
        if picks is None:
            colors = re.findall(r'"(#[a-fA-F0-9]{6})"', seq)[:series]
        elif key in picks:
            swatches = dict(re.findall(r'(\w+):\s*"(#[a-fA-F0-9]{6})"', attributes))
            colors = [swatches[k] for k in picks[key] if k in swatches]
        else:
            continue
        unique = {c.upper() for c in colors}
        if len(colors) == len(unique) == series and "#FFFFFF" not in unique:
            palettes[key] = name, colors
    return palettes


def _template(svg, limit):
    namespace = "http://www.w3.org/2000/svg"
    root = ET.fromstring(svg)
    if root.tag != f"{{{namespace}}}svg" or "viewBox" not in root.attrib:
        raise ValueError("Expected a standalone SVG with viewBox")
    box = [float(n) for n in re.split(r"[\s,]+", root.get("viewBox").strip())]
    if len(box) != 4 or not all(map(isfinite, box)) or min(box[2:]) <= 0:
        raise ValueError("SVG viewBox must contain four numbers with positive width and height")
    ET.register_namespace("", namespace)
    for node in root.iter():
        index = node.attrib.pop("data-series", None)
        if index is None:
            continue
        paint = node.attrib.pop("data-paint", "fill")
        if paint not in ("fill", "stroke") or not 0 <= int(index) < limit:
            raise ValueError("Check the paint attribute and number of colors in each palette")
        node.set(paint, f"__MF_{int(index)}__")
    return ET.tostring(root, encoding="unicode")


def write_preview(path, *, stem, title, subtitle, charts, palettes, render, note="", original_width_mm=89,
                  roles=None, significance_demo=None, panels=None, observed=None):
    if (type(original_width_mm) not in (int, float)
            or not isfinite(original_width_mm) or original_width_mm <= 0):
        raise ValueError("Provide a positive original figure width in mm")
    if not charts or not palettes or any(not re.fullmatch(r"[\w-]+", k)
                                         for k in [stem, *charts, *palettes]):
        raise ValueError("Supply chart types, palettes and simple keys")
    if observed is not None and not panels:
        raise ValueError("Measured previews need named panels")
    if panels is not None:
        keys = set()
        for panel in panels:
            options = panel["charts"]
            if ("observed" in panel or not panel["key"] or panel["key"] in keys or not panel["title"].strip()
                    or not options or len(set(options)) != len(options) or not set(options) <= charts.keys()
                    or (panel.get("significance") and not significance_demo)):
                raise ValueError("Check panel keys, titles, chart options and comparison scope")
            keys.add(panel["key"])
        if not keys or (significance_demo and not any(p.get("significance") for p in panels)):
            raise ValueError("Provide panels compatible with the available comparison modes")
    if roles:
        if any(not isinstance(colors, dict) or set(colors) != set(roles)
               for _, colors in palettes.values()):
            raise ValueError("Each palette needs a color for every group key")
        palettes = {k: (name, [colors[group] for group in roles])
                    for k, (name, colors) in palettes.items()}
    for label, colors in palettes.values():
        if not colors or not all(re.fullmatch(r"#[a-fA-F0-9]{6}", c) for c in colors):
            raise ValueError("Use six-digit hex colors")
    limit = min(len(colors) for _, colors in palettes.values())
    if significance_demo is not None:
        slots, items = significance_demo["slots"], significance_demo["items"]
        if (any(len(colors) != len(items) for _, colors in palettes.values())
                or any(key not in slots for key, _ in items)
                or not significance_demo.get("caption")):
            raise ValueError("Supply one simulated label and color role per series")
        for slot in slots.values():
            if not (type(slot) is int and 0 <= slot < limit or
                    isinstance(slot, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", slot)):
                raise ValueError("Use a valid palette index or hex color for each comparison role")
    config = dict(stem=stem, title=title, subtitle=subtitle, note=note, styles=STYLES,
                  significance_demo=significance_demo,
                  original_width_mm=original_width_mm, roles=list((roles or {}).items()),
                  charts=[[k, *v] for k, v in charts.items()],
                  palettes=[[k, *v] for k, v in palettes.items()],
                  figures=[_template(render(k), limit) for k in charts])
    if panels:
        config["panels"] = [dict(p) for p in panels]
        if observed is not None:
            for p in config["panels"]:
                p["observed"] = {k: _template(observed(p["key"], k), limit) for k in p["charts"]}
    data = json.dumps(config, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    template = Path(__file__).with_name("preview.html").read_text(encoding="utf8")
    with Path(path).open("x", encoding="utf8") as f:
        f.write(template.replace("<!--PREVIEW_DATA-->", data.replace("<", r"\u003c")))


def main():
    from argparse import ArgumentParser
    from sketches import group_options

    parser = ArgumentParser(description="用模拟数据生成分组图和纵向图的离线预览。")
    parser.add_argument("output", type=Path, nargs="?", default=Path("figure-preview.html"), help="新 HTML 文件")
    parser.add_argument("--title", help="页面标题")
    parser.add_argument("--panels", nargs="+", default=["groups"], metavar="TYPE[:TITLE]",
                        help="按顺序指定 groups 或 longitudinal，可重复，可在冒号后加图名")
    parser.add_argument("--groups", nargs="+", help="按显示顺序列出 2 至 4 个组名")
    parser.add_argument("--reference", help="指定共同参照组，启用显著性着色示意")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".html":
        parser.error("请指定 .html 输出路径。")
    stem = re.sub(r"[^\w-]+", "_", args.output.stem).strip("_") or "preview"
    try:
        options = group_options(args.groups, args.reference, args.panels)
        kind, _, title = args.panels[0].partition(":")
        default = "独立分组图" if kind == "groups" else "纵向图"
        title = "多图预览" if options["panels"] else title.strip() or default
        write_preview(args.output, stem=stem, title=args.title or title, subtitle="交互预览",
                      note="仅使用模拟数据。期刊风格仅供版式参考。", **options)
    except FileExistsError:
        parser.error("文件已存在，请换一个输出文件名。")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(args.output)


if __name__ == "__main__":
    main()
