"""Small medical-figure primitives. All canvas and font sizes refer to final placement."""
from __future__ import annotations

import math
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.font_manager import fontManager
from matplotlib.ticker import MaxNLocator, NullLocator, NullFormatter
from PIL import Image

from figdata import finite_column, prepare_units, require_columns

INK = "#203442"
PALETTE = ["#556E80", "#077D80", "#B7522D", "#67579E", "#2068AA", "#A17816"]


def style(body_pt=6.5, font=None, ref=None):
    installed = {f.name for f in fontManager.ttflist}
    if font and font not in installed:
        raise ValueError(f"font unavailable: {font}")
    families = [f for f in [font, "Arial", "Helvetica", "DejaVu Sans"] if f in installed]
    for family in ("Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC", "SimHei"):
        if family in installed:
            families.append(family)
            break
    mpl.rcParams.update({
        "font.family": list(dict.fromkeys(families)), "font.size": body_pt,
        "axes.labelsize": body_pt, "axes.titlesize": body_pt, "axes.titleweight": "bold",
        "xtick.labelsize": body_pt, "ytick.labelsize": body_pt, "legend.fontsize": body_pt,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "axes.grid": False,
        "axes.unicode_minus": True, "legend.frameon": False,
        "xtick.color": INK, "ytick.color": INK, "text.color": INK,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "xtick.major.width": 0.55, "ytick.major.width": 0.55,
        "lines.linewidth": 0.8, "legend.handlelength": 1.4, "legend.columnspacing": 1.0,
        "savefig.bbox": None, "savefig.facecolor": "white", "figure.facecolor": "white",
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "svg.hashsalt": "medical-figure", "text.usetex": False,
    })
    if ref:
        mpl.rcParams.update({
            "axes.linewidth": ref["axis_pt"], "axes.edgecolor": ref["ink"],
            "axes.labelcolor": ref["ink"], "text.color": ref["ink"],
            "axes.labelweight": "bold" if ref.get("bold") else "normal",
            "xtick.color": ref["ink"], "ytick.color": ref["ink"],
            "xtick.major.width": ref["axis_pt"], "ytick.major.width": ref["axis_pt"],
            "axes.spines.top": bool(ref.get("frame")), "axes.spines.right": bool(ref.get("frame")),
        })


def canvas(width_mm, height_mm, n, columns, body_pt=6.5, font=None, ref=None):
    if not (1 <= columns <= n) or not all(math.isfinite(v) and v > 0 for v in (width_mm, height_mm, body_pt)):
        raise ValueError("positive dimensions and type size, with 1 <= columns <= number of panels, required")
    style(body_pt, font, ref)
    fig, grid = plt.subplots(math.ceil(n / columns), columns, squeeze=False, dpi=150,
                             figsize=(width_mm / 25.4, height_mm / 25.4), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.054, h_pad=0.055, wspace=0.055, hspace=0.09)
    for ax in grid.flat[n:]:
        fig.delaxes(ax)
    return fig, list(grid.flat[:n])


def mark_panel(ax, letter, title="", letter_pt=8):
    if letter:
        ax.text(-0.11, 1.115, letter, transform=ax.transAxes, ha="right", va="baseline",
                fontsize=letter_pt, weight="bold", color="#142632", clip_on=False)
    if title:
        ax.text(0, 1.115, title, va="baseline", transform=ax.transAxes, weight="bold")


def unit_plot(ax, df, p, ref=None, group_colors=None):
    keys = ("kind", "unit", "level", "value", "order", "aggregate", "missing")
    cells, record = prepare_units(df, **{k: p[k] for k in keys if k in p})
    paired = p["kind"] == "paired"
    summary = p.get("summary", "none" if paired else "median")
    if summary not in ("mean", "median", "none"):
        raise ValueError("summary must be mean, median or none")
    levels = cells.columns.tolist()
    if "positions" in p:
        if not paired:
            raise ValueError("numeric positions require an ordered paired axis")
        x = np.array(p["positions"], dtype=float)
        if len(x) != len(levels) or not np.isfinite(x).all() or np.any(np.diff(x) <= 0):
            raise ValueError("provide one increasing numeric position per visit")
    else:
        x = np.arange(len(levels), dtype=float)
    step = min(np.diff(x))
    colors = p.get("colors") or {}
    if not isinstance(colors, dict) or (group_colors is not None and not isinstance(group_colors, dict)):
        raise ValueError("Map each color to a named group")
    colors = {**{k: v for k, v in (group_colors or {}).items() if k in levels}, **colors}
    labels = p.get("labels") or {}
    if (set(colors) | set(labels)) - set(levels):
        raise ValueError("labels and colors must use the original level names")
    if len(levels) > len(PALETTE) and not paired and not colors:
        raise ValueError("supply colors or split this many groups into panels")
    if paired:
        # NaN breaks a line. No interpolation through a skipped visit.
        for row in cells.to_numpy(dtype=float):
            ax.plot(x, row, color="#90A2AF", lw=0.64, alpha=0.77, zorder=1)
    ref = ref or {}
    hollow = ref.get("hollow", False)
    if ref.get("grid"):
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#DFE7EA", linewidth=0.45)
    ticknames = []
    record["summary"] = summary
    record["summary_values"] = {}
    record["colors"] = {}
    record["segments"] = 0
    if paired:
        valid = cells.notna().to_numpy()
        record["segments"] = int((valid[:, 1:] & valid[:, :-1]).sum())
    for i, name in enumerate(levels):
        y = cells[name].dropna().to_numpy(dtype=float)
        color = colors.get(name, PALETTE[1] if paired else PALETTE[i % len(PALETTE)])
        record["colors"][name] = color
        ticknames.append(f"{labels.get(name, name)}\n(n = {len(y)})")
        jit = np.zeros(len(y))
        if not paired and len(y) > 1:
            # Keep the vertical values exact and the horizontal offsets reproducible.
            jit = np.random.default_rng(109 + i).permutation(np.linspace(-0.16, 0.16, len(y)))
        ax.scatter(x[i] + jit * step, y, s=ref["dot_pt"]**2 if ref else 15,
                   facecolors="white" if hollow else color, edgecolors=color if hollow else "white",
                   linewidth=.95 if hollow else (.35 if ref else .4), alpha=1 if ref else .9, zorder=2)
        if summary != "none":
            mid = float(np.median(y) if summary == "median" else np.mean(y))
            record["summary_values"][name] = mid
            ax.hlines(mid, x[i] - 0.235 * step, x[i] + 0.235 * step, color=ref.get("ink", INK),
                      lw=ref.get("axis_pt", .6) + .4, zorder=1.8 if ref else 3)
    ax.set_xticks(x, ticknames)
    ax.set_xlim(x[0] - 0.52 * step, x[-1] + 0.52 * step)
    ax.margins(y=0.13)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_ylabel(p["ylabel"])
    if p.get("reference") is not None:
        ax.axhline(float(p["reference"]), color="#8497A3", ls="--", lw=0.55, zorder=0)
    return record


def volcano(ax, df, p):
    require_columns(df, [p["effect"], p["adjusted_p"]])
    fc, q = (finite_column(df[p[k]]) for k in ("effect", "adjusted_p"))
    delta, alpha = float(p["abs_log2_fc"]), float(p["q_cutoff"])
    if not p.get("contrast") or not math.isfinite(delta) or delta <= 0 or not 0 < alpha < 1:
        raise ValueError("specify the contrast, positive effect cutoff and a valid adjusted-P cutoff")
    if (q <= 0).any() or (q > 1).any():
        raise ValueError("require 0 < adjusted P <= 1; resolve rounded zeros using the analysis output")
    up = (fc >= delta) & (q <= alpha)
    down = (fc <= -delta) & (q <= alpha)
    colors = dict(other="#B7C3CC", lower="#236A99", higher="#B74B28", threshold="#8C9CA6")
    custom = p.get("colors", {})
    if not isinstance(custom, dict) or set(custom) - set(colors):
        raise ValueError("Use other, lower, higher and threshold for volcano colors")
    colors.update(custom)
    groups = [(~(up | down), colors["other"], "Other", "o"), (down, colors["lower"], "Lower", "v"),
              (up, colors["higher"], "Higher", "^")]
    heights = -np.log10(q)
    for xx in (-delta, delta):
        ax.axvline(xx, ls="--", lw=0.5, color=colors["threshold"], zorder=0)
    ax.axhline(-np.log10(alpha), ls="--", lw=0.5, color=colors["threshold"], zorder=0)
    for mask, col, label, shape in groups:
        ax.scatter(fc[mask], heights[mask], color=col, s=6 if shape == "o" else 10,
                   marker=shape, alpha=0.78, linewidths=0, rasterized=bool(p.get("rasterize", False)),
                   label=f"{label} ({mask.sum()})")
    reach = max(float(np.max(np.abs(fc))), delta) * 1.1
    ax.set(xlim=(-reach, reach), ylim=(0, max(heights.max(), -np.log10(alpha)) * 1.08),
           xlabel=f"log₂ fold change ({p['contrast']})", ylabel="−log₁₀(adjusted P)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.265), ncol=3, handletextpad=0.24,
              borderaxespad=0)
    return dict(rows=len(fc), higher=int(up.sum()), lower=int(down.sum()),
                other=int((~(up | down)).sum()), abs_log2_fc=delta, q_cutoff=alpha, colors=colors,
                contrast=p["contrast"], rule="abs(log2FC) >= cutoff and adjusted P <= cutoff")


def ratio_ticks(ax, reference):
    """Use sparse decimal ticks on a log axis, including the null ratio."""
    low, high = ax.get_xlim()
    span = math.log2(high) - math.log2(low)
    if span < 2:
        ticks = MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]).tick_values(low, high)
        ticks = [x for x in ticks if low <= x <= high and x > 0
                 and abs(math.log2(x / reference)) > span / 6]
        ticks.append(reference)
        ticks.sort()
    elif span <= 9:
        step = 1 if span <= 5 else 2
        ticks = [reference * 2.0**i for i in range(-10, 11, step)
                 if low <= reference * 2.0**i <= high]
    else:
        step = max(1, math.ceil(span / (4 * math.log2(10))))
        start = math.ceil(math.log10(low / reference) / step)
        end = math.floor(math.log10(high / reference) / step)
        ticks = [reference * 10.0**(step*i) for i in range(start, end+1)]
    labels = [f"{v:.5g}" for v in ticks]
    if len(set(labels)) < len(labels):
        labels = [str(v) for v in ticks]
    ax.set_xticks(ticks, labels)
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_minor_formatter(NullFormatter())


def intervals(ax, df, p):
    require_columns(df, [p[k] for k in ("label", "estimate", "lo", "hi")])
    est, lo, hi = [finite_column(df[p[k]]) for k in ("estimate", "lo", "hi")]
    names = df[p["label"]]
    if names.isna().any() or np.any(lo > hi):
        raise ValueError("labels are required and each lower bound must be <= the upper bound")
    ref = float(p["reference"])
    if not math.isfinite(ref):
        raise ValueError("reference must be finite")
    if p.get("log", False):
        if min(min(lo), min(est), ref) <= 0:
            raise ValueError("log-axis estimates, bounds and reference must be positive")
        ax.set_xscale("log")
    y = np.arange(len(est))
    ax.axvline(ref, color="#8294A0", ls="--", lw=0.64)
    ax.hlines(y, lo, hi, color=PALETTE[1], lw=1.0)
    ax.scatter(est, y, s=15, marker="s", color=PALETTE[1], edgecolor="white", linewidth=0.35)
    ax.set_yticks(y, names.tolist())
    ax.set_ylim(len(y) - 0.4, -0.6)
    ax.set_xlabel(p["xlabel"])
    if p.get("log", False):
        ratio_ticks(ax, ref)
    return dict(rows=len(y), reference=ref, estimates_outside_interval=int(((est < lo) | (est > hi)).sum()))


def heatmap(ax, df, p):
    cols = p["samples"]
    require_columns(df, [p["feature"], *cols])
    names = df[p["feature"]]
    if not cols or names.isna().any() or names.duplicated().any():
        raise ValueError("require sample columns and nonblank unique row labels")
    z = np.column_stack([finite_column(df[c]) for c in cols])
    if p.get("center") is not None:
        center = float(p["center"])
        span = float(np.max(np.abs(z - center)))
        if not math.isfinite(span) or not span:
            raise ValueError("no finite contrast around requested center")
        options = dict(vmin=center - span, vmax=center + span, cmap="RdBu_r")
    else:
        options = dict(cmap="viridis")
    mesh = ax.pcolormesh(z, shading="flat", **options)
    ax.invert_yaxis()
    ax.set_xticks(np.arange(len(cols)) + 0.5, cols, rotation=45, ha="right")
    ax.set_yticks(np.arange(len(names)) + 0.5, names)
    ax.tick_params(length=0)
    bar = ax.figure.colorbar(mesh, ax=ax, pad=0.03, shrink=0.78, label=p["colorbar"])
    bar.solids.set_rasterized(False)
    return dict(features=len(names), samples=len(cols), minimum=float(z.min()), maximum=float(z.max()),
                center=p.get("center"), transformation="as supplied")


def image_panel(ax, path, p):
    """Place a supplied, display-ready, single-frame image without modifying its source."""
    with Image.open(path) as img:
        if img.mode not in ("RGB", "L") or getattr(img, "n_frames", 1) != 1:
            raise ValueError("use a documented single-frame 8-bit RGB or greyscale display export")
        if img.getexif().get(274, 1) != 1:
            raise ValueError("verify orientation and provide a correctly oriented display export")
        pixels = np.asarray(img)
        w, h = img.size
    ax.imshow(pixels, cmap="gray", vmin=0, vmax=255, interpolation="none", aspect="equal")
    ax.set_axis_off()
    record = dict(native_pixels=[w, h], original_filename_in_private_plan=True)
    if "scale_um" in p or "um_per_pixel" in p:
        scale, size = float(p["scale_um"]), float(p["um_per_pixel"])
        if not (0 < scale < math.inf and 0 < size < math.inf and 0 < scale / size <= w * .55):
            raise ValueError("check the displayed image calibration and scale bar length")
        if p.get("bar_color", "white") not in ("black", "white"):
            raise ValueError("use a white or black scale bar")
        c = p.get("bar_color", "white")
        x1, yy = w * 0.94 - .5, h * 0.915 - .5
        x0 = x1 - scale / size
        ax.plot([x0, x1], [yy, yy], color=c, lw=1.5, solid_capstyle="butt")
        ax.annotate(f"{scale:g} µm", ((x0 + x1) / 2, yy), xytext=(0, 2.3),
                    textcoords="offset points", ha="center", va="bottom", color=c)
        record.update(scale_um=scale, um_per_pixel=size, scale_pixels=scale / size)
    else:
        record["review"] = "verify existing scale or applicability of a scale bar"
    return record
