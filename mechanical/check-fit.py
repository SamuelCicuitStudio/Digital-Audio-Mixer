# SPDX-License-Identifier: MIT
"""Reimport the fit models. Optionally measure the two supplier models in local coordinates."""

import argparse
import csv
import runpy
from pathlib import Path

import cadquery as cq
import ezdxf
import population

here = Path(__file__).resolve().parent
geo = runpy.run_path(str(here / "ucs-fit.py"))
args = argparse.ArgumentParser()
args.add_argument("--with-vendor", action="store_true")
vendor = args.parse_args().with_vendor

models = [here / "ucs-case-study.step", here / "mixer-fit.step"]
if vendor:
    models.append(here / "vendor" / "mixer-with-neutrik.step")
for filename in models:
    is_case = filename == models[0]
    if is_case:
        expected = 8
    else:
        with (filename.parent / "part-bounds.csv").open(encoding="utf8") as src:
            rows = list(csv.DictReader(src))
        expected = sum(int(r["solids"]) for r in rows)
        by_name = {r["name"]: r for r in rows}
        limits = dict(population.BOARDS, USB_PD_reserve=population.USB_PD)
        for name, dims in limits.items():
            assert [
                float(by_name[name][k])
                for k in ("x_min", "x_max", "d_min", "d_max", "y_min", "y_max")
            ] == list(dims), name
        assert {
            "rear",
            "front",
            "boards",
            "controls",
            "fan",
            "back_parts",
            "sockets",
            "power",
            "handles",
        } <= {r["group"] for r in rows}
        for channel in ("MAIN_L_", "MAIN_R_"):
            assert any(n.startswith(channel) for n in by_name)
        assert sum(n == "WI_FI_132289" for n in by_name) == 1
        assert not any(n.startswith("FLEX_") for n in by_name)
        assert sum("_NE8" in name for name in by_name) == 3
        assert "MAIN_PHONES_NRJ6HF" in by_name and "MAIN_PHONES_NRJ_NUT_MK" in by_name
        phones = by_name["MAIN_PHONES_NRJ6HF"]
        assert float(phones["y_max"]) < population.BOARDS["USB"][4]
        assert float(phones["x_min"]) >= geo["data"]["analog"][-1]["right"]
        depth = 142.35 if filename.parent.name == "vendor" else 142.256
        assert round(max(float(r["d_max"]) for r in rows), 3) == depth
    shape = cq.importers.importStep(str(filename)).val()
    assert len(shape.Solids()) == expected, (filename, len(shape.Solids()), expected)
    assert shape.isValid(), filename
    # Probe through the letter and the three fader caps on the imported STEP.
    # The catalogue study retains both original surfaces.
    lid = next(
        s for s in shape.Solids() if s.BoundingBox().xlen > 237 and s.Center().y > 40
    )
    mark = geo["data"]["lidMark"]
    press_depth = 0 if is_case else mark["depth"]
    for u, v in [(90, 12), (31, 101), (65, 85), (99, 69), (2, 2)]:
        x = geo["W"] / 2 + (u - 90) * mark["size"] / 180
        z = -geo["D"] / 2 + (v - 90) * mark["size"] / 180
        floor = geo["H"] - (0 if u == 2 else press_depth)
        inner = floor - geo["T"]
        for y, inside in (
            (floor + 0.01, False),
            (floor - 0.01, True),
            (inner + 0.01, True),
            (inner - 0.01, False),
        ):
            assert lid.isInside((x, y, z)) == inside, (filename, x, y, z)
    if not is_case:
        fills = [r for r in rows if r["name"].startswith("Betty_fill_")]
        assert len(fills) == 10
        assert all(
            r["group"] == "upper"
            and abs(float(r["y_max"]) - (geo["H"] - press_depth + mark["fill"])) < 1e-5
            for r in fills
        )
    b = shape.BoundingBox()
    bounds = [
        round(getattr(b, n), 3)
        for n in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")
    ]
    goal = [0, 238, -3, 80, -140, 0] if is_case else [-20, 258, -3, 80, -depth, 35]
    assert bounds == goal, bounds
    print(filename.name, expected, "valid solids", bounds, flush=True)

doc = ezdxf.readfile(here / "panel-study.dxf")
assert doc.units == ezdxf.units.MM and not doc.audit().has_errors
holes = [
    c
    for c in doc.modelspace().query("CIRCLE")
    if c.dxf.layer in ("BORES_REF", "FIXINGS_REF")
]
assert len(holes) == 42
for c, (x, y, d) in zip(holes, geo["panel_pattern"](), strict=True):
    assert (c.dxf.center.x, c.dxf.center.y, 2 * c.dxf.radius) == (x, y, d)
print("42 DXF reference circles match the panel schedule", flush=True)

trial = [c for c in doc.modelspace() if c.dxf.layer == "TRIAL_CUT"]
assert len(trial) == 14
assert any(
    t.dxftype() == "CIRCLE"
    and abs(t.dxf.center.x - 209.75) < 1e-6
    and abs(t.dxf.center.y - 10.75) < 1e-6
    and abs(t.dxf.radius - 5.6) < 1e-6
    for t in trial
), "Missing full-size headphone aperture"
for obj, (face, name, x, y, w, h, r) in zip(
    trial, population.apertures(geo["data"]), strict=True
):
    if face == "rear":
        x += 273
    if not h:
        assert (obj.dxf.center.x, obj.dxf.center.y, 2 * obj.dxf.radius) == (x, y, w)
    else:
        pts = list(obj.get_points())
        assert all(
            abs(a - b) < 1e-5
            for a, b in zip(
                [
                    min(u[0] for u in pts),
                    max(u[0] for u in pts),
                    min(u[1] for u in pts),
                    max(u[1] for u in pts),
                ],
                [x - w / 2, x + w / 2, y - h / 2, y + h / 2],
                strict=True,
            )
        )
print("14 trial panel cuts match the component schedule", flush=True)

assert (
    len([c for c in doc.modelspace().query("CIRCLE") if c.dxf.layer == "HANDLES"]) == 4
)
if vendor:
    a = geo["A"]
    plate = geo["block"](48, 48, geo["P"])
    plate = plate.cut(geo["post"](a["bore"], -1, 4))
    for sign in [-1, 1]:
        v = sign * a["pitch"] / 2
        plate = plate.cut(geo["post"](a["fixing"], -1, 4, v, -v))
    for stem in ["NCJ6FA-H", "NC3MAH"]:
        s = geo["vendor_model"](stem)
        hits = plate.intersect(s)
        for hit in hits.Solids():
            b = hit.BoundingBox()
            print(
                "Review panel contact, mm (X, Y up, depth)",
                round(b.center.x, 3),
                round(b.center.y, 3),
                round(b.zmax, 4),
                flush=True,
            )
        print("Overlap volume, mm^3", round(hits.Volume(), 6), flush=True)
        delta = geo["data"]["rows"][1] - geo["data"]["rows"][0]
        lower = s.rotate((0, 0, 0), (0, 0, 1), 180).translate((0, -delta, 0))
        print("Opposing solids, mm", round(s.distance(lower), 4), flush=True)

    for stem, offset, hole, x, y in (
        ("NE8FBH-M-GB", 2.7, 22.2, 9.9, 9.9),
        ("NE8FDH-M-GB", 2.55, 24, 9.5, 12),
    ):
        s = population.read_step(here / "vendor" / (stem + ".stp")).translate(
            (0, 0, offset)
        )
        sample = population.block(40, 40, 1.5).cut(population.post(hole, -1, 2))
        for sign in (-1, 1):
            sample = sample.cut(population.post(3.2, -1, 2, x * sign, -y * sign))
        hits = sample.intersect(s)
        print(stem, "panel contact volume", round(hits.Volume(), 5), "mm3", flush=True)
        if stem == "NE8FDH-M-GB":
            assert hits.Volume() < 1e-5
