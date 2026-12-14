# SPDX-License-Identifier: MIT
"""Reimport the fit models. Optionally measure the two supplier models in local coordinates."""

import argparse
import runpy
from pathlib import Path

import cadquery as cq
import ezdxf

here = Path(__file__).resolve().parent
geo = runpy.run_path(str(here / "ucs-fit.py"))
args = argparse.ArgumentParser()
args.add_argument("--with-vendor", action="store_true")
vendor = args.parse_args().with_vendor

for filename, expected, overhang in [
    ("ucs-case-study.step", 8, 0),
    ("mixer-fit.step", 107, 2.963),
]:
    shape = cq.importers.importStep(str(here / filename)).val()
    assert len(shape.Solids()) == expected
    assert all(s.isValid() for s in shape.Solids())
    b = shape.BoundingBox()
    bounds = [
        round(getattr(b, n), 3)
        for n in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")
    ]
    assert bounds == [0, 238, -3, 80, -140, overhang], bounds
    print(filename, expected, "valid solids", bounds, flush=True)

doc = ezdxf.readfile(here / "panel-study.dxf")
assert doc.units == ezdxf.units.MM and not doc.audit().has_errors
holes = list(doc.modelspace().query("CIRCLE"))
assert len(holes) == 42
for c, (x, y, d) in zip(holes, geo["panel_pattern"](), strict=True):
    assert (c.dxf.center.x, c.dxf.center.y, 2 * c.dxf.radius) == (x, y, d)
print("42 DXF reference circles match the panel schedule", flush=True)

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
