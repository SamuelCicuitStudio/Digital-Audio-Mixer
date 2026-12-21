# SPDX-License-Identifier: MIT
"""Check the actual KiCad files against C1, the exported pad map and the camera-facing axes."""
import argparse
import csv
import json
import math
import re
from pathlib import Path

import pcbnew as k
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent


def rows(name):
    with (ROOT / f"mechanical/board-{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


# See PCB.md. Dielectric values in mm, from front to back.
STACK = {
    2: ("JLCPCB FR4 1 oz", [1.53], "Signal / return"),
    4: ("JLC04161H-7628", [.2104, 1.065, .2104], "Signal / GND / reference / signal"),
    8: ("JLC08161H-2116", [.1164,.3,.1528,.3,.1528,.3,.1164],
        "Signal / GND / signal / power / GND / signal / GND / signal"),
}


class Study:
    """Read the published physical constraints and netlist without a board generator."""
    def __init__(self, folder, key):
        self.output = folder / f"BETTY-{key}.kicad_pcb"
        self.size = next(r for r in rows("sizes") if r["id"] == key)
        self.w, self.h = (float(self.size[t + "_mm"]) for t in ("u", "v"))
        self.x, self.y = round(148.5 - self.w/2, 3), round(95 - self.h/2, 3)
        self.layers = {"USB": 4, "NET": 4, "MAIN": 8}.get(key, 2)
        xml = ET.parse(folder/"netlist.xml")
        self.parts = {c.get("ref"):c for c in xml.findall("./components/comp")}
        self.signals = {(p.get("ref"),p.get("pin")):n.get("name")
                        for n in xml.findall("./nets/net") for p in n.findall("node")}

    def point(self, x, y):
        return k.VECTOR2I(k.FromMM(self.x+x), k.FromMM(self.y+y))


def check(folder, key):
    model = Study(folder / key, key)
    sch = json.loads((folder/key/"summary.json").read_text(encoding="utf-8"))
    native = k.LoadBoard(str(model.output))
    content = model.output.read_text(encoding="utf8")
    assert "(stackup" in content and STACK[model.layers][0] in content, key
    copper = re.findall(r'\(type "copper"\)\s*\(thickness ([0-9.]+)\)', content)
    dielectrics = re.findall(r'\(type "(?:core|prepreg)"\)\s*\(thickness ([0-9.]+)\)', content)
    assert list(map(float,copper)) == [.035] + [.0152]*(model.layers-2) + [.035], key
    assert list(map(float,dielectrics)) == STACK[model.layers][1], key
    assert native.GetCopperLayerCount() == model.layers
    assert not list(native.GetTracks()) and not list(native.Zones())
    assert len(list(native.GetDrawings())) >= 4
    parts = {f.GetReference(): f for f in native.GetFootprints()}
    assert len(parts) == len(list(native.GetFootprints()))
    with (folder/key/"locations.csv").open(encoding="utf8",newline="") as f:
        schedule = {r["reference"]:r for r in csv.DictReader(f)}
    assert set(schedule) == set(parts)
    underside = {"HP":{"J1"}, "USB":{"J3","RV1"}, "BOT":set(parts),
                 "MAIN":{"J103","J104","J108","U41","U42","U43","U74","U85","U89","U243","U244","U245","U246",
                         *(f"C{i}" for i in [343,344,702,703,710,711,718]),*(f"U{i}" for i in range(173,224,10)),
                         *(f"C{i}" for i in [472,473,474,*range(529,556),*range(589,593)])}}
    assert underside.get(key,set()) <= set(parts), key
    for ref, f in parts.items():
        row = schedule[ref]
        back = ref in underside.get(key,set())
        assert (f.GetLayer() == k.B_Cu) == back == (row["face"]=="B"), (key,ref)
        assert f.IsLocked() == (row["constraint"]=="fixed"), (key,ref)
        assert abs(math.remainder(f.GetOrientationDegrees()-float(row["angle_deg"]),360))<.001
        assert abs(k.ToMM(f.GetPosition().x) - model.x - float(row["x_mm"])) < .001
        assert abs(k.ToMM(f.GetPosition().y) - model.y - float(row["y_mm"])) < .001
        if key == "MAIN" and not back:
            box = f.GetBoundingBox(False,False)
            assert (k.ToMM(box.GetRight())-model.x<=96 or k.ToMM(box.GetLeft())-model.x>=132
                    or k.ToMM(box.GetBottom())-model.y<=52 or k.ToMM(box.GetTop())-model.y>=78), ref
    mechanical = [f for ref,f in parts.items() if ref.startswith("H")]
    expected = [row for row in rows("mounts") if row["owner"]==key
                and row["feature"] in ("floor post", "bracket stud")]
    assert len(mechanical) == len(expected), key
    for hole in expected:
        pad, = parts["H"+hole["key"][1:]].Pads()
        assert pad.GetAttribute() == k.PAD_ATTRIB_NPTH
        assert abs(k.ToMM(pad.GetDrillSize().x) - float(hole["diameter_mm"])) < 1e-4
        world_x = k.ToMM(pad.GetPosition().x) - model.x + float(model.size["X0"])
        world_d = float(model.size["D1"]) - k.ToMM(pad.GetPosition().y) + model.y
        assert math.dist((world_x,world_d),(float(hole["X"]),float(hole["D"]))) < .001
    if key != "MAIN":
        assert set(parts) == set(model.parts) | {f.GetReference() for f in mechanical}
        assert sch["pages"] == (4 if key in ("TOP","BOT") else 1)
    else:
        assert all(ref in parts for ref in ["U1","U2","U3","U4","U6","R287","R288","R289","U20","U21","U22","U30","U31",
                                           "U32","U33","U40","U41","U42","U43","U74","U75","U85","U89","J106","J107","SW1","R572","J110","J111","F1","U90",
                                           "R573","R574","R575","R576","C697","C698","C699"])
        with (Path(__file__).parent/"source/bypass.csv").open(encoding="utf8") as source:
            aims = {r["capacitor"]:r["proposed_pin"].split(".") for r in csv.DictReader(source)
                    if r["proposed_pin"].split(".")[0] in {f"U{i}" for i in range(240,247)}}
        assert len(aims)==13
        for ref,(owner,pin) in aims.items():
            pad = parts[owner].FindPadByNumber(pin)
            near,far = (parts[ref].FindPadByNumber(n) for n in ("1","2"))
            assert parts[ref].GetLayer()==parts[owner].GetLayer(), ref
            assert pad.GetNetname()==near.GetNetname() and far.GetNetname().split("/")[-1]=="GND", ref
            d,g = (k.ToMM((p.GetPosition()-pad.GetPosition()).EuclideanNorm()) for p in (near,far))
            assert d<g and d<=2.0, (ref,owner,pin,d,g)
        sw=parts["SW1"].GetPosition()
        assert round(k.ToMM(sw.x)-model.x,3)==123 and round(k.ToMM(sw.y)-model.y,3)==1.9
        assert abs(parts["SW1"].GetOrientationDegrees())==180 and not parts["SW1"].IsFlipped()
    x_values = {}
    for ref, part in parts.items():
        if ref not in model.parts:
            continue
        from model_library import verify
        verify(folder/key,part)
        for field in ("MPN","Manufacturer","Datasheet"):
            assert not part.GetField(field).IsVisible(), (key,ref,field)
        if ref.startswith("C"):
            assert part.Reference().GetLayer()==(k.B_Fab if part.IsFlipped() else k.F_SilkS),ref
        src = model.parts[ref]
        assert part.GetFPIDAsString() == src.findtext("footprint"),(key,ref)
        assert part.GetFieldText("MPN") == src.findtext("./fields/field[@name='MPN']"),(key,ref)
        assert part.GetPath().AsString().split("/")[-1] in src.findtext("tstamps").split()
        numbers = set()
        for pad in part.Pads():
            pad_id = pad.GetNumber()
            if not pad_id:
                continue
            numbers.add(pad_id)
            assert model.signals[ref,pad_id] == pad.GetNetname(), (key,ref,pad_id)
            if ref in ("J8","J101","J102") and pad_id.isdigit():
                x_values[f"{key}.{ref}.{pad_id}"] = k.ToMM(pad.GetPosition().x)-model.x+float(model.size["X0"])
        assert numbers == {p for r,p in model.signals if r==ref}, (key,ref)
    drc = json.loads((folder/key/"placement-drc.json").read_text(encoding="utf-8"))
    assert not drc["violations"], (key,drc["violations"][:2])
    if key!="MAIN":
        assert not drc["schematic_parity"],(key,drc["schematic_parity"][:2])
    print(key, len(parts)-len(mechanical), "parts",len(expected),"holes",len(drc["unconnected_items"]),
          "unrouted groups")
    return x_values


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("directory", type=Path)
    folder = args.parse_args().directory
    locations = {}
    for name in ("HP","USB","NET","TOP","BOT","MAIN"):
        locations.update(check(folder, name))
    with (folder/"harness.csv").open(encoding="utf-8-sig",newline="") as file:
        contacts = [r for r in csv.DictReader(file) if r["cable"] in ("W01","W02")]
    assert len(contacts) == 80 and len(locations) == 160
    for r in contacts:
        assert abs(locations[r["from"]]-locations[r["to"]]) < 1e-4, r
    print("All 80 ribbon conductors align in enclosure X.")
