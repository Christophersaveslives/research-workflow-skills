"""Read a single data table and check unit/condition coverage without guessing the design."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def read_table(path, sheet=None, header=1, encoding="utf-8-sig"):
    """Keep strings such as 001 and NA. Only blank cells are missing by default."""
    path = Path(path)
    if not isinstance(header, int) or header < 1:
        raise ValueError("header must be the 1-based header row")
    opts = dict(header=None, skiprows=header - 1, dtype=str, keep_default_na=False)
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        with pd.ExcelFile(path, engine="openpyxl") as book:
            if sheet is None and len(book.sheet_names) == 1:
                sheet = book.sheet_names[0]
            if sheet not in book.sheet_names:
                raise ValueError(f"choose sheet by exact name from {book.sheet_names}")
            table = book.parse(sheet_name=sheet, **opts)
    elif path.suffix.lower() in {".csv", ".tsv"}:
        if sheet is not None:
            raise ValueError("sheet applies only to workbooks")
        sep = "," if path.suffix.lower() == ".csv" else "\t"
        table = pd.read_csv(path, sep=sep, encoding=encoding, skip_blank_lines=False, **opts)
    else:
        raise ValueError("expected .csv, .tsv, .xlsx or .xlsm")
    if len(table) < 2:
        raise ValueError("no data below the specified header")
    names = table.iloc[0].fillna("").astype(str).str.strip().tolist()
    if "" in names or len(set(names)) != len(names):
        raise ValueError("blank or duplicate heading, check the header row")
    df = table.iloc[1:].copy().reset_index(drop=True)
    df.columns = names
    df = df.replace(r"^\s*$", pd.NA, regex=True)
    df.attrs["sheet"] = sheet
    return df


def require_columns(df, names):
    if len(set(names)) != len(names) or not all(names):
        raise ValueError("specify a distinct column for each required role")
    if set(names) - set(df.columns):
        raise ValueError(f"unknown columns: {sorted(set(names) - set(df.columns))}")


def numeric(series):
    return pd.to_numeric(series, errors="coerce").astype(float)


def finite_column(series):
    out = numeric(series)
    if not np.isfinite(out).all():
        raise ValueError(f"{series.name}: missing, nonnumeric or nonfinite value; check the source")
    return out.to_numpy()


def profile(df, unit=None, level=None, value=None):
    info = dict(sheet=df.attrs.get("sheet"), rows=len(df), duplicate_rows=int(df.duplicated().sum()),
                columns={})
    for c in df:
        col = df[c]
        info["columns"][c] = dict(blank=int(col.isna().sum()), distinct=int(col.nunique()),
                                  finite_numeric=int(np.isfinite(numeric(col)).sum()))
    if not any([unit, level, value]):
        return info
    require_columns(df, [unit, level, value])
    vals = numeric(df[value])
    keyed = df.dropna(subset=[unit, level])
    valid = keyed[np.isfinite(vals.loc[keyed.index])]
    cell_sizes = keyed.groupby([unit, level], observed=True).size()
    levels = df[level].dropna().unique()
    units = df[unit].nunique()
    coverage = valid.groupby(unit, observed=True)[level].nunique()
    complete = int((coverage == len(levels)).sum()) if len(levels) else 0
    info.update(unit=unit, level=level, value=value, distinct_ids=int(units),
                blank_key_rows=len(df) - len(keyed), blank_values=int(df[value].isna().sum()),
                invalid_values=int((df[value].notna() & ~np.isfinite(vals)).sum()),
                duplicated_id_level_cells=int((cell_sizes > 1).sum()),
                ids_with_multiple_levels=int((coverage > 1).sum()),
                ids_covering_all_levels=complete, ids_incomplete=int(units - complete), levels=[])
    for label in levels:
        group = df[df[level] == label]
        rows = valid[valid[level] == label]
        info["levels"].append(dict(level=str(label), rows=len(group),
                                   ids=int(group[unit].nunique()), finite_keyed_rows=len(rows),
                                   ids_with_value=int(rows[unit].nunique())))
    return info


def prepare_units(df, *, kind, unit, level, value, order, aggregate=None, missing="error"):
    """Return one value per unit/level. Caller establishes independence and matching."""
    if kind not in ("groups", "paired"):
        raise ValueError("kind must be groups or paired")
    if aggregate not in (None, "mean", "median") or missing not in ("error", "available"):
        raise ValueError("unknown aggregate or missing option")
    report = profile(df, unit, level, value)
    if report["blank_key_rows"] or report["invalid_values"]:
        raise ValueError("resolve missing keys or invalid measurements before plotting")
    keys = df[[unit, level, value]].copy()
    if any(keys[c].astype(str).str.strip().ne(keys[c].astype(str)).any() for c in [unit, level]):
        raise ValueError("leading or trailing whitespace in keys, verify labels before normalization")
    order = list(map(str, order))
    if len(order) < 2 or len(set(order)) != len(order) or set(order) != set(keys[level]):
        raise ValueError("supply every observed level once, in the intended order")
    if kind == "groups" and keys.groupby(unit)[level].nunique().gt(1).any():
        raise ValueError("ID reused across groups; verify global keys, batches or pairing")
    if report["duplicated_id_level_cells"] and aggregate is None:
        raise ValueError("duplicate ID x level; resolve technical repeats or the unit definition")
    if missing == "error" and report["blank_values"]:
        raise ValueError("blank measurements; verify missingness and specify the display rule")
    keys[value] = numeric(keys[value])
    grouped = keys.groupby([unit, level], sort=False, observed=True)[value]
    cells = grouped.agg(aggregate or "first").unstack(level).reindex(columns=order)
    if cells.count().eq(0).any():
        raise ValueError("an entire level has no usable measurements")
    if kind == "paired":
        if missing == "error" and cells.isna().any().any():
            raise ValueError("incomplete pairs; specify the display rule after review")
        if not (cells.notna().iloc[:, 1:].to_numpy() & cells.notna().iloc[:, :-1].to_numpy()).any():
            raise ValueError("no identified units span consecutive levels")
    report.update(aggregation=aggregate, missing_policy=missing, plotted_units=int(cells.notna().any(axis=1).sum()),
                  plotted_n={key: int(cells[key].count()) for key in order})
    if kind == "groups":
        report.pop("ids_covering_all_levels")
        report.pop("ids_incomplete")
    return cells, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--sheet")
    parser.add_argument("--header", type=int, default=1)
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--unit")
    parser.add_argument("--level")
    parser.add_argument("--value")
    args = parser.parse_args()
    try:
        frame = read_table(args.file, args.sheet, args.header, args.encoding)
        result = profile(frame, args.unit, args.level, args.value)
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, ImportError, LookupError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
