# SPDX-License-Identifier: MIT
"""Read actual PCB files, check STEP registration and flag nominal solid intersections.
Run with Python 3, CadQuery and sexpdata, sequentially after the Studio build.
"""
import argparse
import csv
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import cadquery as cq
from sexpdata import loads
from model_library import digest, PREFIX


def children(row,name):
    return [v for v in row if isinstance(v,list) and v and str(v[0])==name]


def first(row,name):
    return next(iter(children(row,name)),[])


def slice_boxes(shape,z):
    wires=cq.Workplane("XY").add(shape).section(z).wires().vals()
    return [(r.center.x,r.center.y,r.xlen,r.ylen) for r in (w.BoundingBox() for w in wires)]


def inspect_xlr(fp,back,shape,cache):
    """Compare the supplier drilling diagram and the model at five depths."""
    # NC3MAH drawing C, component face. Include the unnumbered locator holes.
    expected = {("1",0,0):1.6, ("2",7.62,0):1.6, ("3",3.81,0):1.2,
                ("G",3.81,-5.08):1.2, ("",0,-8.89):1.6, ("",7.62,-13.97):1.6}
    holes = {}
    for pad in children(fp,"pad"):
        x,y = first(pad,"at")[1:3]
        holes[pad[1],x,y if back else -y] = first(pad,"drill")[1]
    assert holes==expected and len(children(fp,"pad"))==6, ("NC3MAH drill pattern",holes)
    spans=[]
    for plane in (-.05,-.30,-.75,-1.20,-1.57):
        if (fp[1],plane) not in cache:
            cache[fp[1],plane]=slice_boxes(shape,plane)
        sections=cache[fp[1],plane]
        u,v,a,b=min(sections,key=lambda s:math.dist((3.81,0),s[:2]))
        assert math.hypot(u-3.81,v)<.025, ("NC3MAH pad 3 registration",plane,u,v)
        spans.append(round(max(a,b),3))
    print("NC3MAH", "B" if back else "F", "pad 3 spans", spans,
          "mm, drawing drill",holes["3",3.81,0],"mm",flush=True)
    return max(spans)>holes["3",3.81,0]+.025


def fitted(fp,back,shape,cache):
    # Back copper is already mirrored in native local pad coordinates.
    # Invert it here so each contact is measured against the same STEP.
    pitch=first(fp,"at")[3:]
    worst=0
    issues=set()
    if fp[1]=="BETTY:NC3MAH_Panel" and inspect_xlr(fp,back,shape,cache):
        issues.add("check drill 3")
    checked=0
    for pad in children(fp,"pad"):
        n=pad[1]
        if not n:
            continue
        loc=first(pad,"at")
        x,y=loc[1],loc[2] if back else -loc[2]
        drill=first(pad,"drill")
        diam=min(t for t in drill[1:] if isinstance(t,(int,float))) if drill else 0
        w,h=first(pad,"size")[1:]
        if round(((loc[3:] or [0])[0]-(pitch or [0])[0])/90)%2:
            w,h=h,w
        # These bodies join their contacts below Z = 0.04 mm. For the DRC0010J
        # VSON the section at 0.01 mm contains all eleven separate contacts.
        low=fp[1].startswith(("Capacitor_SMD:C_0603_", "Package_DFN_QFN:Texas_RGZ0048A",
                                     "Package_SON:Texas_DRC0010J"))
        plane=-.75 if drill else (.01 if low else .04)
        if (fp[1],plane) not in cache:
            cache[fp[1],plane]=slice_boxes(shape,plane)
        sections=cache[fp[1],plane]
        checked+=1
        if not sections:
            issues.add("no section "+str(plane))
            continue
        if fp[1].startswith("Oscillator:Oscillator_SMD_Abracon_ASV") and len(sections)==1:
            issues.add("body only at contact plane")
        # Bounding rectangles of individual sections are a registration
        # screen. They cannot certify plated hole tolerance or paste area.
        u,v,a,b=min(sections,key=lambda t:math.dist((x,y),t[:2]))
        delta=math.hypot(u-x,v-y)
        worst=max(worst,delta)
        if drill:
            if delta>.32:
                issues.add("tail centre "+n)
            if len(drill)==2 and max(a+2*abs(u-x),b+2*abs(v-y))>diam+.025:
                issues.add("check drill "+n)
        elif abs(u-x)>(a+w)/2 or abs(v-y)>(b+h)/2 or (a>w*3 and b>h*3):
            issues.add("inspect pad "+n)
    return checked,round(worst,3),sorted(issues)


def writer(path,rows):
    with path.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def supply_distances(board,owner):
    # KiCad stores back pads with the local Y mirror already applied.
    pads={}
    for fp in children(board,"footprint"):
        ref=next(p[2] for p in children(fp,"property") if p[1]=="Reference")
        x,y,*angle=first(fp,"at")[1:]
        theta=math.radians(-(angle or [0])[0])
        co,si=math.cos(theta),math.sin(theta)
        for pad in children(fp,"pad"):
            u,v=first(pad,"at")[1:3]
            pads[ref+"."+pad[1]]=(x+u*co-v*si,y+u*si+v*co)
    with ((Path(__file__).resolve().parents[2] / "hardware")/"source/bypass.csv").open(encoding="utf8") as f:
        aims={r["capacitor"]:r["proposed_pin"] for r in csv.DictReader(f)
              if r["proposed_pin"].startswith(owner+".")}
    if owner=="U1":
        # Only the four transceiver rail sites are placed at this stage.
        aims={ref:ball for ref,ball in aims.items() if ref+".1" in pads}
        assert set(aims)=={"C763","C764","C765","C766"}
    shared={"C472":"U2.L7","C473":"U2.K11","C474":"U2.F11"} if owner=="U2" else {}
    aims.update(shared)
    if owner=="U2":
        # The new digital and XSPI capacitors have no approved sites yet.
        pending={ref for ref in aims if ref+".1" not in pads}
        assert pending <= {"C772","C773","C774"},pending
        assert len(aims)==33
        aims={ref:ball for ref,ball in aims.items() if ref not in pending}
    else:
        assert len(aims)==4
    results=[]
    for ref,ball in sorted(aims.items()):
        target=pads[ball]
        d,g=(math.dist(target,pads[ref+"."+i]) for i in "12")
        issue="Review orientation. Ground pad is closer to the target." if d>g+.001 else ""
        results.append(dict(capacitor=ref,ball=ball,association="shared VCAP" if ref in shared
                            else "proposed bypass",side="B",pad1_to_ball_xy_mm=round(d,3),
                            pad2_to_ball_xy_mm=round(g,3),orientation_review=issue))
    return results


def check(root,report,preview=False,*,boards=None):
    assets=root/"3dmodels"
    index=json.loads((assets/"index.json").read_text(encoding="utf8"))
    reviewed,unplaced,clashes=[],[],[]
    cache,models={},{}
    complete=("HP","USB","NET","TOP","BOT","MAIN","CORE")
    if boards is not None:
        assert boards and set(boards)<=set(complete)
    for key in (complete if boards is None else boards):
        base=root/key
        project="BETTY-"+key
        board=loads((base/(project+".kicad_pcb")).read_text(encoding="utf8"),nil=None,true=None)
        with (base/"locations.csv").open(encoding="utf8") as f:
            positions={r["reference"]:r for r in csv.DictReader(f)}
        netlist=ET.parse(base/"netlist.xml")
        present=set()
        placed=[]
        for fp in children(board,"footprint"):
            ref=next(p[2] for p in children(fp,"property") if p[1]=="Reference")
            row=positions[ref]
            if ref.startswith("H"):
                assert not children(fp,"model")
                continue
            assert ref not in present and row["footprint"]==fp[1]
            present.add(ref)
            info=index[fp[1]]
            path=assets/info["file"]
            assert path.parent==assets and digest(path)==info["sha256"]
            if not preview:
                model,=children(fp,"model")
                assert model[1]==PREFIX+path.name and not first(model,"hide"),ref
                for field,value in [("rotate",0),("offset",0),("scale",1)]:
                    assert first(first(model,field),"xyz")[1:]==[value]*3,ref
            if fp[1] not in models:
                print(key,ref,path.name,flush=True)
                s=cq.importers.importStep(str(path)).val()
                # A STEP assembly may start with an empty grouping node.
                # Check every solid without relying on the first child.
                solids=s.Solids()
                assert solids and all(solid.Volume()>0 for solid in solids),path
                s=cq.Compound.makeCompound(solids)
                models[fp[1]]=s
            shape=models[fp[1]]
            box=shape.BoundingBox()
            assert box.zmax>.2 and box.zmin<.2,(ref,box.zmin)
            back=first(fp,"layer")[1]=="B.Cu"
            assert back==(row["face"]=="B")
            if info["origin"]=="Envelope":
                # A clearance volume cannot verify solder contacts. The
                # Samtec pad and stencil coordinates are checked by placed.py.
                n,delta,flags=0,"",["clearance envelope only"]
            else:
                n,delta,flags=fitted(fp,back,shape,cache)
            xx,yy,*angle=first(fp,"at")[1:]
            rot=(angle or [0])[0]
            if back:
                shape=shape.rotate((0,0,0),(1,0,0),180)
            if rot:
                shape=shape.rotate((0,0,0),(0,0,1),rot)
            shape=shape.translate((xx,-yy,-1.6 if back else 0))
            lim=shape.BoundingBox()
            for prior,old,b in placed:
                if min(b.xmax-lim.xmin,lim.xmax-b.xmin,b.ymax-lim.ymin,lim.ymax-b.ymin,
                       b.zmax-lim.zmin,lim.zmax-b.zmin) <= .001:
                    continue
                vol=sum(solid.Volume() for solid in shape.intersect(old).Solids())
                if vol>.001:
                    clashes.append((key,prior,ref,round(vol,4)))
                    print("Intersection",clashes[-1],flush=True)
            placed.append((ref,shape,lim))
            reviewed.append(dict(board=key,ref=ref,part=row["part"],face=row["face"],x_mm=row["x_mm"],
                                 y_mm=row["y_mm"],rotation_deg=row["angle_deg"],origin=info["origin"],
                                 model=path.name,height_mm=round(box.zmax,3),depth_mm=round(-box.zmin,3),
                                 # Bounds in the PCB drawing frame, relative to the footprint
                                 # origin, after KiCad side and rotation have been applied.
                                 left_mm=round(lim.xmin-xx,4),right_mm=round(lim.xmax-xx,4),
                                 top_mm=round(-lim.ymax-yy,4),bottom_mm=round(-lim.ymin-yy,4),
                                 pads_checked=n,max_section_offset_mm=delta,review=" / ".join(flags)))
            if flags:
                print(key,ref,delta,sorted(flags)[:4],flush=True)
        assert present=={r for r in positions if not r.startswith("H")}
        for comp in netlist.findall("./components/comp"):
            if comp.get("ref") not in present:
                unplaced.append(dict(board=key,ref=comp.get("ref"),
                    mpn=comp.findtext("./fields/field[@name='MPN']"),footprint=comp.findtext("footprint") or "",
                    status="schematic only" if comp.findtext("footprint") else "no footprint"))
    report.mkdir(parents=True,exist_ok=True)
    if boards is not None:
        # Use a separate file for scoped checks. The complete review still
        # requires the full placement set and tests all unused STEP assets.
        writer(report/"subset.csv",sorted(reviewed,key=lambda r:(r["board"],r["ref"])))
        print("Partial model check",list(boards),len(reviewed),"placements",flush=True)
        assert not clashes,clashes
        return
    # CORE carries the processor and memory bypass banks.
    holds=[]
    for device,name in [("U2","stm32"),("U6","hyperram"),("U1","gtp")]:
        distances=supply_distances(board,device)
        writer(report/(name+".csv"),distances)
        holds.extend(row for row in distances if row["orientation_review"])
    writer(report/"placements.csv",sorted(reviewed,key=lambda r:(r["board"],r["ref"])))
    writer(report/"unplaced.csv",sorted(unplaced,key=lambda r:(r["board"],r["ref"])))
    print(len(reviewed),Counter(r["origin"] for r in reviewed),len(unplaced),"unplaced",flush=True)
    unused=set(index)-set(models)
    reserved={item["footprint"] for item in unplaced}
    assert unused<=reserved, sorted(unused-reserved)
    for footprint in sorted(unused):
        # C2 includes STEP assets for some parts awaiting a placement.
        # Check the actual file, without claiming a pad or clearance check.
        info=index[footprint]
        path=assets/info["file"]
        assert path.parent==assets and digest(path)==info["sha256"],path
        solids=cq.importers.importStep(str(path)).val().Solids()
        assert solids and all(s.Volume()>0 for s in solids), path
        print("STEP only, no placement",footprint)
    assert not clashes,clashes
    # Retain the failure, but publish all measurements so layout can act on it.
    if holds:
        raise ValueError("Placement review required: "+str(holds))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("report",type=Path)
    cli.add_argument("--preview",action="store_true",help="Compare candidate STEP geometry before attachment")
    args=cli.parse_args()
    check(args.root,args.report,args.preview)
