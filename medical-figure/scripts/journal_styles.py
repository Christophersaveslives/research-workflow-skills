"""Visual references only. Never use a style name as evidence of submission compliance.

Widths are suggestions for an individual sketch. Explicit manuscript dimensions win.
The original style leaves the caller's existing defaults untouched.
"""
STYLES = {
    "original": dict(name="原版", hint="沿用本图的字号、点形和轴线。"),
    "nature": dict(name="Nature", hint="细轴、小实点，去掉背景网格。", width_mm=89,
                   body_pt=6.5, letter_pt=8, uppercase=False, ink="#191919", axis_pt=0.5, dot_pt=3.5),
    "cell": dict(name="Cell Press", hint="加粗轴标题和轴线，突出实心点。", width_mm=85,
                 body_pt=7, letter_pt=8, uppercase=True, ink="#111111", axis_pt=0.9, dot_pt=4.6, bold=True),
    "jev": dict(name="JEV", hint="空心点配浅色辅助线，便于逐组对照。", width_mm=95,
                body_pt=8, letter_pt=9, uppercase=True, ink="#203442", axis_pt=0.6, dot_pt=4.7,
                hollow=True, grid=True),
    "plos": dict(name="PLOS Biology", hint="较大字号、四边框，保留完整刻度。", width_mm=105,
                 body_pt=8.5, letter_pt=10, uppercase=True, ink="#191919", axis_pt=0.65, dot_pt=4.4,
                 frame=True, omit_title=True),
}


def get_style(key):
    if not isinstance(key, str) or key not in STYLES:
        raise ValueError(f"Unknown journal style {key!r}")
    return STYLES[key]
