"""Generate a fully synthetic test project. Every number is simulated, not evidence."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from render import render, write_json


def create_demo(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(812)
    rows = []
    for group, count, center in [("Control", 8, 2.8), ("Low", 7, 3.8), ("High", 8, 4.3)]:
        for i in range(count):
            base = rng.normal(center, 0.82)
            for rep in range(2):
                rows.append([f"{group}_{i:02}", group, rep+1, round(rng.normal(base, 0.12), 3)])
    pd.DataFrame(rows, columns=["样本编号", "组别", "技术重复", "读数"]).to_csv(
        folder / "synthetic_assay.csv", index=False, encoding="utf-8-sig")
    rows = []
    for i in range(8):
        initial = rng.normal(1.5, 0.35)
        slope = rng.normal(0.12, 0.08)
        for day in [0, 3, 7, 14]:
            if day == 7 and i == 4:
                continue
            rows.append([f"M{i:02}", day, round(initial + slope * day + rng.normal(0, .26), 2)])
    pd.DataFrame(rows, columns=["动物编号", "天", "信号"]).to_excel(
        folder / "synthetic_time.xlsx", sheet_name="随访", index=False)
    fc = rng.normal(0, 0.88, size=1200)
    # Synthetic plot coordinates only. No hypothesis tests are performed here.
    heights = np.maximum(0.001, (fc ** 2) * 0.51 + rng.gamma(.85, .46, size=len(fc)))
    pd.DataFrame({"log2FC": fc, "padj": 10 ** (-heights)}).to_csv(
        folder / "synthetic_contrast.csv", index=False)
    z = rng.normal(0, 0.6, size=(8, 10))
    z[:4, :5] -= 1
    z[:4, 5:] += 1
    z[4:, :5] += .65
    z[4:, 5:] -= .65
    z = (z - z.mean(axis=1, keepdims=True)) / z.std(axis=1, keepdims=True)
    names = [f"{a}{i+1}" for a in ("C", "E") for i in range(5)]
    frame = pd.DataFrame(z.round(4), columns=names)
    frame.insert(0, "Feature", [f"Gene {i+1}" for i in range(len(z))])
    frame.to_csv(folder / "synthetic_matrix.csv", index=False)
    plan = dict(stem="synthetic_demo", note="Synthetic examples only. No experimental results.",
                width_mm=183, height_mm=138, columns=2, tiff=True,
                panels=[
        dict(kind="groups", title="Cell response", file="synthetic_assay.csv", unit="样本编号",
             level="组别", value="读数", order=["Control", "Low", "High"], aggregate="mean",
             ylabel="Reporter activity (a.u.)", summary="median",
             note="Two simulated technical readings per unit. Bars mark group medians."),
        dict(kind="paired", title="Longitudinal imaging", file="synthetic_time.xlsx", sheet="随访",
             unit="动物编号", level="天", value="信号", order=["0", "3", "7", "14"],
             positions=[0, 3, 7, 14], labels={str(i):f"Day {i}" for i in [0, 3, 7, 14]},
             missing="available", ylabel="Signal intensity (a.u.)",
             note="Each ID is a simulated animal. One visit missing, no interpolation."),
        dict(kind="volcano", title="Differential expression", file="synthetic_contrast.csv",
             effect="log2FC", adjusted_p="padj", contrast="EV vs control",
             abs_log2_fc=1, q_cutoff=0.05, note="Illustrative thresholds on synthetic values only."),
        dict(kind="heatmap", title="Expression profiles", file="synthetic_matrix.csv",
             feature="Feature", samples=names, center=0, colorbar="Row z-score",
             note="Simulated pre-standardized matrix; sample columns C1–C5 and E1–E5.")
    ])
    write_json(folder / "plan.json", plan)
    return folder / "plan.json"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="a new directory")
    a = parser.parse_args()
    report = render(create_demo(a.folder), a.folder / "output")
    print("Synthetic demo only:", a.folder / "output")
    problems = report["rendering_warnings"] + [s for f in report["files"] for s in f["issues"]]
    if problems:
        raise SystemExit("\n".join(problems))
