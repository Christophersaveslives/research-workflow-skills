"""Inspect exported artwork. This checks files, not scientific validity or journal acceptance."""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image


def pdf_info(path):
    import pdfplumber
    from pypdf import PdfReader
    reader = PdfReader(path)
    if len(reader.pages) != 1:
        raise ValueError("provide a single exported figure page")
    page = reader.pages[0]
    fonts = {}
    seen = set()

    def inspect_resources(ref):
        if ref is None:
            return
        resources = ref.get_object()
        if id(resources) in seen:
            return
        seen.add(id(resources))
        entries = resources["/Font"].get_object() if "/Font" in resources else {}
        for f in entries.values():
            f = f.get_object()
            for child in f.get("/DescendantFonts", [f]):
                font = child.get_object()
                desc = font.get("/FontDescriptor")
                embedded = bool(desc and any(k in desc.get_object() for k in
                                             ("/FontFile", "/FontFile2", "/FontFile3")))
                fonts[str(font.get("/BaseFont", "unknown"))] = {
                    "embedded": embedded, "type": str(font.get("/Subtype"))}
        if "/XObject" in resources:
            for ref in resources["/XObject"].get_object().values():
                obj = ref.get_object()
                if obj.get("/Subtype") == "/Form":
                    inspect_resources(obj.get("/Resources"))
    inspect_resources(page.get("/Resources"))
    with pdfplumber.open(path) as doc:
        box = doc.pages[0]
        chars = [c for c in box.chars if c["text"].strip()]
        # An oblique tick label's bounding height includes the projected advance.
        # Recover the nominal vertical extent for ordinary rotated horizontal text.
        pt = []
        for char in chars:
            a, b = char["matrix"][:2]
            adv = char["adv"]
            pt.append(math.hypot(char["width"] - abs(a * adv), char["height"] - abs(b * adv)))
        out = sum(c["x0"] < -0.5 or c["x1"] > box.width + 0.5 or c["top"] < -0.5 or
                  c["bottom"] > box.height + 0.5 for c in chars)
        return dict(width_mm=round(float(box.width) * 25.4 / 72, 3),
                    height_mm=round(float(box.height) * 25.4 / 72, 3),
                    crop_differs=list(page.cropbox) != list(page.mediabox),
                    text_characters=len(chars), fonts=fonts, chars_outside_page=out,
                    glyph_sizes_pt=sorted({round(x, 2) for x in pt}),
                    raster_objects=len(box.images))


def svg_mm(v):
    m = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(pt|mm|cm|in|px)?", v or "")
    if not m:
        raise ValueError("SVG lacks a usable absolute canvas size")
    return round(float(m[1]) * {"pt": 25.4 / 72, "mm": 1, "cm": 10, "in": 25.4,
                               "px": 25.4 / 96, None: 25.4 / 96}[m[2]], 3)


def inspect_file(path, width=None, height=None, dpi=None, expect_text=True):
    path = Path(path)
    ext = path.suffix.lower()
    issues = []
    reviews = []
    if ext == ".pdf":
        info = pdf_info(path)
        if expect_text and (not info["text_characters"] or not info["fonts"]):
            issues.append("expected live PDF text is missing")
        if any(not f["embedded"] or f["type"] == "/Type3" for f in info["fonts"].values()):
            issues.append("font lacks embedded font file or is Type 3")
        if info["chars_outside_page"]:
            issues.append("text extends beyond PDF page")
        if info["crop_differs"]:
            reviews.append("CropBox and MediaBox differ; verify visible area")
        if info["raster_objects"]:
            reviews.append("verify effective native resolution and vector overlays")
    elif ext == ".svg":
        root = ET.parse(path).getroot()
        info = dict(width_mm=svg_mm(root.get("width")), height_mm=svg_mm(root.get("height")),
                    text_elements=len(root.findall(".//{*}text")))
        if expect_text and not info["text_elements"]:
            issues.append("expected SVG text elements are missing")
        if any(not el.get("{http://www.w3.org/1999/xlink}href", el.get("href", "")).startswith("data:")
               for el in root.findall(".//{*}image")):
            reviews.append("SVG may link to external image assets")
    elif ext in (".png", ".tif", ".tiff", ".jpg", ".jpeg"):
        with Image.open(path) as im:
            resolution = im.info.get("dpi", (0, 0))
            dx, dy = map(float, resolution)
            info = dict(pixels=list(im.size), color_mode=im.mode, dpi=[round(dx, 3), round(dy, 3)],
                        width_mm=round(im.width * 25.4 / dx, 3) if dx > 0 else None,
                        height_mm=round(im.height * 25.4 / dy, 3) if dy > 0 else None)
            if dpi and min(dx, dy) < dpi - 0.1:
                issues.append("resolution metadata below requested dpi or absent")
            if width and height:
                info["effective_dpi_at_target"] = round(min(im.width * 25.4 / width,
                                                             im.height * 25.4 / height), 2)
            if not dx or not dy:
                reviews.append("physical size unknown without resolution metadata")
            im.verify()
    else:
        raise ValueError("supported: PDF, SVG, PNG, JPEG, TIFF")
    for key, expected in [("width_mm", width), ("height_mm", height)]:
        if expected is not None:
            actual = info[key]
            tol = 0.05 if ext in (".pdf", ".svg") else 0.15
            if actual is None or not math.isclose(actual, expected, abs_tol=tol):
                issues.append(f"{key} expected {expected}, found {actual}")
    return dict(file=path.name, bytes=path.stat().st_size, **info, issues=issues, review=reviews)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--width-mm", type=float)
    parser.add_argument("--height-mm", type=float)
    parser.add_argument("--min-dpi", type=int)
    parser.add_argument("--no-text", action="store_true", help="for text-free image panels")
    a = parser.parse_args()
    reports = [inspect_file(p, a.width_mm, a.height_mm, a.min_dpi, not a.no_text) for p in a.files]
    print(json.dumps(reports, indent=2, allow_nan=False))
    if any(r["issues"] for r in reports):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
