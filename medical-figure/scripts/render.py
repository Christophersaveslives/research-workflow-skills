"""Render a local JSON plan, measure the exports and save the exact recipe beside them."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import re
import shutil
import string
import sys
import warnings
from importlib import metadata
from pathlib import Path

from matplotlib import pyplot as plt

from audit import inspect_file
from figdata import read_table
from journal_styles import get_style
from medplot import canvas, mark_panel, unit_plot, volcano, intervals, heatmap, image_panel

FILES = ("render.py", "figdata.py", "medplot.py", "journal_styles.py", "audit.py", "requirements.txt")
TABLE = {"groups": unit_plot, "paired": unit_plot, "volcano": volcano,
         "forest": intervals, "heatmap": heatmap}
COMMON = "file sha256 kind title sheet header encoding note"
UNIT = "unit level value order aggregate missing summary ylabel labels colors reference"
OPTIONS = {"groups": UNIT, "paired": UNIT + " positions",
           "volcano": "effect adjusted_p abs_log2_fc q_cutoff contrast rasterize colors",
           "heatmap": "feature samples center colorbar",
           "forest": "label estimate lo hi reference xlabel log",
           "image": "scale_um um_per_pixel bar_color"}
TOP = "stem width_mm height_mm columns body_pt letter_pt font journal_style group_colors tiff dpi panels note"


def check_keys(obj, allowed):
    extra = set(obj) - set(allowed.split())
    if extra:
        raise ValueError(f"unknown plan keys: {sorted(extra)}")


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")


def export(fig, out, stem, width, height, tiff=False, dpi=600, expect_text=True):
    """Export at the original canvas size, including the margins. No tight cropping."""
    if type(dpi) is not int or dpi < 1 or type(tiff) is not bool:
        raise ValueError("dpi must be a positive integer and tiff a JSON boolean")
    formats = ["pdf", "svg", "png"] + (["tiff"] if tiff else [])
    summaries = []
    for fmt in formats:
        dest = Path(out) / f"{stem}.{fmt}"
        if dest.exists():
            raise FileExistsError(dest)
        opts = {"pil_kwargs": {"compression": "tiff_lzw"}} if fmt == "tiff" else {}
        if fmt == "pdf":
            opts["metadata"] = {"CreationDate": None, "ModDate": None}
        elif fmt == "svg":
            opts["metadata"] = {"Date": None}
        resolution = 300 if fmt == "png" else dpi
        with plt.rc_context({"savefig.bbox": None}):
            fig.savefig(dest, format=fmt, dpi=resolution, **opts)
        summaries.append(inspect_file(dest, width, height, resolution, expect_text))
    return summaries


def save_recipe(folder, plan):
    folder.mkdir()
    for name in FILES:
        shutil.copyfile(Path(__file__).with_name(name), folder / name)
    write_json(folder / "plan.json", plan)
    packages = [line.split(">")[0] for line in (folder / "requirements.txt").read_text().splitlines()
                if line.strip()]
    (folder / "versions.txt").write_text(
        f"# Python {sys.version.split()[0]}\n" +
        "".join(f"{pkg}=={metadata.version(pkg)}\n" for pkg in packages), encoding="utf-8")


def tick_warnings(fig):
    """Screen for adjacent tick label collisions on the rendered canvas."""
    issues = []
    fig.canvas.draw()
    for i, ax in enumerate(fig.axes, 1):
        if not ax.axison or not ax.get_visible():
            continue
        for name, axis in [("x", ax.xaxis), ("y", ax.yaxis)]:
            lower, upper = sorted(axis.get_view_interval())
            boxes = []
            for text in axis.get_ticklabels(which="both"):
                loc = text.get_position()[0 if name == "x" else 1]
                if not (lower <= loc <= upper and text.get_visible() and text.get_text()):
                    continue
                box = text.get_window_extent()
                if any(box.overlaps(prev) for prev in boxes):
                    issues.append(f"axes {i}: possible {name} tick overlap, check final size")
                    break
                boxes.append(box)
    return issues


def render(plan_path, out):
    plan_path, out = Path(plan_path).resolve(), Path(out).resolve()
    config = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    check_keys(config, TOP)
    ref = get_style(config.get("journal_style", "original"))
    ref = ref if "body_pt" in ref else {}
    if ref:
        config.setdefault("body_pt", ref["body_pt"])
        config.setdefault("letter_pt", ref["letter_pt"])
    recipe = copy.deepcopy(config)
    stem = config["stem"]
    if not re.fullmatch(r"[\w-]+", stem):
        raise ValueError("stem must contain only letters, digits, _ or -")
    if out.exists():
        raise FileExistsError("choose a new output directory to keep earlier figures intact")
    w, h = config["width_mm"], config["height_mm"]
    n = len(config["panels"])
    if not 1 <= n <= 26:
        raise ValueError("use 1–26 panels or define a custom layout")
    if not math.isfinite(config.get("letter_pt", 8)) or config.get("letter_pt", 8) <= 0:
        raise ValueError("invalid letter size")
    reports = []
    code = out / "reproduce"
    with plt.rc_context(), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", UserWarning)
        fig, axes = canvas(w, h, n, config.get("columns", min(n, 2)),
                           config.get("body_pt", 6.5), config.get("font"), ref)
        try:
            for i, (ax, p) in enumerate(zip(axes, config["panels"])):
                kind = p["kind"]
                if kind not in OPTIONS:
                    raise ValueError(f"unsupported panel kind {kind!r}; use custom code for this design")
                check_keys(p, COMMON + " " + OPTIONS[kind])
                if any(k in p and type(p[k]) is not bool for k in ("rasterize", "log")):
                    raise ValueError("rasterize and log must be JSON booleans")
                source = (plan_path.parent / p["file"]).resolve()
                digest = sha256(source)
                if "sha256" in p and p["sha256"] != digest:
                    raise ValueError(f"panel {i+1}: source changed, review data before creating a new version")
                try:
                    relative = os.path.relpath(source, code)
                except ValueError:
                    relative = str(source)
                recipe["panels"][i].update(file=Path(relative).as_posix(), sha256=digest)
                if kind == "image":
                    audit = image_panel(ax, source, p)
                else:
                    df = read_table(source, p.get("sheet"), p.get("header", 1), p.get("encoding", "utf-8-sig"))
                    if TABLE[kind] is unit_plot:
                        audit = unit_plot(ax, df, p, ref, config.get("group_colors"))
                    else:
                        audit = TABLE[kind](ax, df, p)
                    if df.attrs["sheet"] is not None:
                        recipe["panels"][i]["sheet"] = df.attrs["sheet"]
                letters = string.ascii_uppercase if ref.get("uppercase") else string.ascii_lowercase
                ident = letters[i] if n > 1 else ""
                mark_panel(ax, ident, p.get("title", ""), config.get("letter_pt", 8))
                reports.append(dict(panel=ident or stem, kind=kind, **audit))
            geometry = tick_warnings(fig)
            out.mkdir(parents=True)
            needs_text = n > 1 or config["panels"][0]["kind"] != "image" or bool(axes[0].texts)
            files = export(fig, out, stem, w, h, config.get("tiff", False), config.get("dpi", 600),
                           expect_text=needs_text)
            for ax, record in zip(axes, reports):
                if record["kind"] == "image":
                    box = ax.get_position()
                    x, y = record["native_pixels"]
                    record["estimated_native_dpi"] = round(min(x * 25.4 / (w * box.width),
                                                              y * 25.4 / (h * box.height)), 1)
            save_recipe(code, recipe)
        finally:
            plt.close(fig)
    messages = geometry + sorted({str(item.message) for item in caught if issubclass(item.category, UserWarning)})
    result = dict(panels=reports, files=files, rendering_warnings=messages,
                  journal_style=config.get("journal_style", "original"),
                  manual_review=["visual overlap and scientific accuracy", "study design and independent n",
                                 "image provenance and integrity", "current journal instructions"])
    write_json(out / "audit.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("--out", required=True, help="new output directory")
    a = parser.parse_args()
    try:
        report = render(a.plan, a.out)
    except (ValueError, OSError, KeyError, TypeError, ImportError) as exc:
        parser.error(str(exc))
    problems = [f"{f['file']}: {msg}" for f in report["files"] for msg in f["issues"]]
    print(f"{len(report['panels'])} panel(s), {len(report['files'])} exports. See audit.json.")
    print("Re-run with the original inputs: python reproduce/render.py reproduce/plan.json --out rerun")
    if problems or report["rendering_warnings"]:
        print("\n".join(problems + report["rendering_warnings"]), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
