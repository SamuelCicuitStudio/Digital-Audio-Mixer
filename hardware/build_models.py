# SPDX-License-Identifier: MIT
"""Recreate the placement STEP set in a fresh directory using CadQuery and stock KiCad 10.
Only the generator is MIT. Original CAD and metadata retain their respective rights.
"""
import argparse
import csv
import json
import re
import shutil
from pathlib import Path

import cadquery as cq
from model_library import digest

HERE=Path(__file__).resolve().parent
VENDOR=HERE.parent/"mechanical/vendor"
KICAD=Path("C:/Program Files/KiCad/10.0/share/kicad/3dmodels")
# The same panel frames as mechanical/board_fit.py. Native +Y points up
# on a STEP board, opposite KiCad plan-view Y. Package transforms are
# embedded once, before KiCad applies component rotation and the B.Cu flip.
PANEL={
    "NC3MAH":("NC3MAH",(3.81,-17.78,12.55)),
    "NCJ6FA-H":("NCJ6FA-H",(18.415,-6.985,12.55)),
    "NRJ6HF":("NRJ6HF",(16.95,-7.23,6.5)),
    "NE8FBH-M-Gb":("NE8FBH-M-GB",(0,2.70,12.55)),
    "NE8FDH-M-Gb":("NE8FDH-M-GB",(0,2.55,12.55)),
}


def panel(part):
    stem,offset=PANEL[part]
    path=VENDOR/(stem+".stp")
    # Exclude loose drafting edges from the connector model.
    shape=cq.Compound.makeCompound(cq.importers.importStep(str(path)).val().Solids())
    zero=(0,0,0)
    if part in ("NRJ6HF","NCJ6FA-H"):
        shape=shape.rotate(zero,(1,1,1),120)
    else:
        shape=shape.rotate(zero,(1,0,0),90)
        if part.startswith("NE8"):
            shape=shape.rotate(zero,(0,0,1),180)
    return shape.translate(offset),dict(origin="Neutrik",source="mechanical/vendor/"+path.name,
                                        source_sha256=digest(path))


def box(w,d,h,x=0,y=0,z=0):
    return cq.Solid.makeBox(w,d,h,(x-w/2,y-d/2,z))


def post(d,h,x=0,y=0,z=0):
    return cq.Solid.makeCylinder(d/2,h,(x,y,z))


def quad(width,n,pitch,lead,ep,height):
    mark=width/2-.65
    yield box(width,width,height-.1,z=.1).cut(post(.45,.15,-mark,mark,height-.1))
    yield box(ep,ep,.1)
    for side in range(4):
        for i in range(n):
            yield box(.4,lead,.1,-width/2+.2,((n-1)/2-i)*pitch).rotate((0,0,0),(0,0,1),90*side)


def stm():
    yield box(13,13,.25,z=.32)
    yield box(12.7,12.7,.63,z=.57).cut(post(.6,.2,-5.6,5.6,1.1))
    ball=cq.Solid.makeSphere(.225,(0,0,.225),angleDegrees1=-90).intersect(box(1,1,.32))
    for i in range(-7,8):
        for j in range(-7,8):
            yield ball.moved(cq.Location((i*.8,j*.8,0)))


def hyperram():
    """Infineon S27KS0642 FBGA outline, 1 mm pitch. A1 is absent."""
    yield box(6,8,.7,z=.3).cut(post(.5,.2,-2,3,.91))
    ball=cq.Solid.makeSphere(.2,(0,0,.2),angleDegrees1=-90).intersect(box(1,1,.3))
    for x in range(-2,3):
        for y in range(-2,3):
            if (x,y)!=(-2,2):
                yield ball.moved(cq.Location((x,y,0)))


def vertical(n):
    # JST ZH through-hole. Pin 1 is at the origin facing the keyed wall.
    span=(n-1)*1.5
    yield box(span+3,3.5,4.5,span/2,-.45).cut(
        box(span+2.2,2.65,4,span/2,-.45,1),box(span*.6,.9,3,span/2,1,2.1))
    for i in range(n):
        yield box(.5,.5,6.4,1.5*i,0,-2.8)


def horizontal(ph=False):
    n,pitch,w,depth,h,back,anchor,ay,tail=(3,2,9.9,7.6,4.8,3.2,4.35,-2.9,2.85) if ph else (
        10,1.5,18,6,3.7,2,8.7,-2.05,1.65)
    cy=back-depth/2
    yield box(w,depth,h-.3,0,cy,.3).cut(box(w-2,depth-1,h-1.2,0,cy-.8,.8))
    for s in (-1,1):
        yield box(.8 if ph else .6,2.8 if ph else 1.6,.3,s*anchor,ay)
    for i in range(n):
        x=(i-(n-1)/2)*pitch
        yield box(.45,2.6 if ph else 2.1,.25,x,tail)
        yield box(.45,.45,h/2,x,tail-.6,.25)
        yield box(.45,depth-2,.45,x,cy,h/2)


def vh():
    yield box(7.86,6.8,3,1.98,-1.4)
    yield box(5.46,1.7,9.7,1.98,2.85)
    for x in [0,3.96]:
        yield box(1.14,1.14,12.2,x,0,-3.5)


def level():
    yield box(10,6.8,10.8,0,-1,1.5)
    # Shaft points towards the panel, along local -Y. Nominal F20 option.
    yield cq.Solid.makeCylinder(3.4,4.5,(0,-4.4,6.5),(0,-1,0))
    yield cq.Solid.makeCylinder(3,15.5,(0,-8.9,6.5),(0,-1,0)).cut(box(5,12,1,0,-20,7.55))
    for x in [-2.5,0,2.5]:
        yield box(.65,.3,4.4,x,0,-2.9)
    for x in [-5,5]:
        yield box(.35,1.6,9,x,3.3,-2.9)
        yield box(.35,1.6,2,x,1.9,4.1)


def radio():
    # MINI-1U, datasheet figs 10-2 and 11-2. Mechanical envelope only.
    yield box(15.4,15.4,.8,z=.1)
    yield box(14,13.55,1.6,0,-.425,.9).cut(box(4,4,2,5.5,6.1,.8))
    yield post(1.8,.7,6.07,6.10,.9).cut(post(1.25,.45,6.07,6.1,1.25))
    yield post(.30,.52,6.07,6.1,1.25)
    for i in range(15):
        t = (i-7)*.85
        for a in [-7,7]:
            yield box(.8,.4,.1,a,t)
            yield box(.4,.8,.1,t,a)
    for a in [-7,7]:
        for b in [-7,7]:
            yield box(.8,.8,.1,a,b)
    for a in [-1.65,0,1.65]:
        for b in [-1.65,0,1.65]:
            yield box(1.2,1.2,.1,a,b)


GENERATORS={
    "S27KS0642GABHI020":hyperram,
    "PTV09A-7020F-B103":level, "S10B-ZR-SM4A-TF":horizontal,
    "S3B-PH-SM4-TB":lambda:horizontal(True),"B2P-VH":vh,
    "B9B-ZR":lambda:vertical(9),"B3B-ZR":lambda:vertical(3),"B10B-ZR":lambda:vertical(10),
    "STM32H7S3L8H6":stm,"ESP32-C5-MINI-1U-N4":radio,
    "LMK03328RHSR":lambda:quad(7,12,.5,.24,5.2,1),
    "TMUX7412FRRPR":lambda:quad(4,4,.65,.28,2.6,1),
    "CS5308P-DN":lambda:quad(6,12,.4,.2,4.6,1),
    "CS4308P-DN":lambda:quad(6,12,.4,.2,4.3,1),
}


def generate(folder,boards):
    folder.mkdir(exist_ok=False,parents=True)
    index={}
    for schedule in sorted(boards.glob("*/locations.csv")):
        with schedule.open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                fp,part=row["footprint"],row["part"]
                if row["reference"].startswith("H") or fp in index:
                    continue
                print(part,flush=True)
                lib,name=fp.split(":")
                if part in PANEL or part in GENERATORS:
                    dest=folder/(part+".step")
                    if part in PANEL:
                        shape,info=panel(part)
                    else:
                        shape=cq.Compound.makeCompound(list(GENERATORS[part]()))
                        info=dict(origin="Envelope",source="hardware/build_models.py")
                    shape.exportStep(str(dest))
                else:
                    if name=="Xilinx_FBG484":
                        name="BGA-484_23.0x23.0mm_Layout22x22_P1.0mm"
                    if name=="DCU0008A":
                        lib,name="Package_SO","VSSOP-8_2.3x2mm_P0.5mm"
                    if name=="Texas_DRC0010J":
                        # Stock package analogue, 3 mm VSON, 0.5 pitch and 1.65 x 2.4 EP.
                        name="VSON-10-1EP_3x3mm_P0.5mm_EP1.65x2.4mm"
                    path=KICAD/(lib+".3dshapes")/(name+".step")
                    dest=folder/path.name
                    assert len(dest.name)<92 and path.is_file(),path
                    shutil.copyfile(path,dest)
                    info=dict(origin="KiCad",source=path.relative_to(KICAD).as_posix())
                index[fp]=dict(**info,file=dest.name,sha256=digest(dest))
    (folder/"index.json").write_text(json.dumps(index,indent=2,sort_keys=True)+"\n",encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--boards",type=Path,default=HERE/"studio")
    args=parser.parse_args()
    generate(args.dest,args.boards)
