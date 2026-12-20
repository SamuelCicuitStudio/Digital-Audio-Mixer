# SPDX-License-Identifier: MIT
"""Make an unrouted placement study from one Studio export using KiCad 10 Python."""
import argparse
import csv
import json
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew as k

ROOT = Path(__file__).resolve().parent.parent
LIB = Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "C:/Program Files/KiCad/10.0/share/kicad/footprints"))
mm = k.FromMM


def pt(x, y):
    return k.VECTOR2I(mm(x), mm(y))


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


def stackup(layers):
    # KiCad 10's SWIG module exposes the stackup as an opaque pointer.
    # Supply the layer records in the saved setup and reopen with KiCad.
    name, gaps, _ = STACK[layers]
    names = ["F.Cu"] + [f"In{n}.Cu" for n in range(1, layers - 1)] + ["B.Cu"]
    out = ["(stackup"]
    for i, layer in enumerate(names):
        thickness = .035 if i == 0 or i == layers-1 else .0152
        out.append(f'(layer "{layer}" (type "copper") (thickness {thickness}))')
        if i < len(gaps):
            core = layers == 2 or i % 2
            material = "FR4" if core else "FR4 7628"
            if layers == 8 and not core:
                material = "FR4 2116" if i in (0,6) else "FR4 1080 x2"
            kind = "core" if core else "prepreg"
            out.append(f'(layer "dielectric {i+1}" (type "{kind}") (thickness {gaps[i]}) '
                       f'(material "{material}"))')
    out.append('(dielectric_constraints no))')
    return "\n\t\t".join(out)


def placement_fields(fp):
    # Keep part information in the editable footprint properties. KiCad
    # otherwise prints a new field on the front silk, even for B.Cu parts.
    for name in ("Manufacturer","MPN","Datasheet"):
        field=fp.GetField(name)
        if field:
            field.SetVisible(False)
    if fp.GetReference().startswith("C") and fp.GetLayer()==k.B_Cu:
        # Dense 0603 and 0805 arrays have no space for individual legends.
        # Give the assembly drawing each reference centred on its body.
        ref=fp.Reference()
        ref.SetPosition(fp.GetPosition())
        ref.SetLayer(k.B_Fab)
        ref.SetTextSize(pt(.42,.42))
        ref.SetTextThickness(mm(.07))


class Study:
    def __init__(self, folder, key):
        self.key, self.folder = key, folder
        self.output = folder / f"BETTY-{key}.kicad_pcb"
        self.b = k.BOARD()
        self.size = next(r for r in rows("sizes") if r["id"] == key)
        self.w, self.h = (float(self.size[t + "_mm"]) for t in ("u", "v"))
        self.x, self.y = round(148.5 - self.w/2, 3), round(95 - self.h/2, 3)
        self.layers = {"USB": 4, "NET": 4, "MAIN": 8}.get(key, 2)
        self.b.SetCopperLayerCount(self.layers)
        self.b.GetDesignSettings().SetBoardThickness(mm(float(self.size["thickness_mm"])))
        self.b.GetDesignSettings().SetAuxOrigin(self.point(0, 0))
        self.seats = {r["key"]:r for r in rows("connectors") if r["board"] == key}
        self.placements, self.nets, self.signals = [], {}, {}
        xml = ET.parse(folder/"netlist.xml")
        self.parts = {c.get("ref"):c for c in xml.findall("./components/comp")}
        self.root = next(i[0] for i in json.loads(self.output.with_suffix(".kicad_pro").read_text())["sheets"]
                         if i[1] in ("Root",f"BETTY-{key}"))
        for net in xml.findall("./nets/net"):
            for pad in net.findall("node"):
                self.signals[pad.get("ref"), pad.get("pin")] = net.get("name")

    def point(self, x, y):
        return pt(self.x + x, self.y + y)

    def text(self, s, x, y, height=1.2, strong=False):
        item = k.PCB_TEXT(self.b)
        item.SetText(s)
        item.SetLayer(k.Cmts_User)
        item.SetPosition(self.point(x, y))
        item.SetTextSize(pt(height, height))
        item.SetTextThickness(mm(height * (.17 if strong else .13)))
        item.SetHorizJustify(k.GR_TEXT_H_ALIGN_LEFT)
        self.b.Add(item)

    def frame(self, purpose, fit):
        if self.key == "MAIN":
            # Rear reliefs clear the flange screw bosses at D=126.4.
            vertices = [(0,5.6),(8.5,5.6),(8.5,0),(33,0),(33,5.6),(40.5,5.6),
                        (40.5,0),(142,0),(142,92),(0,92)]
        else:
            vertices = [(0,0),(self.w,0),(self.w,self.h),(0,self.h)]
        for start,end in zip(vertices,vertices[1:]+vertices[:1]):
            edge = k.PCB_SHAPE(self.b)
            edge.SetShape(k.SHAPE_T_SEGMENT)
            edge.SetLayer(k.Edge_Cuts)
            edge.SetStart(self.point(*start))
            edge.SetEnd(self.point(*end))
            edge.SetWidth(mm(.05))
            self.b.Add(edge)
        code, _, roles = STACK[self.layers]
        x = min(0, self.w/2 - 44)
        self.text(f"BETTY   /   {self.key}    {self.w:g} x {self.h:g} mm", x, -10, 2, True)
        self.text(purpose, x, -5)
        for i, line in enumerate([f"{code}   |   {self.layers}L   1.60 mm   |   {roles}", fit,
                                  "Placement study only. No tracks or pours. Check fits before layout."]):
            self.text(line, x, self.h + 5 + 3*i, 1.1, i == 0)
        for r in rows("mounts"):
            if r["owner"] != self.key or r["feature"] not in ("floor post", "bracket stud"):
                continue
            xh = float(r["X"]) - float(self.size["X0"])
            yh = float(self.size["D1"]) - float(r["D"])
            size = {"3.3":"M3","2.3":"M2"}[r["diameter_mm"]]
            self.place("H"+r["key"][1:], xh, yh, hole=f'MountingHole_{r["diameter_mm"]}mm_{size}')

    def place(self, ref, x, y, angle=0, rear=False, hole=None, locked=True):
        if hole:
            lib, part = "MountingHole", hole
        else:
            c = self.parts[ref]
            lib, part = c.findtext("footprint").split(":")
        if hole:
            lib = "BETTY"
        base = LIB
        if lib == "BETTY":
            base = self.folder
            local = base / "BETTY.pretty"
            local.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / "hardware/source/BETTY.pretty" / (part+".kicad_mod"), local/(part+".kicad_mod"))
            (base/"fp-lib-table").write_text(
                '(fp_lib_table (version 7)\n  (lib (name "BETTY")(type "KiCad")'
                '(uri "${KIPRJMOD}/BETTY.pretty")(options "")(descr "BETTY C1 proposal")))\n', encoding="utf-8")
        f = k.FootprintLoad(str(base / (lib+".pretty")), part)
        if not f:
            raise ValueError("Missing library footprint "+part)
        f.SetFPIDAsString(lib+":"+part)
        if not hole:
            from model_library import attach
            attach(k,self.folder,f)
        f.SetReference(ref)
        f.SetValue(hole or c.findtext("value"))
        f.Value().SetVisible(False)
        f.SetPosition(self.point(x, y))
        self.b.Add(f)
        if rear:
            f.Flip(f.GetPosition(), k.FLIP_DIRECTION_TOP_BOTTOM)
        f.SetOrientationDegrees(angle)
        f.SetLocked(locked)
        if not hole:
            path = k.KIID_PATH()
            # A combination jack has two drawn units, one physical instance.
            unit = c.findtext("tstamps").split()[0]
            for u in [self.root, *c.find("sheetpath").get("tstamps").strip("/").split("/"), unit]:
                if u:
                    path.append(k.KIID(u))
            f.SetPath(path)
            for field in ("Manufacturer", "MPN", "Datasheet"):
                f.SetField(field, c.findtext(f"./fields/field[@name='{field}']"))
            placement_fields(f)
            for pad in f.Pads():
                if not pad.GetNumber():
                    continue
                signal = self.signals[ref,pad.GetNumber()]
                if signal not in self.nets:
                    self.nets[signal] = k.NETINFO_ITEM(self.b, signal)
                    self.b.Add(self.nets[signal])
                pad.SetNet(self.nets[signal])
        else:
            f.SetAttributes(f.GetAttributes() | k.FP_BOARD_ONLY | k.FP_EXCLUDE_FROM_BOM | k.FP_EXCLUDE_FROM_POS_FILES)
        self.placements.append([ref, f.GetValue(), round(x,4), round(y,4), angle,
                                "B" if rear else "F", "fixed" if locked else "study", f.GetFPIDAsString()])
        return f

    def save(self):
        if self.key in ("USB", "TOP", "BOT"):
            # JLCPCB milled contour, 0.20 mm published minimum. USB-C pegs need
            # 0.298 mm within J1. Retain 0.25 mm for the connector board.
            project = self.output.with_suffix(".kicad_pro")
            doc = json.loads(project.read_text())
            rules = doc.setdefault("board",{}).setdefault("design_settings",{}).setdefault("rules",{})
            if self.key == "USB":
                rules["min_copper_edge_clearance"] = .25
            else:
                # Stock NCJ6FA-H pad G to locating drill = .2182 mm.
                # The outline edge constraint remains at .50 mm.
                rules["min_hole_clearance"] = .21
            project.write_text(json.dumps(doc, indent=2)+"\n", encoding="utf-8")
        k.SaveBoard(str(self.output), self.b)
        data = self.output.read_text(encoding="utf8")
        assert data.count("(setup") == 1 and "(stackup" not in data
        data = data.replace("(setup", "(setup\n\t\t"+stackup(self.layers), 1)
        self.output.write_text(data, encoding="utf-8", newline="\n")
        b = k.LoadBoard(str(self.output))
        assert len(list(b.GetFootprints())) == len(self.placements)
        box = b.GetBoardEdgesBoundingBox()
        for actual, expected in [(box.GetWidth(),self.w),(box.GetHeight(),self.h)]:
            # KiCad includes both half widths of the Edge.Cuts stroke.
            assert abs(k.ToMM(actual) - .05 - expected) < .001
        assert b.GetCopperLayerCount() == self.layers and not list(b.GetTracks())
        for f in b.GetFootprints():
            if f.GetReference() not in self.parts:
                continue
            assert f.GetPath().AsString().endswith(self.parts[f.GetReference()].findtext("tstamps").split()[0])
            assert not f.GetField("MPN").IsVisible()
            for pad in f.Pads():
                if pad.GetNumber():
                    assert self.signals[f.GetReference(),pad.GetNumber()] == pad.GetNetname()
        with (self.folder/"locations.csv").open("w",encoding="utf-8",newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["reference","part","x_mm","y_mm","angle_deg","face","constraint","footprint"])
            writer.writerows(self.placements)
        print(self.key, self.w, self.h, "mm", self.layers, "layers", len(self.placements), "footprints")


def hp(b):
    b.frame("PHONES    /    ring at left, W03 exits right",
            "J1 on B faces the operator. J2 on F faces the right wall. Fit the ring last.")
    # Local +x is depth, +y down. Neutrik panel-to-T 16.95, axis at y=7.23 in library.
    b.place("J1", 16.95-1.25, 16.2-6.85-7.23, 180, True)
    # SMT avoids putting three solder tails under the jack on the opposite face.
    b.place("J2", 30-.8-4.4, 8.1, 90)


def top(b):
    b.frame("FLEX 01 to 06   /   MAIN L    /    front edge below",
            "Top row. Panel flange fixings only. Insert W01 before seating the panel.")
    for i in range(6):
        axis = float(b.seats[f"F{i+1:02}"]["u"])
        b.place(f"J{i+1}", axis+6.985, 33.25-18.415, -90)
    b.place("J7", float(b.seats["MAIN-L"]["u"])-3.81, 33.25-17.78)
    b.place("J8", float(b.seats["W01"]["u"]), 4.65, 180)


def bot(b):
    b.frame("FLEX 07 to 12   /   MAIN R    /    view from F",
            "All parts on B. Front edge below. W02 exits at the rear. Pin 1 is on the left.")
    for i in range(6):
        axis = float(b.seats[f"F{i+7:02}"]["u"])
        b.place(f"J{i+1}", axis-6.985, 33.25-18.415, -90, True)
    b.place("J7", float(b.seats["MAIN-R"]["u"])+3.81, 33.25-17.78, 180, True)
    b.place("J8", float(b.seats["W02"]["u"]), 4.65, 0, True)


def net(b):
    b.frame("NETWORK   /   latch up, front edge below",
            "Panel screws carry the mating load. W05 rises on F. Confirm contact G.")
    b.place("J1", 14, 30.4+1.85, 180)
    b.place("J2", 8, 4.2)


def usb(b):
    b.frame("USB-C and LEVEL    /    front edge below",
            "S1 and S2 bracket. USB axis 25.18 mm. Confirm RV1 tabs and shaft.")
    b.place("J1", 7, 17.9)
    b.place("RV1", 22, 16.6, 180, True)
    b.place("J2", 10, 4.4, 180)
    b.place("J3", 23-1.5, 6.25, 0, True)


# Proposed underside positions in board front view. Keep the inner sites
# for the individual 100 nF parts and orient pad 1 towards its ball. The
# VCAP group shares a rail. These are movable escape-study positions.
STM_ROWS = (
    (None,548,530,531,529,550,549,None),
    (537,534,538,535,536,532,533,474),
    (554,555,551,541,542,539,543,540),
    (553,552,544,472,545,546,547,473),
)


def stm_supply(b):
    with (ROOT / "hardware/source/bypass.csv").open(encoding="utf8") as stream:
        targets = {row["capacitor"]:row["proposed_pin"].split(".")[1]
                   for row in csv.DictReader(stream) if row["proposed_pin"].startswith("U2.")}
    assert {"C"+str(n) for row in STM_ROWS for n in row if n} == set(targets) | {"C472","C473","C474"}
    for i,row in enumerate(STM_ROWS):
        for j,num in enumerate(row):
            if num is None:
                continue
            ref = "C"+str(num)
            ball = targets.get(ref, {472:"L7",473:"K11",474:"F11"}.get(num))
            x,y = 89 + (j-3.5)*1.82, 11 + (i-1.5)*3.36
            # B.Cu flip about the horizontal axis leaves pad 1 at -X.
            # A positive quarter-turn then puts it towards increasing Y.
            target_y=11.5 + ("ABCDEFGHJKLMNPR".index(ball[0])-7)*.8
            b.place(ref,round(x,3),round(y,3),90 if target_y > y else -90,
                    rear=True,locked=False)
    b.text("U2   /   27 bypass + 3 VCAP on B. Review fanout before fixing locations.",52,104,1)


def main(b):
    b.frame("MAIN   /   rear LINK flanges above   /   W01 and W02 enter from below",
            "Check flange screws and four posts. Keep the front service opening accessible.")
    for ref, key in (("J106","LINK-A"),("J107","LINK-B")):
        b.place(ref, float(b.seats[key]["u"]), -3.25)
    for number, dx, dy, bottom in (
        (1,0,-4.4,False), (2,0,-4.4,False), (3,-2,0,True), (4,-1.5,.30,True),
        (5,-6,-.30,False), (8,-6.75,.30,True), (9,-1.98,0,False)
    ):
        seat = b.seats[f"W{number:02}"]
        b.place(f"J{100+number}",float(seat["u"])+dx,b.h-float(seat["v"])+dy,0,bottom)
    # Rear view X=29.0, down 51.90. The 180 degree turn puts the button toward LINK.
    b.place("SW1",123,1.9,180)
    b.place("R572",118,2,0,locked=False)
    # W11 / W12 are on the module side of MAIN. Keep the NTC away from
    # the fan supply. The fan header and the sensor latch both face up.
    b.place("J110",4,45)
    b.place("J111",20,45)
    for ref,x,y,a in (
        ("F1",5,51,0), ("C698",9,51,0), ("R575",9,39,0),
        ("U90",24.5,38,0), ("C697",25,35,0), ("R573",21,38,90),
        ("R574",27,41.5,0), ("R576",20,50,90), ("C699",23,50,90)
    ):
        b.place(ref,x,y,a,locked=False)
    # Rotate the radio so ANT1 coincides with the W10 centre in the enclosure.
    port = b.seats["W10"]
    b.place("U3",float(port["u"])+6.07,b.h-float(port["v"])-6.10,180)
    # Digital core, slow control, clock, three PHYs and four converter sites.
    # These are movable placement proposals. Keep x=96..132, y=52..78 clear on F.
    for ref, x, y, angle in (
        ("U1", 73, 34, 0), ("U2", 89, 11.5, 0), ("U4", 75.6, 14, 0),
        ("U20", 124, 30, 0), ("U21", 46, 31, 90), ("U22", 14, 31, 90),
        ("U30", 48, 51, 0), ("U32", 35, 51, 0), ("U31", 82, 53, 0),
        ("U33", 70, 53, 0), ("U40", 66, 14, 0), ("U242", 110, 86, 0),
        ("U240", 99, 85, 0), ("U241", 120, 85, 0),
        ("J201", 61.5, 6, 90), ("J202", 104, 6, 90), ("J203", 104, 14, 90)
    ):
        b.place(ref,x,y,angle,locked=False)
    # Keep private cue on the jack side, opposite the house output stage.
    # Movable study only. The rear footprints mirror their pad Y coordinates.
    for ref,x,y in (("U243",106,77.6),("U244",98,83.5),("U245",114,83.5),("U246",106,86)):
        b.place(ref,x,y,rear=True,locked=False)
    for n,x,y,a in (
        (325,101.5,80.55,90),(326,96.5,89.45,-90),(333,122.5,80.55,90),(334,117.5,89.45,-90),
        (341,114.25,85.675,0),(342,105.75,85.675,180),
        (343,102.5,78.5,180),(344,102.5,76.7,180),
        (702,100.5,87.95,-90),(703,95.5,79.05,90),
        (710,116.5,87.95,-90),(711,111.5,79.05,90),(718,110.1,86.75,0)
    ):
        b.place(f"C{n}",x,y,a,rear=n>=343,locked=False)
    # Two rows of preamplifiers. The underside study needs a separate service
    # and solder-height check. No layout or copper is inferred from this pitch.
    for i in range(12):
        b.place("U"+str(113+i*10),15+13*(i%6),81,0,i>=6,locked=False)
    for ref,x,y in (("U10",91,35),("U11",91,44),("U12",91,26),("U13",55,40),
                    ("U14",57,51),("U15",91,61)):
        b.place(ref,x,y,locked=False)
    # Second-side clock dividers sit behind the clock generator. Leave U1
    # and U2 ball fields and the two STM32 bypass rows free on the back.
    for ref,x,y in (("U41",64,12), ("U42",64,19), ("U43",74,19),
                    ("U89",74,12), ("U74",92,25), ("U85",122,64)):
        b.place(ref,x,y,0,rear=True,locked=False)
    b.place("U75",99,17,0,locked=False)
    stm_supply(b)
    # U6 BGA by U1 bank 34. Place capacitors opposite their supply balls.
    b.place("U6",55.8,32,locked=False)
    for ref,x,y,a in (("C589",57.5,30.5,0),("C590",53.1,33,180),
                      ("C591",57.5,34,0),("C592",53.1,30.5,180)):
        b.place(ref,x,y,a,rear=True,locked=False)
    for ref,x,y in (("R287",52,25.2),("R288",55.3,25.2),("R289",58.6,25.2)):
        b.place(ref,x,y,locked=False)
    b.text("W10   /   ANT1",100,46,1)
    b.text("SERVICE SPACE    /    keep F clear",97,67,1)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("key")
    args.add_argument("folder", type=Path)
    config = args.parse_args()
    board = Study(config.folder, config.key)
    if board.output.exists():
        raise FileExistsError("Select a fresh Studio output folder to protect PCB edits")
    {"HP":hp, "USB":usb, "NET":net, "TOP":top, "BOT":bot, "MAIN":main}[config.key](board)
    board.save()
