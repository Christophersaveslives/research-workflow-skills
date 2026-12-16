"""Run the local synthetic regression suite. No user data or network is required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np
from PIL import Image

from audit import inspect_file
from example import create_demo
from figdata import prepare_units, read_table, profile
from medplot import canvas, intervals, image_panel, volcano
from render import render, tick_warnings, write_json
from preview import figureforge_palettes, write_preview
from journal_styles import STYLES
from sketches import group_options, observed_sketch


class SyntheticChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.addCleanup(plt.close, "all")

    def test_figureforge_palettes(self):
        src = self.root / "palettes.js"
        src.write_text('''const PALETTES = {
          ok: {name: "A", colors: {cool: "#112233", warm: "#445566"}, defaultSequence: ["#112233","#445566","#FFFFFF"]},
          white: {name: "B", defaultSequence: ["#ffffff","#998877"]},
          repeat: {name: "C", defaultSequence: ["#aabbcc","#AABBCC"]},
          short: {name: "D", defaultSequence: ["#112233"]},
        };''', encoding="utf-8")
        self.assertEqual(figureforge_palettes(src, 2), {"ok": ("A", ["#112233", "#445566"])})
        self.assertFalse(figureforge_palettes(src, 3))
        named = figureforge_palettes(src, 2, picks={"ok": ("warm", "cool")})
        self.assertEqual(named["ok"][1], ["#445566", "#112233"])

    def test_standalone_preview(self):
        # Run outside the project, without site packages or a palette file.
        for name in ("preview.py", "preview.html", "journal_styles.py", "sketches.py"):
            (self.root / name).write_bytes(Path(__file__).with_name(name).read_bytes())

        def generate(name, *args):
            subprocess.run([sys.executable, "-E", "-S", "-B", "preview.py", name, *args],
                           cwd=self.root, check=True, capture_output=True)
            page = (self.root / name).read_text(encoding="utf-8")
            return json.loads(page.split('id="input">')[1].split('</script>')[0])

        data = generate("demo.html")
        self.assertEqual([x[0] for x in data["charts"]], ["dots", "box", "sd", "horizontal"])
        self.assertEqual(len(data["figures"]), 4)
        self.assertEqual(len(data["palettes"]), 16)
        self.assertTrue(all(len(set(colors)) == 4 for _, _, colors in data["palettes"]))
        self.assertEqual({key for key, _ in data["significance_demo"]["items"]},
                         {"reference", "significant", "not_significant"})
        self.assertTrue(all(svg.count('data-role="marker"') == 20 for svg in data["figures"]))
        pair = generate("two.html", "--groups", "X", "Y")
        self.assertIsNone(pair["significance_demo"])
        self.assertFalse(any('data-sim="only"' in s for s in pair["figures"]))
        three = generate("three.html", "--groups", "X", "对照", "Y", "--reference", "对照")
        self.assertEqual(three["significance_demo"]["slots"]["reference"], 1)
        self.assertEqual([k for k, _ in three["roles"]], ["X", "对照", "Y"])
        self.assertTrue(all(s.count('data-role="marker"') == 15 for s in three["figures"]))
        self.assertEqual(three["palettes"][0][2][1], data["palettes"][0][2][0])

        mixed = generate("mixed.html", "--panels", "groups:终点一", "groups:终点二", "longitudinal:随访")
        a, b, c = mixed["panels"]
        self.assertEqual(a["charts"], b["charts"])
        self.assertNotEqual(a["key"], b["key"])
        self.assertEqual(c["title"], "随访")
        self.assertEqual([p["significance"] for p in mixed["panels"]], [True, True, False])
        self.assertEqual(len(mixed["figures"]), 7)
        solo = generate("follow.html", "--panels", "longitudinal")
        self.assertIsNone(solo["significance_demo"])
        self.assertEqual(solo["figures"], mixed["figures"][4:])
        self.assertEqual([s.count('data-role="marker"') for s in solo["figures"]], [60, 12, 12])
        self.assertFalse(any('data-sim=' in s for s in solo["figures"]))
        with self.assertRaises(subprocess.CalledProcessError):
            generate("invalid.html", "--panels", "groups", "unknown")
        self.assertFalse((self.root / "invalid.html").exists())

    def test_per_indicator_preview(self):
        options = group_options(["X", "Y"], "X", ["groups:终点一", "groups:终点二", "longitudinal:随访"])
        labels = ["X", "Y"]
        def observed(key, kind):
            data = {"groups_1": [[1, 3], [2, 3, 5]], "groups_2": [[1, 3], [6, 5, 9]],
                    "longitudinal_3": [[[1, 2, 1], [2, 4, 3]], [[2, 3, 2], [1, 4, 3], [3, 6, 5]]]}
            return observed_sketch(kind, data[key], labels=labels, axis="Signal (a.u.)", maximum=10)

        page = self.root / "views.html"
        write_preview(page, stem="views", title="Example", subtitle="", observed=observed, **options)
        html = page.read_text(encoding="utf8")
        config = json.loads(html.split('id="input">')[1].split('</script>')[0])
        a, b, c = [p["observed"] for p in config["panels"]]
        self.assertNotEqual(a["dots"], b["dots"])
        self.assertEqual(a["box"].count('data-role="marker"'), 5)
        self.assertEqual(c["tracks"].count('data-role="marker"'), 15)
        self.assertEqual(c["trend_sd"].count('data-role="marker"'), 6)
        self.assertTrue(all("Observed data" in s and "data-sim" not in s
                            for group in (a, b, c) for s in group.values()))
        self.assertNotIn("observed", options["panels"][0])
        self.assertNotIn("Observed data", "".join(config["figures"]))
        with self.assertRaises(ValueError):
            observed_sketch("dots", [[1, 2], [3, 20]], labels=labels, axis="Y", maximum=10)
        with self.assertRaises(ValueError):
            observed_sketch("tracks", [[[1, 2], [1, 3]]] * 2, labels=labels, axis="Y", maximum=5)

    def test_preview_independent_choices(self):
        page = self.root / "preview.html"

        calls = []

        def panel(kind):
            calls.append(kind)
            return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'
                    f'<text x="5" y="20" data-series="0">{kind}</text>'
                    '<path d="M0 0L7 9" data-series="1" data-paint="stroke"/></svg>')

        options = dict(stem="test", title="A </script> B", subtitle="", original_width_mm=96,
                       charts={"a": ("A", ""), "b": ("B", "")},
                       palettes={"x": ("X", ["#aabbcc", "#112233"]),
                                 "y": ("Y", ["#998877", "#667788"])}, render=panel)
        write_preview(page, **options)
        html = page.read_text(encoding="utf-8")
        raw = html.split('id="input">', 1)[1].split('</script>', 1)[0]
        data = json.loads(raw)
        self.assertEqual(data["title"], options["title"])
        self.assertEqual(calls, ["a", "b"])
        self.assertEqual(len(data["figures"]), 2)
        self.assertEqual(data["styles"], STYLES)
        self.assertIsNone(data["significance_demo"])
        self.assertEqual(data["original_width_mm"], 96)
        self.assertLess(html.index('id="charts"'), html.index('id="journals"'))
        self.assertLess(html.index('id="journals"'), html.index('id="palettes"'))
        self.assertIn("非实验数据", html)
        self.assertNotIn("rows", data)
        for kind, svg in zip(calls, data["figures"], strict=True):
            self.assertIn(f">{kind}</text>", svg)
            self.assertIn('fill="__MF_0__"', svg)
            self.assertIn('stroke="__MF_1__"', svg)
            self.assertNotIn("#aabbcc", svg)
        with self.assertRaises(ValueError):
            write_preview(self.root / "bad.html", **dict(options, palettes={"x": ("X", ["#112233"])}))
        for box in ("0 0 0 40", "0 0 40 -1", "0 0 4", "0 0 inf 4"):
            with self.subTest(box=box), self.assertRaises(ValueError):
                write_preview(self.root / "invalid.html", **dict(
                    options, render=lambda k: panel(k).replace("0 0 40 40", box)))
        with self.assertRaises(FileExistsError):
            write_preview(page, **options)

    def test_significance_preview(self):
        page = self.root / "sim.html"
        demo = dict(items=[("ref", "A"), ("hit", "B vs A")],
                    slots={"ref": "#737373", "hit": 1}, caption="模拟比较")
        options = dict(stem="demo", title="", subtitle="", charts={"a": ("Dots", "")},
                       palettes={"a": ("A", ["#998877", "#112233"])},
                       render=lambda k: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 3"/>')
        write_preview(page, significance_demo=demo, **options)
        data = json.loads(page.read_text(encoding="utf8").split('id="input">')[1].split('</script>')[0])
        self.assertEqual(len(data["figures"]), 1)
        self.assertEqual(data["significance_demo"]["slots"], demo["slots"])
        inconsistent = dict(options["palettes"], b=("B", ["#998877", "#112233", "#445566"]))
        with self.assertRaises(ValueError):
            write_preview(self.root / "inconsistent.html", significance_demo=demo,
                          **dict(options, palettes=inconsistent))
        for invalid in [dict(demo, items=[]), dict(demo, slots={"ref": 0, "hit": 2})]:
            with self.assertRaises(ValueError):
                write_preview(self.root / "bad.html", significance_demo=invalid, **options)

    def test_role_colors(self):
        # Reversing group order must not swap the meaning of the colors.
        self.frame("1,Control,5\n2,EV,1\n3,Control,4\n4,EV,2\n")
        groups = {"EV": "#13717D", "Control": "#80919A"}
        panel = dict(kind="groups", file="测试.csv", unit="编号", level="访视", value="值", ylabel="TG")
        plan = self.root / "roles.json"
        write_json(plan, dict(stem="roles", width_mm=150, height_mm=65, group_colors=groups,
                              panels=[dict(panel, order=order) for order in (list(groups), list(groups)[::-1])]))
        res = render(plan, self.root / "colored")
        for entry in res["panels"]:
            self.assertEqual(entry["colors"], groups)
        target = self.root / "pick.html"
        write_preview(target, stem="test", title="", subtitle="", roles={"Control": "Ref", "EV": "EV"},
                      palettes={"p": ("A", groups)}, charts={"a": ("dots", "")},
                      render=lambda k: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 3 3"/>')
        data = json.loads(target.read_text(encoding="utf8").split('id="input">')[1].split('</script>')[0])
        self.assertEqual(data["palettes"][0][2], [groups["Control"], groups["EV"]])

    def frame(self, body):
        src = self.root / "测试.csv"
        src.write_text("编号,访视,值\n" + body, encoding="utf-8-sig")
        return read_table(src)

    def pairs(self, data, **kw):
        return prepare_units(data, kind="paired", unit="编号", level="访视", value="值",
                             order=["前", "后"], **kw)

    def test_technical_replicates(self):
        data = self.frame("001,前,1\n001,前,3\n001,后,5\nNA,前,4\nNA,后,6\n")
        self.assertEqual(data.iloc[0, 0], "001")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.pairs(data)
        cells, report = self.pairs(data, aggregate="mean")
        self.assertEqual(cells.loc["001", "前"], 2)
        self.assertEqual(report["ids_covering_all_levels"], 2)
        self.assertEqual(report["rows"], 5)

    def test_incomplete(self):
        data = self.frame("a,前,0\na,后,0\nb,后,1\n")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.pairs(data)
        cells, report = self.pairs(data, missing="available")
        self.assertTrue(np.isnan(cells.loc["b", "前"]))
        self.assertEqual(report["plotted_n"], {"前": 1, "后": 2})

    def test_keys_and_invalid_numeric(self):
        for value in ("ND", "inf", "-inf"):
            data = self.frame(f"a,前,{value}\na,后,1\n")
            self.assertEqual(profile(data, "编号", "访视", "值")["invalid_values"], 1)
            with self.assertRaises(ValueError):
                self.pairs(data, missing="available")
        data = self.frame("a,前,1\na,后,2\n")
        with self.assertRaisesRegex(ValueError, "ID reused"):
            prepare_units(data, kind="groups", unit="编号", level="访视", value="值", order=["前", "后"])

    def test_interval_endpoints(self):
        data = self.frame("1,2,3\n")
        data["name"] = ["A"]
        _, ax = plt.subplots()
        record = intervals(ax, data, dict(label="name", estimate="值", lo="编号", hi="访视",
                                          reference=1, log=True, xlabel="Ratio"))
        self.assertEqual(record["estimates_outside_interval"], 1)
        np.testing.assert_allclose(ax.collections[0].get_segments()[0][:, 0], [1, 2])

    def test_ratio_ticks(self):
        fig, (_, ax) = canvas(174, 68, 2, 2, body_pt=8)
        data = self.frame("0.35,1.05,0.72\n0.95,1.58,1.35\n1.2,3.7,2.4\n")
        data["name"] = ["Model A", "Model B", "Model C"]
        intervals(ax, data, dict(label="name", estimate="值", lo="编号", hi="访视",
                                 reference=1, log=True, xlabel="Ratio (95% CI)"))
        self.assertEqual(ax.get_xscale(), "log")
        self.assertIn(1, ax.get_xticks())
        self.assertFalse(tick_warnings(fig))
        ax.set_xticks([1, 1.001], ["Long label A", "Long label B"])
        self.assertTrue(tick_warnings(fig))

    def test_volcano_counts_and_zero(self):
        data = self.frame("a,1,0.05\nb,-1,0.05\nc,0,1\n")
        _, ax = plt.subplots()
        p = dict(effect="访视", adjusted_p="值", contrast="B vs A", abs_log2_fc=1, q_cutoff=.05)
        p["colors"] = {"threshold": "#788188", "higher": "#990000"}
        result = volcano(ax, data, p)
        self.assertEqual(result["colors"]["higher"], "#990000")
        self.assertTrue(all(line.get_color() == "#788188" for line in ax.lines))
        self.assertEqual([result[k] for k in ["higher", "lower", "other"]], [1, 1, 1])
        data.loc[0, "值"] = "0"
        with self.assertRaises(ValueError):
            volcano(ax, data, p)

    def test_journal_styles(self):
        src = create_demo(self.root / "data")
        cfg = json.loads(src.read_text(encoding="utf8"))
        cfg.update(width_mm=180, height_mm=90, tiff=False, panels=cfg["panels"][:2])
        for field in ("body_pt", "letter_pt"):
            cfg.pop(field, None)
        for key in ("nature", "cell", "jev", "plos"):
            plan = src.with_name(key + ".json")
            write_json(plan, dict(cfg, journal_style=key))
            out = self.root / key
            res = render(plan, out)
            p = STYLES[key]
            self.assertEqual(res["journal_style"], key)
            self.assertEqual([v["panel"] for v in res["panels"]],
                             list("AB" if p["uppercase"] else "ab"))
            self.assertEqual(res["panels"][0]["plotted_units"], 23)
            self.assertEqual(res["panels"][1]["segments"], 22)
            saved = json.loads((out/"reproduce"/"plan.json").read_text(encoding="utf8"))
            self.assertEqual((saved["body_pt"], saved["letter_pt"]), (p["body_pt"], p["letter_pt"]))
            self.assertEqual(saved["width_mm"], 180)
            self.assertTrue(all(not v["issues"] for v in res["files"]))
        bad = src.with_name("bad.json")
        write_json(bad, dict(cfg, journal_style="unknown"))
        with self.assertRaisesRegex(ValueError, "journal style"):
            render(bad, self.root / "bad")

    def test_mixed_panel(self):
        src = self.root / "calibration.png"
        Image.new("L", (600, 400), color=85).save(src)
        config = {"file": src.name, "kind": "image", "scale_um": 10, "um_per_pixel": .2}
        _, ax = plt.subplots()
        with self.assertRaises(ValueError):
            image_panel(ax, src, {**config, "um_per_pixel": 0})
        plan = self.root / "mixed.json"
        write_json(plan, dict(stem="test", width_mm=60, height_mm=45, panels=[config]))
        result = render(plan, self.root / "plate")
        self.assertEqual(result["panels"][0]["scale_pixels"], 50)
        pdf = result["files"][0]
        self.assertTrue(pdf["raster_objects"] and pdf["text_characters"])
        self.assertFalse(pdf["issues"])

    def test_export_and_replay(self):
        src = create_demo(self.root / "demo")
        out = self.root / "fig"
        result = render(src, out)
        self.assertFalse(result["rendering_warnings"])
        self.assertEqual(result["panels"][0]["plotted_units"], 23)
        self.assertEqual(result["panels"][1]["ids_covering_all_levels"], 7)
        self.assertEqual(result["panels"][1]["segments"], 22)
        self.assertEqual(len(result["files"]), 4)
        self.assertTrue(all(not rec["issues"] for rec in result["files"]))
        self.assertFalse(result["files"][0]["raster_objects"])
        self.assertTrue(inspect_file(out / "synthetic_demo.pdf", 89)["issues"])
        subprocess.run([sys.executable, "reproduce/render.py", "reproduce/plan.json",
                        "--out", "rerun"], cwd=out, check=True, capture_output=True, text=True)
        replay = json.loads((out / "rerun" / "audit.json").read_text(encoding="utf-8"))
        self.assertEqual(result["panels"], replay["panels"])
        for ext in ("png", "pdf", "svg", "tiff"):
            name = "synthetic_demo." + ext
            self.assertEqual((out / name).read_bytes(), (out / "rerun" / name).read_bytes())
        with self.assertRaises(FileExistsError):
            render(src, out)
        (src.parent / "synthetic_assay.csv").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "source changed"):
            render(out / "reproduce" / "plan.json", self.root / "changed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
