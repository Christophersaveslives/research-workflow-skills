"""Reusable independent-group sketches. Synthetic groups only, no file or network access."""
from itertools import combinations
from statistics import fmean, stdev

CHARTS = {
    "dots": ("分组散点", "每个点代表一个独立样本，短横线标记组均值。"),
    "box": ("箱线叠点", "箱体表示中间 50% 的分布，箱内线为中位数，须线延伸到最小值和最大值。右侧为个体点和均值。"),
    "sd": ("均值 ± SD", "左侧为个体点，右侧横线为均值，上下端各距均值一个样本标准差。"),
    "horizontal": ("横向点图", "每行展示一组个体点，短竖线标记组均值。"),
}

# Four coequal accents on white. A designated reference gets a separate neutral.
_PALETTES = {
    "lagoon":   ("湖绿陶橙", "057D80 BF592F 7762A7 3870AC"),
    "harbor":   ("海蓝琥珀", "29699F D2841E 118277 994F78"),
    "plum":     ("莓紫松绿", "924F86 288779 C37B34 496BB0"),
    "mineral":  ("矿石色",   "286579 A4593D 637E42 815D97"),
    "denim":    ("靛蓝玫红", "445AA0 BE4C72 24847F B28423"),
    "cedar":    ("杉绿赭石", "247357 AD562F 4B73B5 915684"),
    "orchid":   ("兰紫杏橙", "7552A4 D37B35 1A8085 B84960"),
    "coral":    ("珊瑚蓝",   "CE584E 347EAB 658340 8861A1"),
    "mist":     ("雾蓝豆沙", "537F9A B66570 628866 A6763E"),
    "iris":     ("鸢尾青绿", "595AA3 188873 C96938 A64F75"),
    "ochre":    ("金棕深蓝", "AB7124 255D93 258373 A0507F"),
    "bay":      ("碧海藕紫", "008694 985D94 BC6742 55783F"),
    "rose":     ("绯红青蓝", "B83F68 207B90 AA7A25 7158A2"),
    "slate":    ("岩蓝锈红", "377FA5 B9563F 587845 905687"),
    "olive":    ("橄榄紫",   "6F802C 755594 197E9B BC5B37"),
    "azure":    ("晴蓝樱粉", "2676B9 D05D86 278570 B68224"),
}
_VALUES = ((44, 49, 54, 68, 74), (10, 15, 30, 35, 41),
           (37, 43, 58, 65, 69), (22, 29, 34, 50, 62))
_ALPHA = 0.05
_LETTERS = "ABCD"


def group_palettes(groups, reference=None):
    """Return keyed color maps for two to four groups, in their display order."""
    if (isinstance(groups, str) or not 2 <= len(groups) <= 4 or
            not all(isinstance(g, str) and g and g == g.strip() for g in groups) or
            len(set(groups)) != len(groups)):
        raise ValueError("请提供 2 至 4 个互不重复的组名，去掉首尾空格。")
    if reference is not None and reference not in groups:
        raise ValueError("参照组必须是所列组名之一。")
    result = {}
    for key, (name, swatches) in _PALETTES.items():
        accents = iter(swatches.split())
        colors = {g: "#4A5661" if g == reference else "#" + next(accents) for g in groups}
        result[key] = name, colors
    return result


def _comparisons(rows, ref):
    """Exact two-sided permutations and Holm adjustment on the fixed toy values."""
    raw = {}
    for i, row in enumerate(rows):
        if i == ref:
            continue
        pooled = row + rows[ref]
        total, gap = sum(pooled), abs(sum(row) - sum(rows[ref]))
        splits = list(combinations(pooled, len(row)))
        raw[i] = sum(abs(2 * sum(s) - total) >= gap for s in splits) / len(splits)
    adjusted, previous = {}, 0.
    for rank, i in enumerate(sorted(raw, key=raw.get)):
        previous = min(1., max(previous, (len(raw) - rank) * raw[i]))
        adjusted[i] = previous
    return adjusted


def group_options(groups=None, reference=None):
    """Keyword arguments for write_preview. Named groups never imply a comparison."""
    if groups is None:
        groups = ("对照", "处理 1", "处理 2", "处理 3")
        if reference is None:
            reference = groups[0]
    palettes = group_palettes(groups, reference)
    roles = {g: f"{letter} · {g}" for letter, g in zip(_LETTERS, groups)}
    ref = list(groups).index(reference) if reference is not None else None
    # Keep the same five values for each role across chart, style and color changes.
    rows = list(_VALUES[:len(groups)])
    demo, adjusted = None, {}
    if ref is not None:
        rows.insert(ref, rows.pop(0))
        adjusted = _comparisons(rows, ref)
        label = "校正 P" if len(adjusted) > 1 else "P"
        method = "双侧精确置换检验" + ("，Holm 校正" if len(adjusted) > 1 else "")
        items = []
        for i in range(len(rows)):
            if i == ref:
                items.append(("reference", f"{_LETTERS[i]} · 参照"))
            else:
                role = "significant" if adjusted[i] <= _ALPHA else "not_significant"
                items.append((role, f"{_LETTERS[i]} vs {_LETTERS[ref]} · {label} = {adjusted[i]:.3f}"))
        slots = dict(reference=ref, significant=1 if ref == 0 else 0, not_significant="#92A3B1")
        caption = f"模拟比较 · {method}。* 表示{label} ≤ {_ALPHA}，ns 表示未达阈值。"
        demo = dict(items=items, slots=slots, caption=caption)
    return dict(charts=CHARTS, roles=roles, palettes=palettes, significance_demo=demo,
                render=lambda kind: _sketch(kind, rows, ref, adjusted))


def _brackets(horizontal, positions, ref, adjusted):
    parts = ['<g data-sim="only" display="none">',
             '<text x="74" y="30" text-anchor="start" font-weight="bold" font-size="18">Simulated comparisons</text>']
    for layer, j in enumerate(sorted(adjusted, key=lambda i: abs(i - ref))):
        hit = adjusted[j] <= _ALPHA
        start, end = positions[ref], positions[j]
        mid = (start + end) / 2
        if horizontal:
            x = 425 + 30 * layer
            path = f"M{x-6} {start}H{x}V{end}H{x-6}"
            tx, ty = x + 13, mid + (10 if hit else 5)
        else:
            y = 114 - 19 * layer
            path = f"M{start} {y+6}V{y}H{end}V{y+6}"
            tx, ty = mid, y + (1 if hit else -4)
        stroke = f'data-series="{j}" data-paint="stroke"' if hit else 'stroke="#64737F"'
        parts.append(f'<path d="{path}" fill="none" {stroke} stroke-width="1.6"/>')
        parts.append(f'<text x="{tx}" y="{ty}" font-size="{23 if hit else 14}" '
                     f'font-weight="bold">{"*" if hit else "ns"}</text>')
    return "".join(parts) + "</g>"


def _sketch(kind, rows, ref, adjusted):
    horizontal = kind == "horizontal"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 534 420" '
           'font-family="Arial,sans-serif" font-size="15" fill="#203442" text-anchor="middle">',
           '<title>Illustrative data only</title>',
           '<text data-sim="hide" x="74" y="30" text-anchor="start" font-weight="bold" font-size="18">Illustrative data</text>']

    def line(x, y, x2, y2, width=1.25, role=""):
        tag = f' data-role="{role}"' if role else ""
        out.append(f'<path{tag} d="M{x:.2f} {y:.2f}L{x2:.2f} {y2:.2f}" stroke="#203442" stroke-width="{width}"/>')

    def point(x, y):
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" data-role="marker" data-series="{j}" stroke="#fff" stroke-width=".8"/>')

    border = "M94 344V60H512V344" if horizontal else "M74 55H512V344"
    grid = "M94 60V344M198.5 60V344M303 60V344M407.5 60V344M512 60V344" if horizontal else (
        "M74 55H512M74 127.25H512M74 199.5H512M74 271.75H512")
    out.append(f'<path d="{grid}" data-role="guide" display="none" stroke="#DFE7EA"/>')
    out.append(f'<path d="{border}" data-role="frame" display="none" fill="none"/>')
    line(94 if horizontal else 74, 344, 512, 344, role="axis")
    if horizontal:
        line(447, 14, 447, 34, 2.2)
        for v in range(0, 101, 25):
            x = 94 + 4.18 * v
            line(x, 344, x, 349, role="tick")
            out.append(f'<text x="{x}" y="368">{v}</text>')
        out.append('<text data-role="axis-label" x="303" y="397">Relative value</text>')
    else:
        line(74, 55, 74, 344, role="axis")
        for v in range(0, 101, 25):
            y = 344 - 2.89 * v
            line(68, y, 74, y, role="tick")
            out.append(f'<text x="62" y="{y+5}" text-anchor="end">{v}</text>')
        out.append('<text data-role="axis-label" transform="translate(19 200) rotate(-90)">Relative value</text>')
        legend = 405 if kind == "sd" else 447
        line(legend-11, 24, legend+11, 24, 2.2)
    if kind == "sd":
        line(405, 14, 405, 34)
        out.append('<text x="469" y="29">Mean ± SD</text>')
    else:
        out.append('<text x="490" y="29">Mean</text>')

    origin, length = (60, 284) if horizontal else (74, 438)
    positions = [round(origin + (j + .5) * length / len(rows), 2) for j in range(len(rows))]
    for j, (vs, center) in enumerate(zip(rows, positions)):
        label = "Group " + _LETTERS[j]
        if horizontal:
            out.append(f'<text x="82" y="{center+5}" text-anchor="end">{label}</text>')
            for v in vs:
                point(94 + 4.18 * v, center)
            mx = 94 + 4.18 * fmean(vs)
            line(mx, center-21, mx, center+21, 2.1, "mean")
            continue
        x = center
        line(x, 344, x, 349, role="tick")
        out.append(f'<text x="{x}" y="373">{label}</text>')
        ys = [round(344 - 2.89 * v, 2) for v in vs]
        mean = fmean(ys)
        if kind == "dots":
            for y, dx in zip(ys, [-12, 9, -3, 16, -17]):
                point(x+dx, y)
            line(x-25, mean, x+25, mean, 2.1, "mean")
        elif kind == "box":
            # With five sorted samples, inclusive quartiles are observations 2 and 4.
            bx = x-15
            for end, q in [(ys[0], ys[1]), (ys[4], ys[3])]:
                line(bx-6, end, bx+6, end)
                line(bx, end, bx, q)
            out.append(f'<rect x="{bx-11}" y="{ys[3]}" width="22" height="{ys[1]-ys[3]:.2f}" '
                       f'data-series="{j}" fill-opacity=".22" stroke="#203442" stroke-width="1.15"/>')
            line(bx-11, ys[2], bx+11, ys[2], 1.7)
            for y in ys:
                point(x+17, y)
            line(x+1, mean, x+33, mean, 2.1, "mean")
        elif kind == "sd":
            bx, sd = x+20, stdev(ys)
            line(bx, mean-sd, bx, mean+sd, 1.4)
            for y in [mean-sd, mean+sd]:
                line(bx-6, y, bx+6, y, 1.4)
            line(bx-12, mean, bx+12, mean, 2.6, "mean")
            for y in ys:
                point(x-11, y)
    if adjusted:
        out.append(_brackets(horizontal, positions, ref, adjusted))
    return "".join(out) + "</svg>"
