# SPDX-License-Identifier: MIT
"""Project-local placement patterns made with TraceForge Studio's land-pattern primitives."""
from pathlib import Path
from studio.landpatterns import Pattern, quote, geometry
from sexpdata import loads

LIB = Path(__file__).parent / "source" / "BETTY.pretty"
HOLES = "*.Cu *.Mask"


def write(p, name, description, pins, body, center=(0, 0), margin=.25, mechanical=False, smd=False,
          unplaced=False):
    p.check(pins)
    labels = p.finish(dict(name=name, body=body, body_center=center, courtyard=margin,
                           family="contact" if mechanical else "header"))
    attr = "exclude_from_pos_files exclude_from_bom board_only" if mechanical else "smd" if smd else "through_hole"
    rows = ['(version 20241229)', '(generator "TraceForge")', '(layer "F.Cu")',
            "(descr "+quote(description)+")", "(attr "+attr+")", *labels, *p.drawing]
    rows.extend(pad.render() for pad in p.pads)
    if not mechanical and not unplaced:
        from model_library import HOME, PREFIX
        import json
        file=json.loads((HOME/"index.json").read_text(encoding="utf8"))["BETTY:"+name]["file"]
        rows.append('(model '+quote(PREFIX+file)+' (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    native = "(footprint "+quote(name)+"\n  "+"\n  ".join(rows)+"\n)\n"
    assert loads(native)[1] == name
    LIB.mkdir(parents=True, exist_ok=True)
    (LIB/(name+".kicad_mod")).write_text(native, encoding="utf-8", newline="\n")


def mounting():
    for size, screw, clearance in [(2.3, "M2", 3.84), (3.3, "M3", 6.6)]:
        p = Pattern()
        p.pad("", 0, 0, size, size, "circle", HOLES, (size,))
        write(p, f"MountingHole_{size}mm_{screw}", f"C1 NPTH, maximum envelope {clearance} mm", [],
              (size, size), margin=(clearance-size)/2, mechanical=True)


def level():
    # Bourns PTV09, vertical/side mount pattern on p1, sleeve at 6.5 mm on p3.
    # Terminal 2 is the origin. Slot centres 8.2 mm inside span + 1.8 mm slot width.
    p = Pattern()
    for i in range(3):
        p.pad(i+1, (i-1)*2.5, 0, 1.8, 1.8, "circle", HOLES, (1,))
    for x in (-5, 5):
        p.pad("MP", x, -3.3, 2.5, 2.9, "oval", HOLES, (1.8, 2.2))
    p.rect(-3.4, 4.4, 3.4, 8.9, "F.Fab")
    write(p, "PTV09A-7", "Bourns 6.5 mm side mount. Check clip slots against sample.",
          [1, 2, 3, "MP", "MP"], (10, 6.8), (0, 1))


def ethernet(name):
    # Component side, flange facing the top of the manufacturer's drawing.
    # Origin is panel centre at the inner seating plane, +y into the case.
    p = Pattern()
    rear = name == "NE8FDH-M-Gb"
    # NE8FDH dimensions start behind the 2 mm flange. At board height
    # the STEP contact centres lie 22.07 mm from the panel face.
    row = 2 + 20.06 if rear else 21.91
    near = 2 + 3.06 if rear else 3.81
    far = near + (8.895 if rear else 8.89)
    depth = 23.68 if rear else 23.53
    pins = ["SH", 1, 2, 3, 6, 7, 8, 4, 5]
    for i, number in enumerate(pins):
        # 1.27 pitch leaves 0.21 clearance and a 0.155 annulus on narrow sides.
        # Require multilayer review with the fabricator before any order.
        p.pad(number, -.95 - 1.27*i, row, 1.06, 1.5, "oval", HOLES, (.75,))
    for x, y in [(5.08, near), (-5.08, far)]:
        p.pad("", x, y, 1.55, 1.55, "circle", HOLES, (1.55,))
    write(p, name, f"Neutrik {name} component side. SH is physical contact G.",
          pins, (26 if rear else 25, depth), (0, depth/2))


def radio():
    # ESP32-C5-MINI-1U v1.4, figures 3-2, 10-2 and 11-2. Top view.
    p = Pattern()
    for i in range(15):
        t = (i-7)*.85
        p.pad(1+i, -7, t, .8, .4, "rect")
        p.pad(16+i, t, 7, .4, .8, "rect")
        p.pad(31+i, 7, -t, .8, .4, "rect")
        p.pad(46+i, -t, -7, .4, .8, "rect")
    for pad,(x,y) in enumerate(((-7,-7),(-7,7),(7,7),(7,-7)),62):
        p.pad(pad,x,y,.8,.8,"rect")
    for x in (-1.65,0,1.65):
        for y in (-1.65,0,1.65):
            p.pad(61,x,y,1.2,1.2,"rect")
    p.rect(5.17,-7,6.97,-5.20,"F.Fab")
    write(p,"ESP32-C5-MINI-1U","W10 ANT1 MHF IV at 6.07,-6.10. ANT2 pad 49 open.",
          [*range(1,66), *([61]*8)],(15.4,15.4),smd=True)


def quad(name, body, n, pitch, span, width, ep, pieces):
    recipe = dict(family="quad", per_side=n, pitch=pitch, land=(.6,width), span=span,
                  exposed=(4*n+1,ep,ep,pieces,pieces))
    p = geometry(recipe)
    p.line(-body/2-.35,-body/2,-body/2-.35,-body/2+.35)
    write(p,name,"Texas Instruments recommended copper. Check stencil and thermal vias.",
          range(1,4*n+2),(body,body),smd=True)


def microphone_power():
    # THN 15WI p4 is a bottom view. Reflect X for a component-side drawing.
    p = Pattern()
    for n,x,y in [(1,-2.54,-10.16),(2,2.54,-10.16),(6,10.16,-10.16),
                  (3,-10.16,10.16),(4,0,10.16),(5,10.16,10.16)]:
        p.pad(n,x,y,2.5,2.5,"rect" if n==1 else "circle",HOLES,(1.5,))
    write(p,"THN15WI","THN 15WI dual output. No traces below module. Check drill allowance.",
          range(1,7),(25.4,25.4),margin=.75,unplaced=True)
    # Panasonic GU SOP 1 Form A, recommended mounting pattern, top view.
    p = Pattern()
    for n,x,y in [(1,-3,-1.27),(2,-3,1.27),(3,3,1.27),(4,3,-1.27)]:
        p.pad(n,x,y,1.2,.8,"rect")
    p.line(-2,-2.5,-1.3,-2.5)
    write(p,"AQY210S","Panasonic PhotoMOS GU SOP4. Check polarity and paste mask.",
          range(1,5),(4.4,4.3),smd=True,unplaced=True)


def regulator_lands():
    # TI RDL0020A, 4226416/B, component side. The four centre PGND pads
    # have distinct physical identities. Via and stencil work stays on hold.
    p = Pattern()
    for n,x,y in [(1,-2,-2.15),(8,-2,2.15),(9,2,2.15),(16,2,-2.15)]:
        p.pad(n,x,y,1.4,.5)
    for i in range(6):
        p.pad(2+i,-2.25,-1.25+i*.5,.9,.25)
        p.pad(15-i,2.25,-1.25+i*.5,.9,.25)
    for i in range(4):
        p.pad(17+i,0,(i-1.5)*1.075,1.58,.875,"rect","F.Cu F.Mask")
    p.line(-2.65,-2.68,-2.14,-2.68)
    write(p,"RDL0020A","TPSM63606. TI 4226416/B. Pad review only. Add stencil and thermal design.",
          range(1,21),(5,5.5),unplaced=True,smd=True)

    # TI RDM0023A, 4226712/E. Check the full bounding boxes through
    # Studio before emitting the stepped copper inside the corner lands.
    from studio.landpatterns import Pad, xyz
    class Corner(Pad):
        def render(self):
            sx,sy = (1 if v>0 else -1 for v in (self.x,self.y))
            outline=[(-.125,-.125),(.7,-.125),(.7,.125),(.375,.125),
                     (.375,.375),(.125,.375),(.125,.7),(-.125,.7)]
            vertices=" ".join(f"(xy {xyz(sx*a,sy*b)})" for a,b in outline)
            return (f'(pad "{self.name}" smd custom (at {xyz(1.25*sx,1.5*sy)}) '
                    '(size 0.2 0.2) (layers "F.Cu" "F.Mask") '
                    '(options (clearance outline) (anchor rect)) '
                    f'(primitives (gr_poly (pts {vertices}) (width 0) (fill yes))))')
    p = Pattern()
    for n,x,y in [(1,-1,-1),(7,-1,1),(12,1,1),(18,1,-1)]:
        p.pads.append(Corner(str(n),x*1.5375,y*1.7875,.825,.825))
    for i in range(5):
        p.pad(2+i,-1.6,(i-2)*.5,.7,.25)
        p.pad(17-i,1.6,(i-2)*.5,.7,.25)
    for i in range(4):
        p.pad(8+i,(i-1.5)*.5,1.85,.25,.7)
        p.pad(22-i,(i-1.5)*.5,-1.85,.25,.7)
    p.pad(23,0,0,1.6,1.8,"rect","F.Cu F.Mask")
    p.line(-2.1,-2.22,-1.7,-2.22)
    write(p,"RDM0023A","TPSM82866A. TI 4226712/E. Review copper corner radii, stencil and thermal vias.",
          range(1,24),(3.5,4),unplaced=True,smd=True)


def pd_lands():
    # TI 4226763/C, REF0038A. Preserve individual pins on the four
    # high-current groups. Mask-defined joining copper is a layout task.
    p = Pattern()
    for i in range(6):
        p.pad(i+1,-2.925,(i-2.5)*.4,.55,.2)
        p.pad(25-i,2.925,(i-2.5)*.4,.55,.2)
    for i in range(13):
        p.pad(i+7,(i-6)*.4,1.925,.2,.55)
        p.pad(38-i,(i-6)*.4,-1.925,.2,.55)
    p.pad(39,-.965,0,2.72,2.65,"rect","F.Cu F.Mask")
    p.pad(40,1.56,0,1.53,2.65,"rect","F.Cu F.Mask")
    p.line(-3.18,-1.45,-2.82,-1.45)
    write(p,"REF0038A","TPS25751D, pad identity study. Complete masked power copper, vias and stencil before use.",
          range(1,41),(6,4),unplaced=True,smd=True)


def export_lands():
    # Standard upright 5-pin TSR 3, Traco Power outline p4. 0.64 +/-0.10
    # square leads. Verify finished hole, insertion, offset and orientation
    # against samples. Reserve 6.5 mm on BOTH sides until offset is proven.
    p = Pattern()
    for i in range(5):
        p.pad(i+1,1.70*(i-2),0,1.5,1.5,"circle" if i else "rect",HOLES,(1.2,))
    p.line(-4.25,-1.2,-3.1,-1.2)
    write(p,"TSR3_Upright","TSR 3 pin study. Symmetric keepout envelope only. DNP, verify hole and orientation.",
          range(1,6),(10.9,13),unplaced=True)


def cue_gate():
    # TI DCU0008A, 4225266/A page 2. Keep 0.20 mm between neighbouring
    # lands at 0.50 mm pitch without changing the board clearance rule.
    p = Pattern()
    for i in range(4):
        y = (i-1.5)*.5
        p.pad(1+i,-1.55,y,.85,.30)
        p.pad(8-i,1.55,y,.85,.30)
    p.line(-2.25,-.90,-2.25,-.60)
    write(p,"DCU0008A","SN74LVC2G08, TI 4225266/A, 0.85 x 0.30 lands at 3.10 mm row spacing.",
          range(1,9),(2.3,2),smd=True)


def build():
    cue_gate()
    export_lands()
    regulator_lands()
    pd_lands()
    microphone_power()
    mounting()
    level()
    ethernet("NE8FBH-M-Gb")
    ethernet("NE8FDH-M-Gb")
    radio()
    quad("LMK03328_RHS",7,12,.5,6.8,.25,5.2,4)
    quad("TMUX7412F_RRP",4,4,.65,3.8,.3,2.6,3)


if __name__ == "__main__":
    build()
