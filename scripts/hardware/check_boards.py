# SPDX-License-Identifier: MIT
"""Check the actual KiCad files against the approved board axes, the exported pad map and the camera-facing axes."""
import argparse
import csv
import json
import math
import re
from pathlib import Path

import pcbnew as k
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]


def rows(name):
    with (ROOT / f"mechanical/tables/board-{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


# See PCB.md. Dielectric values in mm, from front to back.
STACK = {
    2: ("JLCPCB FR4 1 oz", [1.53], "Signal / return"),
    4: ("JLC04161H-7628", [.2104, 1.065, .2104], "Signal / GND / reference / signal"),
    6: ("JLC06161H-3313", [.0994,.55,.1088,.55,.0994], "Signal / GND / signal / power / GND / signal"),
    10: ("JLC10161H-2116", [.1194,.2,.1118,.2,.1118,.2,.1118,.2,.1194],
         "S / GND / S / PWR / GND / S / PWR / S / GND / S"),
}


class Study:
    """Read the published physical constraints and netlist without a board generator."""
    def __init__(self, folder, key):
        self.output = folder / f"BETTY-{key}.kicad_pcb"
        self.size = next(r for r in rows("sizes") if r["id"] == key)
        self.w, self.h = (float(self.size[t + "_mm"]) for t in ("u", "v"))
        self.x, self.y = round(148.5 - self.w/2, 3), round(95 - self.h/2, 3)
        self.layers = {"USB": 4, "NET": 4, "MAIN": 6, "CORE": 10}.get(key, 2)
        xml = ET.parse(folder/"netlist.xml")
        self.parts = {c.get("ref"):c for c in xml.findall("./components/comp")}
        self.signals = {(p.get("ref"),p.get("pin")):n.get("name")
                        for n in xml.findall("./nets/net") for p in n.findall("node")}

    def point(self, x, y):
        return k.VECTOR2I(k.FromMM(self.x+x), k.FromMM(self.y+y))


def check_router_space(folder, native, model, parts):
    """Check the body reservation on the drawing even without a land pattern."""
    outline, = (g for g in native.GetDrawings() if isinstance(g, k.PCB_SHAPE)
                and g.GetShape()==k.SHAPE_T_RECT and g.GetLayer()==k.Cmts_User)
    start,end=outline.GetStart(),outline.GetEnd()
    assert (start-model.point(9.5,4.7)).EuclideanNorm()<=2
    assert (end-model.point(20.2,15.4)).EuclideanNorm()<=2
    x1,y1,x2,y2=(k.ToMM(v) for v in (start.x,start.y,end.x,end.y))
    def clearance(left, top, right, bottom):
        return math.hypot(max(x1-right,left-x2,0),max(y1-bottom,top-y2,0))

    distances=[]
    for ref,part in parts.items():
        for pad in part.Pads():
            if not pad.IsOnLayer(k.F_Cu) and not pad.GetDrillSize().x:
                continue
            box=pad.GetBoundingBox()
            gap=clearance(*(k.ToMM(v) for v in (box.GetLeft(),box.GetTop(),
                                                  box.GetRight(),box.GetBottom())))
            assert gap>0,("U1 package overlaps pad",ref,pad.GetNumber())
            distances.append((gap,ref+"."+pad.GetNumber()))
    gap,near=min(distances)
    print(f"USB U1 body to nearest front pad or drill bounds {gap:.3f} mm at {near}")
    # Run again after the model fit pass for the independent solid bounds.
    report=folder/"3dmodels"/"placements.csv"
    if not report.is_file():
        print("USB U1 body to model check pending placements.csv")
        return
    with report.open(encoding="utf8") as source:
        placed={r["ref"]:r for r in csv.DictReader(source) if r["board"]=="USB"}
    assert set(placed)=={ref for ref in parts if not ref.startswith("H")}
    bounds=[]
    for ref,row in placed.items():
        part=parts[ref]
        assert (row["face"]=="B")==part.IsFlipped()
        x,y=(k.ToMM(v) for v in (part.GetPosition().x,part.GetPosition().y))
        assert abs(x-model.x-float(row["x_mm"]))<.001 and abs(y-model.y-float(row["y_mm"]))<.001
        assert abs(math.remainder(part.GetOrientationDegrees()-float(row["rotation_deg"]),360))<.001
        if part.IsFlipped() and float(row["depth_mm"])<1.6:
            continue
        gap=clearance(x+float(row["left_mm"]),y+float(row["top_mm"]),
                      x+float(row["right_mm"]),y+float(row["bottom_mm"]))
        assert gap>0,("U1 package overlaps model bounds",ref)
        bounds.append((gap,ref))
    gap,near=min(bounds)
    print(f"USB U1 body to nearest STEP bounds {gap:.3f} mm at {near}")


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
    assert not list(native.GetTracks())
    areas = list(native.Zones())
    assert len(areas) == int(key=="USB") and all(z.GetIsRuleArea() for z in areas)
    assert len(list(native.GetDrawings())) >= 4
    parts = {f.GetReference(): f for f in native.GetFootprints()}
    assert len(parts) == len(list(native.GetFootprints()))
    with (folder/key/"locations.csv").open(encoding="utf8",newline="") as f:
        schedule = {r["reference"]:r for r in csv.DictReader(f)}
    assert set(schedule) == set(parts)
    underside = {"HP":set(), "USB":{"J2"}, "BOT":set(parts),
                 "MAIN":{"J103","J104","J108","J113","U74","U85","U243","U244","U245","U246",
                         *(f"C{i}" for i in [343,344,702,703,710,711,718]),*(f"U{i}" for i in range(173,224,10))},
                 "CORE":{"J401","J402","U93","U94","U95","Y5","R600","R601","R602","U41","U42","U43","U89",
                         *(f"C{i}" for i in [472,473,474,*range(529,556),*range(589,593),*range(758,772)])}}
    assert underside.get(key,set()) <= set(parts), key
    if key=="MAIN":
        with (ROOT/"mechanical/tables/part-bounds.csv").open(encoding="utf-8-sig") as f:
            space, = (r for r in csv.DictReader(f) if r["name"].startswith("MAIN_service space_"))
        x0,x1 = [float(space[s])-float(model.size["X0"]) for s in ("x_min","x_max")]
        y0,y1 = [float(model.size["D1"])-float(space[s]) for s in ("d_max","d_min")]
        assert (x0,x1,y0,y1)==(98.5,132,52,78)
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
            assert (k.ToMM(box.GetRight())-model.x<=x0 or k.ToMM(box.GetLeft())-model.x>=x1
                    or k.ToMM(box.GetBottom())-model.y<=y0 or k.ToMM(box.GetTop())-model.y>=y1), ref
    mechanical = [f for ref,f in parts.items() if ref.startswith("H")]
    expected = [row for row in rows("mounts") if row["owner"]==key
                and row["feature"] in ("floor post", "bracket stud", "M2.5 mezzanine", "floor support under RV1")]
    assert len(mechanical) == len(expected), key
    for hole in expected:
        first = 4 if key=="MAIN" and hole["feature"]=="M2.5 mezzanine" else 0
        pad, = parts["H"+str(first+int(hole["key"][1:]))].Pads()
        assert pad.GetAttribute() == k.PAD_ATTRIB_NPTH
        assert abs(k.ToMM(pad.GetDrillSize().x) - float(hole["diameter_mm"])) < 1e-4
        world_x = k.ToMM(pad.GetPosition().x) - model.x + float(model.size["X0"])
        world_d = float(model.size["D1"]) - k.ToMM(pad.GetPosition().y) + model.y
        assert math.dist((world_x,world_d),(float(hole["X"]),float(hole["D"]))) < .001
    if key not in ("MAIN","CORE"):
        held={"U1"} if key=="USB" else set()
        assert set(parts)==(set(model.parts)-held)|{f.GetReference() for f in mechanical}
        if key=="USB":
            assert set(model.parts)&held==held and not model.parts["U1"].findtext("footprint")
            assert model.w==38 and model.h==26
            check_router_space(folder,native,model,parts)
            # Drawing 12401610 sheet 2, including the asymmetric pins.
            center = model.point(30, model.h-8.75)
            j1 = parts["J1"]
            def datum(pad):
                v = pad.GetPosition()-center
                return round(k.ToMM(v.x),4), round(k.ToMM(v.y),4)
            peg = [p for p in j1.Pads() if not p.GetNumber()]
            assert sorted(map(datum,peg))==[(-3.6,0),(3.6,0)]
            assert sorted(datum(p) for p in j1.Pads() if p.GetNumber()=="SH")==[
                (-4.49,7.2),(-4.13,1.25),(4.13,1.25),(4.49,7.2)]
            for i in range(12):
                for row, xy in (("A",(i*.5-2.75,-.66)),("B",(2.5-i*.5,1.04))):
                    pad=j1.FindPadByNumber(row+str(i+1))
                    assert datum(pad)==xy and (pad.GetSize().x,pad.GetSize().y)==(300000,700000)
            z,=areas
            assert z.GetLayer()==k.F_Cu and z.GetDoNotAllowTracks() and z.GetDoNotAllowVias()
            assert z.GetDoNotAllowPads() and z.GetDoNotAllowZoneFills()
            rect=z.Outline().BBox()
            assert (rect.GetWidth(),rect.GetHeight())==(7500000,6800000)
            assert rect.GetOrigin()==model.point(26.25,model.h-6.80)
            # SD-105450-001, nominal coordinate checks. Distinct VBUS islands.
            j5=parts["J5"]
            assert j5.GetFPIDAsString()=="Connector_USB:USB_C_Receptacle_Molex_105450-0101"
            assert j5.GetPosition()==model.point(8.5,model.h-4.325)
            for r in ("J5","C1","C2"):
                assert parts[r].GetAttributes() & k.FP_DNP
            assert parts["J4"].GetPosition()==model.point(31.1,6.1)
            assert parts["J2"].GetPosition()==model.point(19.75,3.95)
            center = j5.GetPosition()
            assert sorted(datum(p) for p in j5.Pads() if p.GetNumber()=="SH")==[
                (-4.32,-2.805),(-4.32,2.555),(4.32,-2.805),(4.32,2.555)]
            for bank,xs,y in (("A",[-3,-2.5,-2,-1.5,-1,-.5,.5,1,1.5,2,2.5,3],-3.215),
                              ("B",[3.1,2.25,1.75,1.25,.75,.25,-.25,-.75,-1.25,-1.75,-2.25,-3.1],-1.915)):
                for n,x in enumerate(xs,1):
                    name=bank+str(n)
                    assert datum(j5.FindPadByNumber(name))==(x,y)
                    if n in (4,9):
                        assert model.signals["J5",name].split("/")[-1]=="J5_VBUS"
                        assert model.signals["J1",name]==model.signals["J4","1"]=="VBUS"
                    elif n not in (1,12):
                        assert model.signals["J5",name].startswith("unconnected-")
            assert model.signals["J2","23"]=="CHASSIS" and model.signals["J2","SH"]=="GND"
        assert sch["pages"] == 1
    elif key == "MAIN":
        assert all(ref in parts for ref in ["J301","J302","U3","U20","U21","U22","U30","U31",
                  "J114","U92","U32","U33","U74","U85","J106","J107","SW1","R572","J110","J111","F1","U90",
                  "R573","R574","R575","R576","C697","C698","C699"])
        assert not ({"U1","U2","U4","U6","U95"} & set(model.parts))
        with ((Path(__file__).resolve().parents[2] / "hardware")/"source/bypass.csv").open(encoding="utf8") as source:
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
    else:
        assert key=="CORE"
        assert all(ref in parts for ref in ["J401","J402","U1","U2","U4","U6","R287","R288","R289",
                  "U93","U94","U95","Y5","U40","U41","U42","U43","U75","U89"])
        # Check actual pad nets, orientation and projected distance on the
        # far side of U1. Copper length and return paths need a routed board.
        assert parts["U95"].GetAttributes() & k.FP_DNP
        # ASV drawing p. 4. The STEP only shows the body at the solder
        # plane, so compare the four copper lands and pin numbers directly.
        osc=parts["Y5"]
        assert osc.IsFlipped() and osc.GetOrientationDegrees()==0
        for number,x,y,signal in (("1",-2.54,-2,"3V3"),("2",2.54,-2,"GND"),
                                   ("3",2.54,2,"HOST_25M"),("4",-2.54,2,"3V3")):
            pad=osc.FindPadByNumber(number)
            offset=pad.GetPosition()-osc.GetPosition()
            assert (offset.x,offset.y)==(k.FromMM(x),k.FromMM(y)),number
            assert (pad.GetSize().x,pad.GetSize().y)==(1800000,2000000),number
            assert pad.GetNetname().split("/")[-1]==signal,number
        for ref,ball in (("C763","D6"),("C764","D10"),("C765","B7"),("C766","B9"),
                         ("C759","D7"),("C760","C7"),("R601","F8")):
            pin=parts["U1"].FindPadByNumber(ball)
            near,far=(parts[ref].FindPadByNumber(n) for n in ("1","2"))
            assert parts[ref].IsFlipped() and near.GetNetname()==pin.GetNetname(),ref
            d,g=(k.ToMM((p.GetPosition()-pin.GetPosition()).EuclideanNorm()) for p in (near,far))
            assert d<g and d<=2.25,(ref,ball,d,g)
    x_values = {}
    for ref, part in parts.items():
        if ref not in model.parts:
            continue
        from model_library import verify
        verify(folder/key,part)
        for field in ("MPN","Manufacturer","Datasheet"):
            assert not part.GetField(field).IsVisible(), (key,ref,field)
        if ref.startswith("C"):
            assert part.Reference().GetLayer()==(k.B_Fab if part.IsFlipped() else (k.F_Fab if key in ("CORE","MAIN","USB") else k.F_SilkS)),ref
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
            if (ref in ("J8","J101","J102","J108") or (key=="USB" and ref=="J2")) and pad_id.isdigit():
                x_values[f"{key}.{ref}.{pad_id}"] = k.ToMM(pad.GetPosition().x)-model.x+float(model.size["X0"])
        assert numbers == {p for r,p in model.signals if r==ref}, (key,ref)
    drc = json.loads((folder/key/"placement-drc.json").read_text(encoding="utf-8"))
    assert not drc["violations"], (key,drc["violations"][:2])
    if key not in ("CORE","MAIN"):
        assert not drc["schematic_parity"],(key,drc["schematic_parity"][:2])
    print(key, len(parts)-len(mechanical), "parts",len(expected),"holes",len(drc["unconnected_items"]),
          "unrouted groups")
    return x_values


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("directory", type=Path)
    folder = args.parse_args().directory
    locations = {}
    for name in ("HP","USB","NET","TOP","BOT","MAIN","CORE"):
        locations.update(check(folder, name))
    with (folder/"harness.csv").open(encoding="utf-8-sig",newline="") as file:
        contacts = [r for r in csv.DictReader(file) if r["cable"] in ("W01","W02") or (r["cable"]=="W08" and not r["from"].endswith(".SH"))]
    assert len(contacts) == 110 and len(locations) == 220
    for r in contacts:
        assert abs(locations[r["from"]]-locations[r["to"]]) < 1e-4, r
    print("All 110 ribbon conductors align in enclosure X.")
