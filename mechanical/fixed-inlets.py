# SPDX-License-Identifier: MIT
"""Unpowered rear bay study. Run from mechanical with the three local supplier
STEP files described in README.md. Never writes a production panel or board.
"""
import csv
import itertools
import sys

import cadquery as cq
import board_fit as fit
import population as lib


# Rear view X from left, Y from top, in mm. See fixed-inlets.html.
CAM, IEC, RACK = (171, 21), (210.25, 21), (190, 58)
W11_GUIDES = [(25, 84, 71), (31, 76, 70), (39, 62, 70), (50, 56, 70),
              (72, 55, 70), (84, 59, 70), (92, 70, 69), (94, 81, 61)]
W09_GUIDES = [(78.1, 65, 36), (79.5, 62, 44), (84, 62, 49),
              (91, 65, 53), (96, 70, 52), (98, 73.5, 48)]
W, H, D = fit.u["W"], fit.u["H"], fit.u["D"]
rear = D - fit.u["I"] - fit.u["P"]
assert (W, H, D, rear) == (238, 80, 140, 135.25)


def mount(at, solid):
    x, y = at
    return solid.moved(cq.Location((W - x, H - y, -rear), (0, 1, 0), 180))


def bundle(shapes):
    return cq.Compound.makeCompound(list(shapes))


def guide(name, points, diameter):
    fit.route(name, ["BAY", "MAIN"], points, diameter, "#146b79")
    return fit.geos[-1][2]


def study_panel():
    # A viewing section only. The cam bore is an indicative mounting axis.
    panel = fit.u["panel"](-rear - fit.u["P"]).intersect(lib.outline((0, 85, 135, 137, 0, H)))
    cuts = [mount(CAM, lib.post(22.5, -1, 4))]
    for pos, entry in ((IEC, "iecEntry"), (RACK, "acEntry")):
        w, h, radius = fit.data[entry]["opening"]
        cuts.append(mount(pos, lib.block(w, h, 5, z=-1, r=radius)))
    dx, dy, diameter = fit.data["acEntry"]["fixings"]
    for a, b in itertools.product((-1, 1), repeat=2):
        cuts.append(mount(RACK, lib.post(diameter, -1, 4, a*dx/2, b*dy/2)))
    return panel.cut(*cuts)


def main():
    # Two-stage CG4 single-hole mounting reference, 28 mm body and 12.5 + 50.5
    # axial reservation. Treat the full depth as internal. The switch is a
    # space gauge only. No assumed disconnect rating or mains terminations.
    cam = mount(CAM, lib.block(28, 28, 63, z=-63))
    face = mount(CAM, lib.block(30, 30, 3, z=1.5, r=2))
    knob = mount(CAM, lib.block(16.5, 14.8, 19, z=4.5, r=2))
    iec = mount(IEC, bundle(s for _, s, _ in lib.switched_inlet()))
    rack = mount(RACK, next(lib.ac_coupler(True))[1])
    fan = bundle(s for _, s, _ in lib.cooling(True))
    psu = next(lib.power_module(True))[0]
    shell = bundle(s for _, s in fit.u["covers"]())
    with (lib.HERE / "board-cables.csv").open(encoding="utf-8-sig") as src:
        leads = {row["id"]: [tuple(map(float, p.split())) for p in row["X_D_Y_mm"].split("|")]
                 for row in csv.DictReader(src) if row["id"] in ("W09", "W11", "W12")}
    old09 = guide("old09", leads["W09"], 4)
    w09 = guide("W09", [leads["W09"][0], *W09_GUIDES, leads["W09"][-1]], 4)
    print("24V lead sampled lengths", [r["length"] for r in fit.routes[-2:]])
    print("Selector gap to original W09", cam.distance(old09), "mm")
    w12 = guide("W12", leads["W12"], 2)
    old = guide("old", leads["W11"], 3.5)
    new = guide("new", [leads["W11"][0], *W11_GUIDES, leads["W11"][-1]], 3.5)
    print("Fan lead sampled lengths", [r["length"] for r in fit.routes[-2:]])
    print("Selector conflict with original W11", cam.intersect(old).Volume(), "mm3")
    # Include the two LINK B flange and jack gauges closest to the AC bay.
    with (lib.HERE / "part-bounds.csv").open(encoding="utf-8-sig") as src:
        link = bundle(lib.outline(tuple(float(row[field]) for field in
                          ("x_min", "x_max", "d_min", "d_max", "y_min", "y_max")))
                      for row in csv.DictReader(src) if row["name"].startswith("MAIN_LINK-B_"))
    package = {"cam": cam, "dial": bundle([face, knob]), "KEB2": iec, "TRUE1": rack}
    keep = {"fan": fan, "PSU": psu, "shell": shell, "LINK B": link,
            "W09": w09, "W12": w12, "W11": new}
    for name, body in package.items():
        print(name, [round(n, 2) for n in fit.bounds(body)])
    pairs = [*itertools.combinations(package.items(), 2),
             *itertools.product(package.items(), keep.items()),
             *((("W11", new), (k, keep[k])) for k in ("fan", "shell", "W09", "W12", "PSU")),
             (("W09", w09), ("W12", w12)), (("W09", w09), ("PSU", psu))]
    gaps = {(a, b): s.distance(t) for (a, s), (b, t) in pairs}
    for key, distance in gaps.items():
        print("/".join(key), round(distance, 3))
    assert min(gaps.values()) > 0, "Check body collisions"
    panel = study_panel()
    assert abs(panel.intersect(rack).Volume()) < .001
    print("Unpowered study only. No mains insulation, guard, mating, thermal or fault assessment.")
    if "--step" in sys.argv:
        # Local vendor directory only. Never distribute supplier geometry.
        model = cq.Assembly(name="BETTY_unpowered_study")
        for name, part, color in [
            ("Rear_section", panel, "#374550"), ("RPS_65", psu, "#A97236"),
            ("Tray", lib.supply_cradle(), "#788899"), ("Fan", fan, "#ab9672"),
            ("Selector_volume", cam, "#279487"), ("Selector_face", face, "#859CA9"),
            ("Selector_handle", knob, "#252E35"), ("TRUE1", rack, "#1D252D"),
            ("Cable_24V", w09, "#E89337"), ("Cable_probe", w12, "#61CBAA"),
            ("Cable_fan", new, "#2384C8"),
        ]:
            model.add(part, name=name, color=cq.Color(color))
        for i, (name, body, color) in enumerate(lib.switched_inlet()):
            model.add(mount(IEC, body), name=f"{name}_{i}", color=cq.Color(color))
        dest = lib.VENDOR / "fixed-inlets-study.step"
        model.export(str(dest))
        print(dest)


if __name__ == "__main__":
    main()

